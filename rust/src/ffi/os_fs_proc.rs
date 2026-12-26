use std::collections::HashSet;
use std::env;
use std::fs::{self, DirBuilder, FileTimes, OpenOptions};
use std::io::{self, Read, Write};
use std::os::unix::ffi::OsStrExt;
use std::os::unix::fs::{DirBuilderExt, PermissionsExt};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::thread;
use std::time::{Duration, Instant};

use crate::ffi::common::{slice_to_str, ByteBuf};
use crate::gen::path_ops;

const ERR_TIMEOUT: i32 = -2;
const EEXIST_CODE: i32 = 17;
const EINVAL_CODE: i32 = 22;
const EIO_CODE: i32 = 5;

fn io_err_buf(err: io::Error) -> ByteBuf {
    let code = err.raw_os_error().unwrap_or(EIO_CODE);
    ByteBuf::error(code, &err.to_string())
}

fn to_i64_bytes(bytes: &[u8]) -> Vec<i64> {
    bytes.iter().map(|&b| b as i64).collect()
}

fn from_i64_bytes(vals: &[i64]) -> Vec<u8> {
    vals.iter().map(|&v| (v & 0xFF) as u8).collect()
}

fn slice_bytes<'a>(ptr: *const u8, len: usize) -> &'a [u8] {
    if ptr.is_null() || len == 0 {
        &[]
    } else {
        unsafe { std::slice::from_raw_parts(ptr, len) }
    }
}

fn encode_byte_list(items: &[Vec<u8>]) -> ByteBuf {
    let mut total = 4usize;
    for item in items {
        total += 4 + item.len();
    }
    let mut out = Vec::with_capacity(total);
    out.extend_from_slice(&(items.len() as u32).to_le_bytes());
    for item in items {
        out.extend_from_slice(&(item.len() as u32).to_le_bytes());
        out.extend_from_slice(item);
    }
    ByteBuf::from_vec(out)
}

fn decode_byte_list(data: &[u8]) -> Result<Vec<Vec<u8>>, &'static str> {
    if data.len() < 4 {
        return Err("truncated list header");
    }
    let count = u32::from_le_bytes([data[0], data[1], data[2], data[3]]) as usize;
    let mut pos = 4usize;
    let mut out = Vec::with_capacity(count);
    for _ in 0..count {
        if pos + 4 > data.len() {
            return Err("truncated item length");
        }
        let n = u32::from_le_bytes([data[pos], data[pos + 1], data[pos + 2], data[pos + 3]])
            as usize;
        pos += 4;
        if pos + n > data.len() {
            return Err("truncated item payload");
        }
        out.push(data[pos..pos + n].to_vec());
        pos += n;
    }
    Ok(out)
}

fn decode_kv_list(data: &[u8]) -> Result<Vec<(Vec<u8>, Vec<u8>)>, &'static str> {
    if data.len() < 4 {
        return Err("truncated kv header");
    }
    let count = u32::from_le_bytes([data[0], data[1], data[2], data[3]]) as usize;
    let mut pos = 4usize;
    let mut out = Vec::with_capacity(count);
    for _ in 0..count {
        if pos + 4 > data.len() {
            return Err("truncated key length");
        }
        let klen = u32::from_le_bytes([data[pos], data[pos + 1], data[pos + 2], data[pos + 3]])
            as usize;
        pos += 4;
        if pos + klen > data.len() {
            return Err("truncated key payload");
        }
        let key = data[pos..pos + klen].to_vec();
        pos += klen;
        if pos + 4 > data.len() {
            return Err("truncated value length");
        }
        let vlen = u32::from_le_bytes([data[pos], data[pos + 1], data[pos + 2], data[pos + 3]])
            as usize;
        pos += 4;
        if pos + vlen > data.len() {
            return Err("truncated value payload");
        }
        let val = data[pos..pos + vlen].to_vec();
        pos += vlen;
        out.push((key, val));
    }
    Ok(out)
}

fn encode_subproc_result(returncode: i32, stdout: &[u8], stderr: &[u8]) -> ByteBuf {
    let mut out = Vec::with_capacity(12 + stdout.len() + stderr.len());
    out.extend_from_slice(&returncode.to_le_bytes());
    out.extend_from_slice(&(stdout.len() as u32).to_le_bytes());
    out.extend_from_slice(stdout);
    out.extend_from_slice(&(stderr.len() as u32).to_le_bytes());
    out.extend_from_slice(stderr);
    ByteBuf::from_vec(out)
}

