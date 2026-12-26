use std::collections::HashMap;
use std::ptr;
use std::sync::atomic::{AtomicI32, Ordering};
use std::sync::{Mutex, OnceLock};

use crate::ffi::common::{slice_to_str, ByteBuf};
use crate::gen::re_mod;

struct CompiledNfa {
    nfa: Vec<i32>,
}

static NEXT_ID: AtomicI32 = AtomicI32::new(1);
static CACHE: OnceLock<Mutex<HashMap<i32, CompiledNfa>>> = OnceLock::new();

fn cache() -> &'static Mutex<HashMap<i32, CompiledNfa>> {
    CACHE.get_or_init(|| Mutex::new(HashMap::new()))
}

fn str_to_chars(s: &str) -> Vec<i32> {
    s.chars().map(|c| c as i32).collect()
}

fn str_to_chars_and_offsets(s: &str) -> (Vec<i32>, Vec<usize>) {
    let mut chars = Vec::with_capacity(s.len());
    let mut offsets = Vec::with_capacity(s.len() + 1);
    for (byte_idx, ch) in s.char_indices() {
        offsets.push(byte_idx);
        chars.push(ch as i32);
    }
    offsets.push(s.len());
    (chars, offsets)
}

fn compile_str(pat: &str) -> Option<Vec<i32>> {
    let pat_chars = str_to_chars(pat);
    let nfa = re_mod::compile_nfa(&pat_chars);
    if re_mod::is_valid_nfa(&nfa) {
        Some(nfa)
    } else {
        None
    }
}

fn with_nfa<R, F: FnOnce(&Vec<i32>) -> R>(id: i32, f: F) -> Option<R> {
    if id < 0 {
        return None;
    }
    let guard = cache().lock().unwrap_or_else(|e| e.into_inner());
    let compiled = guard.get(&id)?;
    Some(f(&compiled.nfa))
}

fn no_match_buf() -> ByteBuf {
    ByteBuf {
        ptr: ptr::null_mut(),
        len: 0,
        cap: 0,
        err: 1,
    }
}

#[no_mangle]
pub extern "C" fn py_re_compile(pat_ptr: *const u8, pat_len: usize) -> i32 {
    let pat = match unsafe { slice_to_str(pat_ptr, pat_len) } {
        Ok(s) => s,
        Err(_) => return -1,
    };
    let nfa = match compile_str(pat) {
        Some(n) => n,
        None => return -1,
    };
    let id = NEXT_ID.fetch_add(1, Ordering::Relaxed);
    let mut guard = cache().lock().unwrap_or_else(|e| e.into_inner());
    guard.insert(id, CompiledNfa { nfa });
    id
}

#[no_mangle]
pub extern "C" fn py_re_free(id: i32) {
    if id < 0 {
        return;
    }
    let mut guard = cache().lock().unwrap_or_else(|e| e.into_inner());
    guard.remove(&id);
}

#[no_mangle]
pub extern "C" fn py_re_match(id: i32, text_ptr: *const u8, text_len: usize) -> i32 {
    let text = match unsafe { slice_to_str(text_ptr, text_len) } {
        Ok(s) => s,
        Err(_) => return 0,
    };
    let chars = str_to_chars(text);
    with_nfa(id, |nfa| if re_mod::nfa_match_bool(nfa, &chars) { 1 } else { 0 }).unwrap_or(0)
}

#[no_mangle]
pub extern "C" fn py_re_fullmatch(id: i32, text_ptr: *const u8, text_len: usize) -> i32 {
    let text = match unsafe { slice_to_str(text_ptr, text_len) } {
        Ok(s) => s,
        Err(_) => return 0,
    };
    let chars = str_to_chars(text);
    with_nfa(id, |nfa| if re_mod::nfa_fullmatch(nfa, &chars) { 1 } else { 0 }).unwrap_or(0)
}

