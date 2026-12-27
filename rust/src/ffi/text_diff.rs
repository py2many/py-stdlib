use crate::ffi::common::ByteBuf;
use crate::gen::difflib_mod::{
    edit_distance_i64, find_longest_match_i64, lcs_match_count_i64,
};
use crate::gen::text_ops_mod::{
    capwords_bytes, dedent_min_indent_bytes, fnmatch_bytes, is_ascii_ident_cont,
    is_ascii_ident_start, shlex_quote_bytes,
};

#[inline]
fn bytes_to_i64_vec(ptr: *const u8, len: usize) -> Vec<i64> {
    if ptr.is_null() || len == 0 {
        return Vec::new();
    }
    let slice = unsafe { std::slice::from_raw_parts(ptr, len) };
    slice.iter().map(|&b| b as i64).collect()
}

#[inline]
fn i64_vec_to_bytes(v: &[i64]) -> Vec<u8> {
    v.iter().map(|&x| (x & 0xff) as u8).collect()
}

// ── 1. fnmatch FFI ──────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_fnmatch_case(
    pat: *const u8,
    pat_len: usize,
    name: *const u8,
    name_len: usize,
) -> i32 {
    let pv = bytes_to_i64_vec(pat, pat_len);
    let nv = bytes_to_i64_vec(name, name_len);
    if fnmatch_bytes(&pv, &nv) {
        1
    } else {
        0
    }
}

// ── 2. shlex FFI ────────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_shlex_quote(s: *const u8, s_len: usize) -> ByteBuf {
    let sv = bytes_to_i64_vec(s, s_len);
    let q = shlex_quote_bytes(&sv);
    ByteBuf::from_vec(i64_vec_to_bytes(&q))
}

#[inline]
fn is_shlex_ws(b: u8) -> bool {
    matches!(b, b' ' | b'\t' | b'\r' | b'\n')
}

fn encode_tokens(tokens: &[Vec<u8>]) -> ByteBuf {
    let mut out = Vec::new();
    out.extend_from_slice(&(tokens.len() as u32).to_le_bytes());
    for tok in tokens {
        out.extend_from_slice(&(tok.len() as u32).to_le_bytes());
        out.extend_from_slice(tok);
    }
    ByteBuf::from_vec(out)
}

#[no_mangle]
pub extern "C" fn py_shlex_split(
    s: *const u8,
    s_len: usize,
    comments: i32,
    posix: i32,
) -> ByteBuf {
    let slice: &[u8] = if s.is_null() || s_len == 0 {
        &[]
    } else {
        unsafe { std::slice::from_raw_parts(s, s_len) }
    };
    let use_comments = comments != 0;
    let use_posix = posix != 0;

    let mut tokens: Vec<Vec<u8>> = Vec::new();
    let mut i: usize = 0;
    let n = slice.len();

    if !use_posix {
        while i < n {
            let b = slice[i];
            if is_shlex_ws(b) {
                i += 1;
                continue;
            }
            if use_comments && b == b'#' {
                while i < n && slice[i] != b'\n' {
                    i += 1;
                }
                continue;
            }
            if b == b'\'' || b == b'"' {
                let q = b;
                let mut tok = Vec::new();
                tok.push(q);
                i += 1;
                let mut closed = false;
                while i < n {
                    let c = slice[i];
                    tok.push(c);
                    i += 1;
                    if c == q {
                        closed = true;
                        break;
                    }
                }
                if !closed {
                    return ByteBuf::error(1, "No closing quotation");
                }
                tokens.push(tok);
                continue;
            }
            let start = i;
            while i < n {
                let c = slice[i];
                if is_shlex_ws(c) || (use_comments && c == b'#') {
                    break;
                }
                i += 1;
            }
            tokens.push(slice[start..i].to_vec());
        }
        return encode_tokens(&tokens);
    }

    // POSIX mode matching CPython shlex.split(s, comments=..., posix=True)
    #[derive(Copy, Clone, PartialEq, Eq)]
    enum State {
        Normal,
        SingleQuote,
        DoubleQuote,
    }

    let mut state = State::Normal;
    let mut token: Vec<u8> = Vec::new();
    let mut in_token = false;

    while i < n {
        let b = slice[i];
        match state {
            State::Normal => {
                if is_shlex_ws(b) {
                    if in_token {
                        tokens.push(std::mem::take(&mut token));
                        in_token = false;
                    }
                    i += 1;
                } else if use_comments && b == b'#' {
                    if in_token {
                        tokens.push(std::mem::take(&mut token));
                        in_token = false;
                    }
                    while i < n && slice[i] != b'\n' {
                        i += 1;
                    }
                } else if b == b'\'' {
                    in_token = true;
                    state = State::SingleQuote;
                    i += 1;
                } else if b == b'"' {
                    in_token = true;
                    state = State::DoubleQuote;
                    i += 1;
                } else if b == b'\\' {
                    in_token = true;
                    i += 1;
                    if i >= n {
                        return ByteBuf::error(2, "No escaped character");
                    }
                    token.push(slice[i]);
                    i += 1;
                } else {
                    in_token = true;
                    token.push(b);
                    i += 1;
                }
            }
            State::SingleQuote => {
                if b == b'\'' {
                    state = State::Normal;
                } else {
                    token.push(b);
                }
                i += 1;
            }
            State::DoubleQuote => {
                if b == b'"' {
                    state = State::Normal;
                    i += 1;
                } else if b == b'\\' {
                    i += 1;
                    if i >= n {
                        return ByteBuf::error(2, "No escaped character");
                    }
                    let esc = slice[i];
                    if esc == b'"' || esc == b'\\' {
                        token.push(esc);
                    } else {
                        token.push(b'\\');
                        token.push(esc);
                    }
                    i += 1;
                } else {
                    token.push(b);
                    i += 1;
                }
            }
        }
    }

    if state != State::Normal {
        return ByteBuf::error(1, "No closing quotation");
    }
    if in_token {
        tokens.push(token);
    }

    encode_tokens(&tokens)
}