// ── Verified path manipulation (via crate::gen::path_ops) ───────────────

#[no_mangle]
pub extern "C" fn py_path_normalize(ptr: *const u8, len: usize) -> ByteBuf {
    let input = to_i64_bytes(slice_bytes(ptr, len));
    let norm = path_ops::path_normalize(&input);
    ByteBuf::from_vec(from_i64_bytes(&norm))
}

#[no_mangle]
pub extern "C" fn py_path_join(
    a_ptr: *const u8,
    a_len: usize,
    b_ptr: *const u8,
    b_len: usize,
) -> ByteBuf {
    let a = to_i64_bytes(slice_bytes(a_ptr, a_len));
    let b = to_i64_bytes(slice_bytes(b_ptr, b_len));
    let joined = path_ops::path_join(&a, &b);
    ByteBuf::from_vec(from_i64_bytes(&joined))
}

#[no_mangle]
pub extern "C" fn py_path_parent(ptr: *const u8, len: usize) -> ByteBuf {
    let input = to_i64_bytes(slice_bytes(ptr, len));
    let parent = path_ops::path_parent(&input);
    ByteBuf::from_vec(from_i64_bytes(&parent))
}

#[no_mangle]
pub extern "C" fn py_path_basename(ptr: *const u8, len: usize) -> ByteBuf {
    let input = to_i64_bytes(slice_bytes(ptr, len));
    let base = path_ops::path_basename(&input);
    ByteBuf::from_vec(from_i64_bytes(&base))
}

#[no_mangle]
pub extern "C" fn py_path_glob_match(
    pat_ptr: *const u8,
    pat_len: usize,
    txt_ptr: *const u8,
    txt_len: usize,
) -> i32 {
    let pat = to_i64_bytes(slice_bytes(pat_ptr, pat_len));
    let txt = to_i64_bytes(slice_bytes(txt_ptr, txt_len));
    if path_ops::glob_match(&pat, &txt) {
        1
    } else {
        0
    }
}

// ── Filesystem operations (py_path_*) ───────────────────────────────────

#[no_mangle]
pub extern "C" fn py_path_exists(ptr: *const u8, len: usize) -> i32 {
    let path_str = match unsafe { slice_to_str(ptr, len) } {
        Ok(s) => s,
        Err(_) => return 0,
    };
    if Path::new(path_str).exists() {
        1
    } else {
        0
    }
}

#[no_mangle]
pub extern "C" fn py_path_is_dir(ptr: *const u8, len: usize) -> i32 {
    let path_str = match unsafe { slice_to_str(ptr, len) } {
        Ok(s) => s,
        Err(_) => return 0,
    };
    if Path::new(path_str).is_dir() {
        1
    } else {
        0
    }
}

#[no_mangle]
pub extern "C" fn py_path_is_file(ptr: *const u8, len: usize) -> i32 {
    let path_str = match unsafe { slice_to_str(ptr, len) } {
        Ok(s) => s,
        Err(_) => return 0,
    };
    if Path::new(path_str).is_file() {
        1
    } else {
        0
    }
}