#[no_mangle]
pub extern "C" fn py_re_search(id: i32, text_ptr: *const u8, text_len: usize) -> ByteBuf {
    let text = match unsafe { slice_to_str(text_ptr, text_len) } {
        Ok(s) => s,
        Err(_) => return no_match_buf(),
    };
    let (chars, offsets) = str_to_chars_and_offsets(text);
    let span = with_nfa(id, |nfa| re_mod::nfa_search_span(nfa, &chars, 0));
    match span {
        Some(sp) if sp.len() == 2 => {
            let ms = sp[0] as usize;
            let me = sp[1] as usize;
            if ms <= me && me < offsets.len() {
                let matched = &text.as_bytes()[offsets[ms]..offsets[me]];
                ByteBuf::from_vec(matched.to_vec())
            } else {
                no_match_buf()
            }
        }
        _ => no_match_buf(),
    }
}

#[no_mangle]
pub extern "C" fn py_re_findall(id: i32, text_ptr: *const u8, text_len: usize) -> ByteBuf {
    let text = match unsafe { slice_to_str(text_ptr, text_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(1, "invalid utf-8"),
    };
    let (chars, offsets) = str_to_chars_and_offsets(text);
    let spans = match with_nfa(id, |nfa| re_mod::nfa_findall_spans(nfa, &chars)) {
        Some(s) => s,
        None => return ByteBuf::error(1, "invalid pattern id"),
    };
    let count = (spans.len() / 2) as u32;
    let mut out = Vec::with_capacity(4 + spans.len() * 4);
    out.extend_from_slice(&count.to_le_bytes());
    let text_bytes = text.as_bytes();
    let mut i = 0usize;
    while i + 1 < spans.len() {
        let ms = spans[i] as usize;
        let me = spans[i + 1] as usize;
        if ms <= me && me < offsets.len() {
            let piece = &text_bytes[offsets[ms]..offsets[me]];
            let plen = piece.len() as u32;
            out.extend_from_slice(&plen.to_le_bytes());
            out.extend_from_slice(piece);
        } else {
            out.extend_from_slice(&0u32.to_le_bytes());
        }
        i += 2;
    }
    ByteBuf::from_vec(out)
}

#[no_mangle]
pub extern "C" fn py_re_sub(
    id: i32,
    repl_ptr: *const u8,
    repl_len: usize,
    text_ptr: *const u8,
    text_len: usize,
) -> ByteBuf {
    let repl = match unsafe { slice_to_str(repl_ptr, repl_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(1, "invalid utf-8 replacement"),
    };
    let text = match unsafe { slice_to_str(text_ptr, text_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(1, "invalid utf-8 text"),
    };
    let (chars, offsets) = str_to_chars_and_offsets(text);
    let spans = match with_nfa(id, |nfa| re_mod::nfa_findall_spans(nfa, &chars)) {
        Some(s) => s,
        None => return ByteBuf::error(1, "invalid pattern id"),
    };
    if spans.is_empty() {
        return ByteBuf::from_vec(text.as_bytes().to_vec());
    }
    let text_bytes = text.as_bytes();
    let repl_bytes = repl.as_bytes();
    let mut out = Vec::with_capacity(text_bytes.len());
    let mut cursor = 0usize;
    let mut i = 0usize;
    while i + 1 < spans.len() {
        let ms = spans[i] as usize;
        let me = spans[i + 1] as usize;
        if ms <= me && me < offsets.len() {
            let b_start = offsets[ms];
            let b_end = offsets[me];
            if b_start >= cursor {
                out.extend_from_slice(&text_bytes[cursor..b_start]);
                out.extend_from_slice(repl_bytes);
                cursor = b_end;
            }
        }
        i += 2;
    }
    if cursor <= text_bytes.len() {
        out.extend_from_slice(&text_bytes[cursor..]);
    }
    ByteBuf::from_vec(out)
}

#[no_mangle]
pub extern "C" fn py_re_match_oneshot(
    pat_ptr: *const u8,
    pat_len: usize,
    text_ptr: *const u8,
    text_len: usize,
) -> i32 {
    let pat = match unsafe { slice_to_str(pat_ptr, pat_len) } {
        Ok(s) => s,
        Err(_) => return 0,
    };
    let text = match unsafe { slice_to_str(text_ptr, text_len) } {
        Ok(s) => s,
        Err(_) => return 0,
    };
    let nfa = match compile_str(pat) {
        Some(n) => n,
        None => return 0,
    };
    let chars = str_to_chars(text);
    if re_mod::nfa_match_bool(&nfa, &chars) {
        1
    } else {
        0
    }
}