// ── 3. textwrap & string FFI ────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_text_dedent_margin(s: *const u8, s_len: usize) -> usize {
    let sv = bytes_to_i64_vec(s, s_len);
    dedent_min_indent_bytes(&sv) as usize
}

#[no_mangle]
pub extern "C" fn py_string_capwords(s: *const u8, s_len: usize) -> ByteBuf {
    let sv = bytes_to_i64_vec(s, s_len);
    let out = capwords_bytes(&sv);
    ByteBuf::from_vec(i64_vec_to_bytes(&out))
}

#[no_mangle]
pub extern "C" fn py_is_ascii_ident_start(b: u8) -> i32 {
    if is_ascii_ident_start(b as i64) {
        1
    } else {
        0
    }
}

#[no_mangle]
pub extern "C" fn py_is_ascii_ident_cont(b: u8) -> i32 {
    if is_ascii_ident_cont(b as i64) {
        1
    } else {
        0
    }
}

// ── 4. difflib FFI ──────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_difflib_longest_match_i64(
    a: *const i64,
    a_len: usize,
    b: *const i64,
    b_len: usize,
    alo: usize,
    ahi: usize,
    blo: usize,
    bhi: usize,
    out_triple: *mut i64,
) -> i32 {
    if out_triple.is_null() {
        return -1;
    }
    let av: Vec<i64> = if a.is_null() || a_len == 0 {
        Vec::new()
    } else {
        unsafe { std::slice::from_raw_parts(a, a_len) }.to_vec()
    };
    let bv: Vec<i64> = if b.is_null() || b_len == 0 {
        Vec::new()
    } else {
        unsafe { std::slice::from_raw_parts(b, b_len) }.to_vec()
    };
    let res = find_longest_match_i64(
        &av,
        &bv,
        alo.min(a_len) as i32,
        ahi.min(a_len) as i32,
        blo.min(b_len) as i32,
        bhi.min(b_len) as i32,
    );
    let dst = unsafe { std::slice::from_raw_parts_mut(out_triple, 3) };
    dst[0] = res[0] as i64;
    dst[1] = res[1] as i64;
    dst[2] = res[2] as i64;
    0
}

#[no_mangle]
pub extern "C" fn py_difflib_matching_blocks_i64(
    a: *const i64,
    a_len: usize,
    b: *const i64,
    b_len: usize,
    out_triples: *mut i64,
    max_blocks: usize,
) -> usize {
    if out_triples.is_null() || max_blocks == 0 {
        return 0;
    }
    let av: Vec<i64> = if a.is_null() || a_len == 0 {
        Vec::new()
    } else {
        unsafe { std::slice::from_raw_parts(a, a_len) }.to_vec()
    };
    let bv: Vec<i64> = if b.is_null() || b_len == 0 {
        Vec::new()
    } else {
        unsafe { std::slice::from_raw_parts(b, b_len) }.to_vec()
    };

    let mut stack: Vec<(i32, i32, i32, i32)> = vec![(0, a_len as i32, 0, b_len as i32)];
    let mut blocks: Vec<(i32, i32, i32)> = Vec::new();
    while let Some((alo, ahi, blo, bhi)) = stack.pop() {
        let blk = find_longest_match_i64(&av, &bv, alo, ahi, blo, bhi);
        let (mi, mj, mk) = (blk[0], blk[1], blk[2]);
        if mk > 0 {
            blocks.push((mi, mj, mk));
            if alo < mi && blo < mj {
                stack.push((alo, mi, blo, mj));
            }
            if mi + mk < ahi && mj + mk < bhi {
                stack.push((mi + mk, ahi, mj + mk, bhi));
            }
        }
    }
    blocks.sort();

    let count = blocks.len().min(max_blocks);
    let dst = unsafe { std::slice::from_raw_parts_mut(out_triples, count * 3) };
    for (idx, &(mi, mj, mk)) in blocks.iter().take(count).enumerate() {
        dst[idx * 3] = mi as i64;
        dst[idx * 3 + 1] = mj as i64;
        dst[idx * 3 + 2] = mk as i64;
    }
    count
}

#[no_mangle]
pub extern "C" fn py_difflib_lcs_match_count_i64(
    a: *const i64,
    a_len: usize,
    b: *const i64,
    b_len: usize,
) -> i64 {
    let av: Vec<i64> = if a.is_null() || a_len == 0 {
        Vec::new()
    } else {
        unsafe { std::slice::from_raw_parts(a, a_len) }.to_vec()
    };
    let bv: Vec<i64> = if b.is_null() || b_len == 0 {
        Vec::new()
    } else {
        unsafe { std::slice::from_raw_parts(b, b_len) }.to_vec()
    };
    lcs_match_count_i64(&av, &bv) as i64
}

#[no_mangle]
pub extern "C" fn py_difflib_edit_distance_i64(
    a: *const i64,
    a_len: usize,
    b: *const i64,
    b_len: usize,
) -> i64 {
    let av: Vec<i64> = if a.is_null() || a_len == 0 {
        Vec::new()
    } else {
        unsafe { std::slice::from_raw_parts(a, a_len) }.to_vec()
    };
    let bv: Vec<i64> = if b.is_null() || b_len == 0 {
        Vec::new()
    } else {
        unsafe { std::slice::from_raw_parts(b, b_len) }.to_vec()
    };
    edit_distance_i64(&av, &bv) as i64
}