#[no_mangle]
pub extern "C" fn py_path_read_bytes(ptr: *const u8, len: usize) -> ByteBuf {
    let path_str = match unsafe { slice_to_str(ptr, len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 path"),
    };
    match fs::read(path_str) {
        Ok(bytes) => ByteBuf::from_vec(bytes),
        Err(e) => io_err_buf(e),
    }
}

#[no_mangle]
pub extern "C" fn py_path_write_bytes(
    path_ptr: *const u8,
    path_len: usize,
    data_ptr: *const u8,
    data_len: usize,
) -> ByteBuf {
    let path_str = match unsafe { slice_to_str(path_ptr, path_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 path"),
    };
    let data = slice_bytes(data_ptr, data_len);
    match fs::write(path_str, data) {
        Ok(()) => ByteBuf::empty(),
        Err(e) => io_err_buf(e),
    }
}

fn read_dir_names(path: &str) -> io::Result<Vec<Vec<u8>>> {
    let mut entries = Vec::new();
    for entry in fs::read_dir(path)? {
        let entry = entry?;
        let name = entry.file_name();
        let bytes = name.as_bytes();
        if bytes == b"." || bytes == b".." {
            continue;
        }
        entries.push(bytes.to_vec());
    }
    Ok(entries)
}

#[no_mangle]
pub extern "C" fn py_path_iterdir(ptr: *const u8, len: usize) -> ByteBuf {
    let path_str = match unsafe { slice_to_str(ptr, len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 path"),
    };
    match read_dir_names(path_str) {
        Ok(entries) => encode_byte_list(&entries),
        Err(e) => io_err_buf(e),
    }
}

fn has_glob_meta(seg: &[u8]) -> bool {
    seg.iter().any(|&b| b == b'*' || b == b'?' || b == b'[')
}

fn push_unique(rel: PathBuf, results: &mut Vec<Vec<u8>>, seen: &mut HashSet<Vec<u8>>) {
    let bytes = rel.as_os_str().as_bytes().to_vec();
    if seen.insert(bytes.clone()) {
        results.push(bytes);
    }
}

fn glob_walk(
    root: &Path,
    rel: &Path,
    segs: &[Vec<u8>],
    seg_idx: usize,
    dirs_only: bool,
    results: &mut Vec<Vec<u8>>,
    seen: &mut HashSet<Vec<u8>>,
) {
    let cur_abs = if rel.as_os_str().is_empty() {
        root.to_path_buf()
    } else {
        root.join(rel)
    };

    if seg_idx == segs.len() {
        if dirs_only {
            if cur_abs.is_dir() {
                push_unique(rel.to_path_buf(), results, seen);
            }
        } else {
            push_unique(rel.to_path_buf(), results, seen);
        }
        return;
    }

    let seg = &segs[seg_idx];
    if seg == b"**" {
        // Match zero directories
        glob_walk(root, rel, segs, seg_idx + 1, dirs_only, results, seen);
        // Recurse into non-symlink subdirectories
        if let Ok(rd) = fs::read_dir(&cur_abs) {
            for entry in rd.flatten() {
                let name = entry.file_name();
                if let Ok(ft) = entry.file_type() {
                    if ft.is_dir() && !ft.is_symlink() {
                        let next_rel = if rel.as_os_str().is_empty() {
                            PathBuf::from(&name)
                        } else {
                            rel.join(&name)
                        };
                        glob_walk(root, &next_rel, segs, seg_idx, dirs_only, results, seen);
                    }
                }
            }
        }
    } else if seg == b"." {
        glob_walk(root, rel, segs, seg_idx + 1, dirs_only, results, seen);
    } else if !has_glob_meta(seg) {
        let seg_str = match std::str::from_utf8(seg) {
            Ok(s) => s,
            Err(_) => return,
        };
        let next_rel = if rel.as_os_str().is_empty() {
            PathBuf::from(seg_str)
        } else {
            rel.join(seg_str)
        };
        let next_abs = root.join(&next_rel);
        if seg_idx + 1 == segs.len() {
            if next_abs.symlink_metadata().is_ok() {
                if !dirs_only || next_abs.is_dir() {
                    push_unique(next_rel, results, seen);
                }
            }
        } else if next_abs.is_dir() {
            glob_walk(root, &next_rel, segs, seg_idx + 1, dirs_only, results, seen);
        }
    } else {
        let pat_i64 = to_i64_bytes(seg);
        if let Ok(rd) = fs::read_dir(&cur_abs) {
            for entry in rd.flatten() {
                let name = entry.file_name();
                let name_bytes = name.as_bytes();
                if name_bytes == b"." || name_bytes == b".." {
                    continue;
                }
                let name_i64 = to_i64_bytes(name_bytes);
                if !path_ops::glob_match(&pat_i64, &name_i64) {
                    continue;
                }
                let next_rel = if rel.as_os_str().is_empty() {
                    PathBuf::from(&name)
                } else {
                    rel.join(&name)
                };
                if seg_idx + 1 == segs.len() {
                    if !dirs_only || root.join(&next_rel).is_dir() {
                        push_unique(next_rel, results, seen);
                    }
                } else if root.join(&next_rel).is_dir() {
                    glob_walk(root, &next_rel, segs, seg_idx + 1, dirs_only, results, seen);
                }
            }
        }
    }
}

#[no_mangle]
pub extern "C" fn py_path_glob(
    root_ptr: *const u8,
    root_len: usize,
    pat_ptr: *const u8,
    pat_len: usize,
) -> ByteBuf {
    let root_str = match unsafe { slice_to_str(root_ptr, root_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 root"),
    };
    let pat_bytes = slice_bytes(pat_ptr, pat_len);
    if pat_bytes.is_empty() {
        return ByteBuf::error(EINVAL_CODE, "unacceptable pattern: ''");
    }
    let dirs_only = pat_bytes.ends_with(b"/");
    let segs: Vec<Vec<u8>> = pat_bytes
        .split(|&b| b == b'/')
        .filter(|s| !s.is_empty())
        .map(|s| s.to_vec())
        .collect();

    if segs.is_empty() {
        return encode_byte_list(&[]);
    }

    let root = Path::new(root_str);
    let mut results = Vec::new();
    let mut seen = HashSet::new();
    glob_walk(root, Path::new(""), &segs, 0, dirs_only, &mut results, &mut seen);
    encode_byte_list(&results)
}

// ── OS operations (py_os_*) ─────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_os_getenv(
    key_ptr: *const u8,
    key_len: usize,
    found_out: *mut i32,
) -> ByteBuf {
    let key = match unsafe { slice_to_str(key_ptr, key_len) } {
        Ok(s) => s,
        Err(_) => {
            if !found_out.is_null() {
                unsafe { *found_out = 0 };
            }
            return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 key");
        }
    };
    match env::var(key) {
        Ok(val) => {
            if !found_out.is_null() {
                unsafe { *found_out = 1 };
            }
            ByteBuf::from_string(val)
        }
        Err(env::VarError::NotPresent) => {
            if !found_out.is_null() {
                unsafe { *found_out = 0 };
            }
            ByteBuf::empty()
        }
        Err(env::VarError::NotUnicode(os_val)) => {
            if !found_out.is_null() {
                unsafe { *found_out = 1 };
            }
            ByteBuf::from_vec(os_val.as_bytes().to_vec())
        }
    }
}

#[no_mangle]
pub extern "C" fn py_os_listdir(ptr: *const u8, len: usize) -> ByteBuf {
    let path_str = match unsafe { slice_to_str(ptr, len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 path"),
    };
    match read_dir_names(path_str) {
        Ok(entries) => encode_byte_list(&entries),
        Err(e) => io_err_buf(e),
    }
}

#[no_mangle]
pub extern "C" fn py_os_mkdir(ptr: *const u8, len: usize, mode: u32) -> ByteBuf {
    let path_str = match unsafe { slice_to_str(ptr, len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 path"),
    };
    let mut builder = DirBuilder::new();
    builder.mode(mode);
    match builder.create(path_str) {
        Ok(()) => ByteBuf::empty(),
        Err(e) => io_err_buf(e),
    }
}

#[no_mangle]
pub extern "C" fn py_os_makedirs(
    ptr: *const u8,
    len: usize,
    mode: u32,
    exist_ok: i32,
) -> ByteBuf {
    let path_str = match unsafe { slice_to_str(ptr, len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 path"),
    };
    let path = Path::new(path_str);
    if path.exists() {
        if exist_ok != 0 && path.is_dir() {
            return ByteBuf::empty();
        }
        return ByteBuf::error(EEXIST_CODE, &format!("File exists: '{}'", path_str));
    }
    let mut builder = DirBuilder::new();
    builder.recursive(true).mode(mode);
    match builder.create(path) {
        Ok(()) => ByteBuf::empty(),
        Err(e) => {
            if exist_ok != 0 && e.kind() == io::ErrorKind::AlreadyExists && path.is_dir() {
                ByteBuf::empty()
            } else {
                io_err_buf(e)
            }
        }
    }
}

#[no_mangle]
pub extern "C" fn py_os_rmdir(ptr: *const u8, len: usize) -> ByteBuf {
    let path_str = match unsafe { slice_to_str(ptr, len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 path"),
    };
    match fs::remove_dir(path_str) {
        Ok(()) => ByteBuf::empty(),
        Err(e) => io_err_buf(e),
    }
}

#[no_mangle]
pub extern "C" fn py_os_remove(ptr: *const u8, len: usize) -> ByteBuf {
    let path_str = match unsafe { slice_to_str(ptr, len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 path"),
    };
    match fs::remove_file(path_str) {
        Ok(()) => ByteBuf::empty(),
        Err(e) => io_err_buf(e),
    }
}

#[no_mangle]
pub extern "C" fn py_os_rename(
    src_ptr: *const u8,
    src_len: usize,
    dst_ptr: *const u8,
    dst_len: usize,
) -> ByteBuf {
    let src = match unsafe { slice_to_str(src_ptr, src_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 src"),
    };
    let dst = match unsafe { slice_to_str(dst_ptr, dst_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 dst"),
    };
    match fs::rename(src, dst) {
        Ok(()) => ByteBuf::empty(),
        Err(e) => io_err_buf(e),
    }
}

#[no_mangle]
pub extern "C" fn py_os_chdir(ptr: *const u8, len: usize) -> ByteBuf {
    let path_str = match unsafe { slice_to_str(ptr, len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 path"),
    };
    match env::set_current_dir(path_str) {
        Ok(()) => ByteBuf::empty(),
        Err(e) => io_err_buf(e),
    }
}

#[no_mangle]
pub extern "C" fn py_os_getcwd() -> ByteBuf {
    match env::current_dir() {
        Ok(p) => ByteBuf::from_vec(p.into_os_string().as_bytes().to_vec()),
        Err(e) => io_err_buf(e),
    }
}

// ── Shutil operations (py_shutil_*) ─────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_shutil_copy2(
    src_ptr: *const u8,
    src_len: usize,
    dst_ptr: *const u8,
    dst_len: usize,
) -> ByteBuf {
    let src_str = match unsafe { slice_to_str(src_ptr, src_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 src"),
    };
    let dst_str = match unsafe { slice_to_str(dst_ptr, dst_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 dst"),
    };
    let src = Path::new(src_str);
    let mut dst_path = PathBuf::from(dst_str);
    if dst_path.is_dir() {
        if let Some(name) = src.file_name() {
            dst_path = dst_path.join(name);
        }
    }

    let src_meta = match fs::metadata(src) {
        Ok(m) => m,
        Err(e) => return io_err_buf(e),
    };

    if let Err(e) = fs::copy(src, &dst_path) {
        return io_err_buf(e);
    }

    // Preserve permission mode bits
    let perms = fs::Permissions::from_mode(src_meta.permissions().mode());
    if let Err(e) = fs::set_permissions(&dst_path, perms) {
        return io_err_buf(e);
    }

    // Preserve access & modification timestamps using std::fs::FileTimes
    if let Ok(dst_file) = OpenOptions::new().write(true).open(&dst_path) {
        let mut times = FileTimes::new();
        if let Ok(mtime) = src_meta.modified() {
            times = times.set_modified(mtime);
        }
        if let Ok(atime) = src_meta.accessed() {
            times = times.set_accessed(atime);
        }
        let _ = dst_file.set_times(times);
    }

    ByteBuf::from_vec(dst_path.as_os_str().as_bytes().to_vec())
}

fn rmtree_inner(path: &Path) -> io::Result<()> {
    for entry in fs::read_dir(path)? {
        let entry = entry?;
        let entry_path = entry.path();
        let ft = entry.file_type()?;
        if ft.is_dir() && !ft.is_symlink() {
            rmtree_inner(&entry_path)?;
        } else {
            fs::remove_file(&entry_path)?;
        }
    }
    fs::remove_dir(path)
}

#[no_mangle]
pub extern "C" fn py_shutil_rmtree(
    ptr: *const u8,
    len: usize,
    ignore_errors: i32,
) -> ByteBuf {
    let path_str = match unsafe { slice_to_str(ptr, len) } {
        Ok(s) => s,
        Err(_) => {
            if ignore_errors != 0 {
                return ByteBuf::empty();
            }
            return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 path");
        }
    };
    let path = Path::new(path_str);
    let meta = match fs::symlink_metadata(path) {
        Ok(m) => m,
        Err(e) => {
            if ignore_errors != 0 {
                return ByteBuf::empty();
            }
            return io_err_buf(e);
        }
    };
    if meta.file_type().is_symlink() {
        if ignore_errors != 0 {
            return ByteBuf::empty();
        }
        return ByteBuf::error(EINVAL_CODE, "Cannot call rmtree on a symbolic link");
    }
    if let Err(e) = rmtree_inner(path) {
        if ignore_errors != 0 {
            return ByteBuf::empty();
        }
        return io_err_buf(e);
    }
    ByteBuf::empty()
}

// ── Subprocess operations (py_subproc_*) ────────────────────────────────

#[no_mangle]
pub extern "C" fn py_subproc_run(
    args_ptr: *const u8,
    args_len: usize,
    cwd_ptr: *const u8,
    cwd_len: usize,
    env_ptr: *const u8,
    env_len: usize,
    stdin_ptr: *const u8,
    stdin_len: usize,
    has_stdin: i32,
    capture_output: i32,
    devnull_stdin: i32,
    devnull_stdout: i32,
    devnull_stderr: i32,
    timeout_ms: i64,
) -> ByteBuf {
    let args_vec = match decode_byte_list(slice_bytes(args_ptr, args_len)) {
        Ok(v) => v,
        Err(msg) => return ByteBuf::error(EINVAL_CODE, msg),
    };
    if args_vec.is_empty() {
        return ByteBuf::error(EINVAL_CODE, "empty args");
    }
    let prog = match std::str::from_utf8(&args_vec[0]) {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 program"),
    };
    let mut cmd = Command::new(prog);
    for arg in &args_vec[1..] {
        match std::str::from_utf8(arg) {
            Ok(s) => {
                cmd.arg(s);
            }
            Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 argument"),
        }
    }

    if !cwd_ptr.is_null() && cwd_len > 0 {
        let cwd_str = match unsafe { slice_to_str(cwd_ptr, cwd_len) } {
            Ok(s) => s,
            Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 cwd"),
        };
        cmd.current_dir(cwd_str);
    }

    if !env_ptr.is_null() {
        let pairs = match decode_kv_list(slice_bytes(env_ptr, env_len)) {
            Ok(p) => p,
            Err(msg) => return ByteBuf::error(EINVAL_CODE, msg),
        };
        cmd.env_clear();
        for (k, v) in pairs {
            let ks = match std::str::from_utf8(&k) {
                Ok(s) => s,
                Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 env key"),
            };
            let vs = match std::str::from_utf8(&v) {
                Ok(s) => s,
                Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 env value"),
            };
            cmd.env(ks, vs);
        }
    }

    if has_stdin != 0 {
        cmd.stdin(Stdio::piped());
    } else if devnull_stdin != 0 {
        cmd.stdin(Stdio::null());
    } else {
        cmd.stdin(Stdio::inherit());
    }

    if devnull_stdout != 0 {
        cmd.stdout(Stdio::null());
    } else if capture_output != 0 {
        cmd.stdout(Stdio::piped());
    } else {
        cmd.stdout(Stdio::inherit());
    }

    if devnull_stderr != 0 {
        cmd.stderr(Stdio::null());
    } else if capture_output != 0 {
        cmd.stderr(Stdio::piped());
    } else {
        cmd.stderr(Stdio::inherit());
    }

    let mut child = match cmd.spawn() {
        Ok(c) => c,
        Err(e) => return io_err_buf(e),
    };

    // Feed stdin on a worker thread to avoid deadlocking if output buffers fill
    let stdin_data = if has_stdin != 0 {
        Some(slice_bytes(stdin_ptr, stdin_len).to_vec())
    } else {
        None
    };
    let stdin_handle = if let (Some(data), Some(mut child_stdin)) = (stdin_data, child.stdin.take()) {
        Some(thread::spawn(move || {
            let _ = child_stdin.write_all(&data);
            drop(child_stdin);
        }))
    } else {
        None
    };

    let stdout_handle = child.stdout.take().map(|mut s| {
        thread::spawn(move || {
            let mut buf = Vec::new();
            let _ = s.read_to_end(&mut buf);
            buf
        })
    });
    let stderr_handle = child.stderr.take().map(|mut s| {
        thread::spawn(move || {
            let mut buf = Vec::new();
            let _ = s.read_to_end(&mut buf);
            buf
        })
    });

    let status = if timeout_ms >= 0 {
        let deadline = Instant::now() + Duration::from_millis(timeout_ms as u64);
        loop {
            match child.try_wait() {
                Ok(Some(st)) => break Ok(st),
                Ok(None) => {
                    if Instant::now() >= deadline {
                        let _ = child.kill();
                        let _ = child.wait();
                        if let Some(h) = stdin_handle {
                            let _ = h.join();
                        }
                        if let Some(h) = stdout_handle {
                            let _ = h.join();
                        }
                        if let Some(h) = stderr_handle {
                            let _ = h.join();
                        }
                        return ByteBuf::error(ERR_TIMEOUT, "timed out");
                    }
                    thread::sleep(Duration::from_millis(2));
                }
                Err(e) => break Err(e),
            }
        }
    } else {
        child.wait()
    };

    if let Some(h) = stdin_handle {
        let _ = h.join();
    }
    let out_bytes = stdout_handle
        .and_then(|h| h.join().ok())
        .unwrap_or_default();
    let err_bytes = stderr_handle
        .and_then(|h| h.join().ok())
        .unwrap_or_default();

    let exit_status = match status {
        Ok(st) => st,
        Err(e) => return io_err_buf(e),
    };

    let returncode = match exit_status.code() {
        Some(c) => c,
        None => {
            use std::os::unix::process::ExitStatusExt;
            -exit_status.signal().unwrap_or(1)
        }
    };

    encode_subproc_result(returncode, &out_bytes, &err_bytes)
}
