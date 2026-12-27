use std::os::raw::c_long;

use crate::ffi::common::ByteBuf;
use crate::gen::algo_mod::{
    bisect_left_f64, bisect_left_i64, bisect_right_f64, bisect_right_i64, heap_siftup_i64,
    heapify_i64, heappop_i64, heappush_i64, nlargest_i64, nsmallest_i64,
};
use crate::gen::struct_mod::{
    align_offset, field_align, field_size, is_ascii_digit, is_struct_ws, pack_u16_be, pack_u16_le,
    pack_u32_be, pack_u32_le, pack_u64_be, pack_u64_le, parse_endian_mode, struct_calcsize_bytes,
    u16_to_i16, u32_to_i32, u8_to_i8, unpack_u16_be, unpack_u16_le, unpack_u32_be, unpack_u32_le,
    unpack_u64_be, unpack_u64_le,
};

// ── 1. Bisect FFI ───────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_bisect_left_i64(
    xs: *const i64,
    len: usize,
    x: i64,
    lo: usize,
    hi: usize,
) -> usize {
    if xs.is_null() || len == 0 {
        return lo.min(len);
    }
    let slice = unsafe { std::slice::from_raw_parts(xs, len) };
    let v: Vec<i64> = slice.to_vec();
    let lo_i = lo.min(len) as i32;
    let hi_i = hi.min(len) as i32;
    bisect_left_i64(&v, x, lo_i, hi_i) as usize
}

#[no_mangle]
pub extern "C" fn py_bisect_right_i64(
    xs: *const i64,
    len: usize,
    x: i64,
    lo: usize,
    hi: usize,
) -> usize {
    if xs.is_null() || len == 0 {
        return lo.min(len);
    }
    let slice = unsafe { std::slice::from_raw_parts(xs, len) };
    let v: Vec<i64> = slice.to_vec();
    let lo_i = lo.min(len) as i32;
    let hi_i = hi.min(len) as i32;
    bisect_right_i64(&v, x, lo_i, hi_i) as usize
}

#[no_mangle]
pub extern "C" fn py_bisect_left_f64(
    xs: *const f64,
    len: usize,
    x: f64,
    lo: usize,
    hi: usize,
) -> usize {
    if xs.is_null() || len == 0 {
        return lo.min(len);
    }
    let slice = unsafe { std::slice::from_raw_parts(xs, len) };
    let v: Vec<f64> = slice.to_vec();
    let lo_i = lo.min(len) as i32;
    let hi_i = hi.min(len) as i32;
    bisect_left_f64(&v, x, lo_i, hi_i) as usize
}

#[no_mangle]
pub extern "C" fn py_bisect_right_f64(
    xs: *const f64,
    len: usize,
    x: f64,
    lo: usize,
    hi: usize,
) -> usize {
    if xs.is_null() || len == 0 {
        return lo.min(len);
    }
    let slice = unsafe { std::slice::from_raw_parts(xs, len) };
    let v: Vec<f64> = slice.to_vec();
    let lo_i = lo.min(len) as i32;
    let hi_i = hi.min(len) as i32;
    bisect_right_f64(&v, x, lo_i, hi_i) as usize
}

// ── 2. Heapq FFI ────────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_heapq_heapify_i64(xs: *const i64, len: usize, out: *mut i64) {
    if xs.is_null() || out.is_null() || len == 0 {
        return;
    }
    let slice = unsafe { std::slice::from_raw_parts(xs, len) };
    let v: Vec<i64> = slice.to_vec();
    let h = heapify_i64(&v);
    let dst = unsafe { std::slice::from_raw_parts_mut(out, len) };
    dst.copy_from_slice(&h);
}

#[no_mangle]
pub extern "C" fn py_heapq_heappush_i64(xs: *const i64, len: usize, item: i64, out: *mut i64) {
    if out.is_null() {
        return;
    }
    let v: Vec<i64> = if xs.is_null() || len == 0 {
        Vec::new()
    } else {
        unsafe { std::slice::from_raw_parts(xs, len) }.to_vec()
    };
    let h = heappush_i64(&v, item);
    let dst = unsafe { std::slice::from_raw_parts_mut(out, len + 1) };
    dst.copy_from_slice(&h);
}

#[no_mangle]
pub extern "C" fn py_heapq_heappop_i64(
    xs: *const i64,
    len: usize,
    popped_out: *mut i64,
    rest_out: *mut i64,
) -> i32 {
    if xs.is_null() || popped_out.is_null() || len == 0 {
        return 1;
    }
    let v: Vec<i64> = unsafe { std::slice::from_raw_parts(xs, len) }.to_vec();
    let res = heappop_i64(&v);
    if res.is_empty() {
        return 1;
    }
    unsafe {
        *popped_out = res[0];
    }
    if len > 1 && !rest_out.is_null() {
        let dst = unsafe { std::slice::from_raw_parts_mut(rest_out, len - 1) };
        dst.copy_from_slice(&res[1..]);
    }
    0
}

#[no_mangle]
pub extern "C" fn py_heapq_heappushpop_i64(
    xs: *const i64,
    len: usize,
    item: i64,
    popped_out: *mut i64,
    out: *mut i64,
) {
    if popped_out.is_null() {
        return;
    }
    if xs.is_null() || len == 0 {
        unsafe {
            *popped_out = item;
        }
        return;
    }
    let mut v: Vec<i64> = unsafe { std::slice::from_raw_parts(xs, len) }.to_vec();
    let mut ret = item;
    if v[0] < item {
        ret = v[0];
        v[0] = item;
        v = heap_siftup_i64(&v, 0);
    }
    unsafe {
        *popped_out = ret;
    }
    if !out.is_null() {
        let dst = unsafe { std::slice::from_raw_parts_mut(out, len) };
        dst.copy_from_slice(&v);
    }
}

#[no_mangle]
pub extern "C" fn py_heapq_heapreplace_i64(
    xs: *const i64,
    len: usize,
    item: i64,
    popped_out: *mut i64,
    out: *mut i64,
) -> i32 {
    if xs.is_null() || popped_out.is_null() || len == 0 {
        return 1;
    }
    let mut v: Vec<i64> = unsafe { std::slice::from_raw_parts(xs, len) }.to_vec();
    let ret = v[0];
    v[0] = item;
    let sifted = heap_siftup_i64(&v, 0);
    unsafe {
        *popped_out = ret;
    }
    if !out.is_null() {
        let dst = unsafe { std::slice::from_raw_parts_mut(out, len) };
        dst.copy_from_slice(&sifted);
    }
    0
}

#[no_mangle]
pub extern "C" fn py_heapq_nsmallest_i64(
    xs: *const i64,
    len: usize,
    n: usize,
    out: *mut i64,
) -> usize {
    if xs.is_null() || out.is_null() || len == 0 || n == 0 {
        return 0;
    }
    let v: Vec<i64> = unsafe { std::slice::from_raw_parts(xs, len) }.to_vec();
    let limit = n.min(len);
    let res = nsmallest_i64(&v, limit as i32);
    let dst = unsafe { std::slice::from_raw_parts_mut(out, res.len()) };
    dst.copy_from_slice(&res);
    res.len()
}

#[no_mangle]
pub extern "C" fn py_heapq_nlargest_i64(
    xs: *const i64,
    len: usize,
    n: usize,
    out: *mut i64,
) -> usize {
    if xs.is_null() || out.is_null() || len == 0 || n == 0 {
        return 0;
    }
    let v: Vec<i64> = unsafe { std::slice::from_raw_parts(xs, len) }.to_vec();
    let limit = n.min(len);
    let res = nlargest_i64(&v, limit as i32);
    let dst = unsafe { std::slice::from_raw_parts_mut(out, res.len()) };
    dst.copy_from_slice(&res);
    res.len()
}

// ── 3. Struct FFI ───────────────────────────────────────────────

#[repr(C)]
#[derive(Clone, Copy)]
pub struct StructVal {
    pub tag: u8, // 0=i64, 1=u64, 2=f64, 3=bool, 4=bytes
    pub i_val: i64,
    pub u_val: u64,
    pub f_val: f64,
    pub b_ptr: *const u8,
    pub b_len: usize,
}

#[derive(Clone, Copy)]
struct FormatToken {
    code: u8,
    count: usize,
    offset: usize,
    size: usize,
}

#[inline]
fn native_long_size() -> i64 {
    std::mem::size_of::<c_long>() as i64
}

#[inline]
fn is_big_endian_mode(mode: i64) -> bool {
    match mode {
        3 | 4 => true, // '>' or '!'
        2 => false,    // '<'
        _ => cfg!(target_endian = "big"), // '@' or '='
    }
}

fn parse_struct_format(fmt: &[u8]) -> Result<(bool, usize, Vec<FormatToken>), &'static str> {
    let n = fmt.len();
    if n == 0 {
        return Ok((false, 0, Vec::new()));
    }
    let nlong = native_long_size();
    let mut i: usize = 0;
    let mut mode: i64 = 0;
    let parsed_mode = parse_endian_mode(fmt[0] as u64);
    if parsed_mode >= 0 {
        mode = parsed_mode;
        i = 1;
    }
    let native_mode = mode == 0;
    let long_sz = if native_mode { nlong } else { 4 };
    let big_endian = is_big_endian_mode(mode);

    let mut total: usize = 0;
    let mut count: usize = 0;
    let mut has_count = false;
    let mut tokens: Vec<FormatToken> = Vec::new();

    while i < n {
        let ch = fmt[i];
        if is_struct_ws(ch as u64) {
            i += 1;
            continue;
        }
        if is_ascii_digit(ch as u64) {
            count = match count
                .checked_mul(10)
                .and_then(|c| c.checked_add((ch - b'0') as usize))
            {
                Some(v) => v,
                None => return Err("repeat count overflow in struct format"),
            };
            has_count = true;
            i += 1;
            continue;
        }
        let sz_i = field_size(ch as u64, long_sz);
        if sz_i <= 0 {
            return Err("bad char in struct format");
        }
        let al_i = field_align(ch as u64, native_mode, long_sz);
        if al_i <= 0 {
            return Err("bad char in struct format");
        }
        let rep = if has_count { count } else { 1 };
        count = 0;
        has_count = false;

        let aligned = align_offset(total as i64, al_i) as usize;
        let sz = sz_i as usize;
        let step = match rep.checked_mul(sz) {
            Some(v) => v,
            None => return Err("total struct size overflow"),
        };
        total = match aligned.checked_add(step) {
            Some(v) => v,
            None => return Err("total struct size overflow"),
        };
        tokens.push(FormatToken {
            code: ch,
            count: rep,
            offset: aligned,
            size: sz,
        });
        i += 1;
    }

    if has_count {
        return Err("repeat count given without format specifier");
    }

    Ok((big_endian, total, tokens))
}

#[inline]
fn push_u64_bytes_as_u8(out: &mut [u8], pos: usize, encoded: &[u64]) {
    for (k, &b) in encoded.iter().enumerate() {
        out[pos + k] = (b & 0xFF) as u8;
    }
}

#[inline]
fn slice_to_u64_vec(src: &[u8]) -> Vec<u64> {
    src.iter().map(|&b| b as u64).collect()
}

fn val_as_i64(v: &StructVal) -> Result<i64, &'static str> {
    match v.tag {
        0 => Ok(v.i_val),
        3 => Ok(if v.i_val != 0 { 1 } else { 0 }),
        1 => i64::try_from(v.u_val).map_err(|_| "argument out of range"),
        _ => Err("required argument is not an integer"),
    }
}

fn val_as_u64(v: &StructVal) -> Result<u64, &'static str> {
    match v.tag {
        1 => Ok(v.u_val),
        0 => {
            if v.i_val < 0 {
                Err("argument out of range")
            } else {
                Ok(v.i_val as u64)
            }
        }
        3 => Ok(if v.i_val != 0 { 1 } else { 0 }),
        _ => Err("required argument is not an integer"),
    }
}

fn val_as_f64(v: &StructVal) -> Result<f64, &'static str> {
    match v.tag {
        2 => Ok(v.f_val),
        0 => Ok(v.i_val as f64),
        1 => Ok(v.u_val as f64),
        3 => Ok(if v.i_val != 0 { 1.0 } else { 0.0 }),
        _ => Err("required argument is not a float"),
    }
}

#[no_mangle]
pub extern "C" fn py_struct_calcsize(fmt_ptr: *const u8, fmt_len: usize) -> i64 {
    if fmt_len == 0 {
        return 0;
    }
    if fmt_ptr.is_null() {
        return -1;
    }
    let fmt = unsafe { std::slice::from_raw_parts(fmt_ptr, fmt_len) };
    let fmt_u64 = slice_to_u64_vec(fmt);
    struct_calcsize_bytes(&fmt_u64, native_long_size())
}

#[no_mangle]
pub extern "C" fn py_struct_pack(
    fmt_ptr: *const u8,
    fmt_len: usize,
    vals_ptr: *const StructVal,
    vals_len: usize,
) -> ByteBuf {
    let fmt = if fmt_ptr.is_null() || fmt_len == 0 {
        &[][..]
    } else {
        unsafe { std::slice::from_raw_parts(fmt_ptr, fmt_len) }
    };
    let (big_endian, total_size, tokens) = match parse_struct_format(fmt) {
        Ok(x) => x,
        Err(msg) => return ByteBuf::error(1, msg),
    };
    let vals = if vals_ptr.is_null() || vals_len == 0 {
        &[][..]
    } else {
        unsafe { std::slice::from_raw_parts(vals_ptr, vals_len) }
    };

    let mut out = vec![0u8; total_size];
    let mut arg_idx: usize = 0;

    for tok in tokens {
        match tok.code {
            b'x' => {
                // Already zero-initialized.
            }
            b's' => {
                if arg_idx >= vals.len() {
                    return ByteBuf::error(4, "pack expected more items");
                }
                let v = &vals[arg_idx];
                arg_idx += 1;
                if v.tag != 4 {
                    return ByteBuf::error(5, "argument for 's' must be a bytes object");
                }
                let src = if v.b_ptr.is_null() || v.b_len == 0 {
                    &[][..]
                } else {
                    unsafe { std::slice::from_raw_parts(v.b_ptr, v.b_len) }
                };
                let copy_len = src.len().min(tok.count);
                out[tok.offset..tok.offset + copy_len].copy_from_slice(&src[..copy_len]);
            }
            b'p' => {
                if arg_idx >= vals.len() {
                    return ByteBuf::error(4, "pack expected more items");
                }
                let v = &vals[arg_idx];
                arg_idx += 1;
                if v.tag != 4 {
                    return ByteBuf::error(5, "argument for 'p' must be a bytes object");
                }
                if tok.count > 0 {
                    let src = if v.b_ptr.is_null() || v.b_len == 0 {
                        &[][..]
                    } else {
                        unsafe { std::slice::from_raw_parts(v.b_ptr, v.b_len) }
                    };
                    let max_len = (tok.count - 1).min(255);
                    let actual_len = src.len().min(max_len);
                    out[tok.offset] = actual_len as u8;
                    out[tok.offset + 1..tok.offset + 1 + actual_len]
                        .copy_from_slice(&src[..actual_len]);
                }
            }
            _ => {
                for r in 0..tok.count {
                    if arg_idx >= vals.len() {
                        return ByteBuf::error(4, "pack expected more items");
                    }
                    let v = &vals[arg_idx];
                    arg_idx += 1;
                    let pos = tok.offset + r * tok.size;

                    match tok.code {
                        b'c' => {
                            if v.tag != 4 {
                                return ByteBuf::error(5, "char format requires a bytes object of length 1");
                            }
                            if v.b_len != 1 || v.b_ptr.is_null() {
                                return ByteBuf::error(5, "char format requires a bytes object of length 1");
                            }
                            let b = unsafe { *v.b_ptr };
                            out[pos] = b;
                        }
                        b'?' => {
                            let truthy = match v.tag {
                                0 => v.i_val != 0,
                                1 => v.u_val != 0,
                                2 => v.f_val != 0.0,
                                3 => v.i_val != 0,
                                4 => v.b_len != 0,
                                _ => false,
                            };
                            out[pos] = if truthy { 1 } else { 0 };
                        }
                        b'b' => {
                            let iv = match val_as_i64(v) {
                                Ok(x) => x,
                                Err(msg) => return ByteBuf::error(2, msg),
                            };
                            if !(-128..=127).contains(&iv) {
                                return ByteBuf::error(2, "'b' format requires -128 <= number <= 127");
                            }
                            out[pos] = (iv as i8) as u8;
                        }
                        b'B' => {
                            let uv = match val_as_u64(v) {
                                Ok(x) => x,
                                Err(msg) => return ByteBuf::error(2, msg),
                            };
                            if uv > 255 {
                                return ByteBuf::error(2, "'B' format requires 0 <= number <= 255");
                            }
                            out[pos] = uv as u8;
                        }
                        b'h' => {
                            let iv = match val_as_i64(v) {
                                Ok(x) => x,
                                Err(msg) => return ByteBuf::error(2, msg),
                            };
                            if !(-32768..=32767).contains(&iv) {
                                return ByteBuf::error(2, "'h' format requires -32768 <= number <= 32767");
                            }
                            let bits = (iv as i16) as u16 as u64;
                            let enc = if big_endian {
                                pack_u16_be(bits)
                            } else {
                                pack_u16_le(bits)
                            };
                            push_u64_bytes_as_u8(&mut out, pos, &enc);
                        }
                        b'H' => {
                            let uv = match val_as_u64(v) {
                                Ok(x) => x,
                                Err(msg) => return ByteBuf::error(2, msg),
                            };
                            if uv > 65535 {
                                return ByteBuf::error(2, "'H' format requires 0 <= number <= 65535");
                            }
                            let enc = if big_endian {
                                pack_u16_be(uv)
                            } else {
                                pack_u16_le(uv)
                            };
                            push_u64_bytes_as_u8(&mut out, pos, &enc);
                        }
                        b'i' => {
                            let iv = match val_as_i64(v) {
                                Ok(x) => x,
                                Err(msg) => return ByteBuf::error(2, msg),
                            };
                            if !(i32::MIN as i64..=i32::MAX as i64).contains(&iv) {
                                return ByteBuf::error(2, "'i' format requires -2147483648 <= number <= 2147483647");
                            }
                            let bits = (iv as i32) as u32 as u64;
                            let enc = if big_endian {
                                pack_u32_be(bits)
                            } else {
                                pack_u32_le(bits)
                            };
                            push_u64_bytes_as_u8(&mut out, pos, &enc);
                        }
                        b'I' => {
                            let uv = match val_as_u64(v) {
                                Ok(x) => x,
                                Err(msg) => return ByteBuf::error(2, msg),
                            };
                            if uv > u32::MAX as u64 {
                                return ByteBuf::error(2, "'I' format requires 0 <= number <= 4294967295");
                            }
                            let enc = if big_endian {
                                pack_u32_be(uv)
                            } else {
                                pack_u32_le(uv)
                            };
                            push_u64_bytes_as_u8(&mut out, pos, &enc);
                        }
                        b'l' => {
                            let iv = match val_as_i64(v) {
                                Ok(x) => x,
                                Err(msg) => return ByteBuf::error(2, msg),
                            };
                            if tok.size == 4 {
                                if !(i32::MIN as i64..=i32::MAX as i64).contains(&iv) {
                                    return ByteBuf::error(2, "'l' format requires -2147483648 <= number <= 2147483647");
                                }
                                let bits = (iv as i32) as u32 as u64;
                                let enc = if big_endian {
                                    pack_u32_be(bits)
                                } else {
                                    pack_u32_le(bits)
                                };
                                push_u64_bytes_as_u8(&mut out, pos, &enc);
                            } else {
                                let bits = iv as u64;
                                let enc = if big_endian {
                                    pack_u64_be(bits)
                                } else {
                                    pack_u64_le(bits)
                                };
                                push_u64_bytes_as_u8(&mut out, pos, &enc);
                            }
                        }
                        b'L' => {
                            let uv = match val_as_u64(v) {
                                Ok(x) => x,
                                Err(msg) => return ByteBuf::error(2, msg),
                            };
                            if tok.size == 4 {
                                if uv > u32::MAX as u64 {
                                    return ByteBuf::error(2, "'L' format requires 0 <= number <= 4294967295");
                                }
                                let enc = if big_endian {
                                    pack_u32_be(uv)
                                } else {
                                    pack_u32_le(uv)
                                };
                                push_u64_bytes_as_u8(&mut out, pos, &enc);
                            } else {
                                let enc = if big_endian {
                                    pack_u64_be(uv)
                                } else {
                                    pack_u64_le(uv)
                                };
                                push_u64_bytes_as_u8(&mut out, pos, &enc);
                            }
                        }
                        b'q' => {
                            let iv = match val_as_i64(v) {
                                Ok(x) => x,
                                Err(msg) => return ByteBuf::error(2, msg),
                            };
                            let bits = iv as u64;
                            let enc = if big_endian {
                                pack_u64_be(bits)
                            } else {
                                pack_u64_le(bits)
                            };
                            push_u64_bytes_as_u8(&mut out, pos, &enc);
                        }
                        b'Q' => {
                            let uv = match val_as_u64(v) {
                                Ok(x) => x,
                                Err(msg) => return ByteBuf::error(2, msg),
                            };
                            let enc = if big_endian {
                                pack_u64_be(uv)
                            } else {
                                pack_u64_le(uv)
                            };
                            push_u64_bytes_as_u8(&mut out, pos, &enc);
                        }
                        b'f' => {
                            let fv = match val_as_f64(v) {
                                Ok(x) => x,
                                Err(msg) => return ByteBuf::error(5, msg),
                            };
                            let bits = (fv as f32).to_bits() as u64;
                            let enc = if big_endian {
                                pack_u32_be(bits)
                            } else {
                                pack_u32_le(bits)
                            };
                            push_u64_bytes_as_u8(&mut out, pos, &enc);
                        }
                        b'd' => {
                            let fv = match val_as_f64(v) {
                                Ok(x) => x,
                                Err(msg) => return ByteBuf::error(5, msg),
                            };
                            let bits = fv.to_bits();
                            let enc = if big_endian {
                                pack_u64_be(bits)
                            } else {
                                pack_u64_le(bits)
                            };
                            push_u64_bytes_as_u8(&mut out, pos, &enc);
                        }
                        _ => return ByteBuf::error(1, "bad char in struct format"),
                    }
                }
            }
        }
    }

    if arg_idx != vals.len() {
        return ByteBuf::error(4, "pack expected fewer items");
    }
    ByteBuf::from_vec(out)
}

#[no_mangle]
pub extern "C" fn py_struct_unpack(
    fmt_ptr: *const u8,
    fmt_len: usize,
    buf_ptr: *const u8,
    buf_len: usize,
) -> ByteBuf {
    let fmt = if fmt_ptr.is_null() || fmt_len == 0 {
        &[][..]
    } else {
        unsafe { std::slice::from_raw_parts(fmt_ptr, fmt_len) }
    };
    let (big_endian, total_size, tokens) = match parse_struct_format(fmt) {
        Ok(x) => x,
        Err(msg) => return ByteBuf::error(1, msg),
    };
    if buf_len != total_size {
        return ByteBuf::error(3, "unpack requires a buffer of the exact format size");
    }
    let buf = if buf_ptr.is_null() || buf_len == 0 {
        &[][..]
    } else {
        unsafe { std::slice::from_raw_parts(buf_ptr, buf_len) }
    };
    let buf_u64 = slice_to_u64_vec(buf);

    // Tagged stream:
    //   0 + i64 LE
    //   1 + u64 LE
    //   2 + f64 LE
    //   3 + u8 (bool)
    //   4 + u64 LE len + raw bytes
    let mut out: Vec<u8> = Vec::new();

    for tok in tokens {
        match tok.code {
            b'x' => {}
            b's' => {
                out.push(4);
                out.extend_from_slice(&(tok.count as u64).to_le_bytes());
                out.extend_from_slice(&buf[tok.offset..tok.offset + tok.count]);
            }
            b'p' => {
                out.push(4);
                if tok.count == 0 {
                    out.extend_from_slice(&0u64.to_le_bytes());
                } else {
                    let mut plen = buf[tok.offset] as usize;
                    if plen >= tok.count {
                        plen = tok.count - 1;
                    }
                    out.extend_from_slice(&(plen as u64).to_le_bytes());
                    out.extend_from_slice(&buf[tok.offset + 1..tok.offset + 1 + plen]);
                }
            }
            _ => {
                for r in 0..tok.count {
                    let pos = tok.offset + r * tok.size;
                    match tok.code {
                        b'c' => {
                            out.push(4);
                            out.extend_from_slice(&1u64.to_le_bytes());
                            out.push(buf[pos]);
                        }
                        b'?' => {
                            out.push(3);
                            out.push(if buf[pos] != 0 { 1 } else { 0 });
                        }
                        b'b' => {
                            let val = u8_to_i8(buf_u64[pos] as i64);
                            out.push(0);
                            out.extend_from_slice(&val.to_le_bytes());
                        }
                        b'B' => {
                            let val = buf_u64[pos];
                            out.push(1);
                            out.extend_from_slice(&val.to_le_bytes());
                        }
                        b'h' => {
                            let raw = if big_endian {
                                unpack_u16_be(&buf_u64, pos as i32)
                            } else {
                                unpack_u16_le(&buf_u64, pos as i32)
                            };
                            let val = u16_to_i16(raw as i64);
                            out.push(0);
                            out.extend_from_slice(&val.to_le_bytes());
                        }
                        b'H' => {
                            let val = if big_endian {
                                unpack_u16_be(&buf_u64, pos as i32)
                            } else {
                                unpack_u16_le(&buf_u64, pos as i32)
                            };
                            out.push(1);
                            out.extend_from_slice(&val.to_le_bytes());
                        }
                        b'i' => {
                            let raw = if big_endian {
                                unpack_u32_be(&buf_u64, pos as i32)
                            } else {
                                unpack_u32_le(&buf_u64, pos as i32)
                            };
                            let val = u32_to_i32(raw as i64);
                            out.push(0);
                            out.extend_from_slice(&val.to_le_bytes());
                        }
                        b'I' => {
                            let val = if big_endian {
                                unpack_u32_be(&buf_u64, pos as i32)
                            } else {
                                unpack_u32_le(&buf_u64, pos as i32)
                            };
                            out.push(1);
                            out.extend_from_slice(&val.to_le_bytes());
                        }
                        b'l' => {
                            let val = if tok.size == 4 {
                                let raw = if big_endian {
                                    unpack_u32_be(&buf_u64, pos as i32)
                                } else {
                                    unpack_u32_le(&buf_u64, pos as i32)
                                };
                                u32_to_i32(raw as i64)
                            } else {
                                let raw = if big_endian {
                                    unpack_u64_be(&buf_u64, pos as i32)
                                } else {
                                    unpack_u64_le(&buf_u64, pos as i32)
                                };
                                raw as i64
                            };
                            out.push(0);
                            out.extend_from_slice(&val.to_le_bytes());
                        }
                        b'L' => {
                            let val = if tok.size == 4 {
                                if big_endian {
                                    unpack_u32_be(&buf_u64, pos as i32)
                                } else {
                                    unpack_u32_le(&buf_u64, pos as i32)
                                }
                            } else if big_endian {
                                unpack_u64_be(&buf_u64, pos as i32)
                            } else {
                                unpack_u64_le(&buf_u64, pos as i32)
                            };
                            out.push(1);
                            out.extend_from_slice(&val.to_le_bytes());
                        }
                        b'q' => {
                            let raw = if big_endian {
                                unpack_u64_be(&buf_u64, pos as i32)
                            } else {
                                unpack_u64_le(&buf_u64, pos as i32)
                            };
                            let val = raw as i64;
                            out.push(0);
                            out.extend_from_slice(&val.to_le_bytes());
                        }
                        b'Q' => {
                            let val = if big_endian {
                                unpack_u64_be(&buf_u64, pos as i32)
                            } else {
                                unpack_u64_le(&buf_u64, pos as i32)
                            };
                            out.push(1);
                            out.extend_from_slice(&val.to_le_bytes());
                        }
                        b'f' => {
                            let bits = if big_endian {
                                unpack_u32_be(&buf_u64, pos as i32)
                            } else {
                                unpack_u32_le(&buf_u64, pos as i32)
                            };
                            let val = f32::from_bits(bits as u32) as f64;
                            out.push(2);
                            out.extend_from_slice(&val.to_le_bytes());
                        }
                        b'd' => {
                            let bits = if big_endian {
                                unpack_u64_be(&buf_u64, pos as i32)
                            } else {
                                unpack_u64_le(&buf_u64, pos as i32)
                            };
                            let val = f64::from_bits(bits);
                            out.push(2);
                            out.extend_from_slice(&val.to_le_bytes());
                        }
                        _ => return ByteBuf::error(1, "bad char in struct format"),
                    }
                }
            }
        }
    }

    ByteBuf::from_vec(out)
}

// ── 4. Operator fast-path FFI ───────────────────────────────────

#[no_mangle]
pub extern "C" fn py_op_add_i64_checked(a: i64, b: i64, out: *mut i64) -> i32 {
    if out.is_null() {
        return 1;
    }
    match a.checked_add(b) {
        Some(v) => {
            unsafe {
                *out = v;
            }
            0
        }
        None => 1,
    }
}

#[no_mangle]
pub extern "C" fn py_op_sub_i64_checked(a: i64, b: i64, out: *mut i64) -> i32 {
    if out.is_null() {
        return 1;
    }
    match a.checked_sub(b) {
        Some(v) => {
            unsafe {
                *out = v;
            }
            0
        }
        None => 1,
    }
}

#[no_mangle]
pub extern "C" fn py_op_mul_i64_checked(a: i64, b: i64, out: *mut i64) -> i32 {
    if out.is_null() {
        return 1;
    }
    match a.checked_mul(b) {
        Some(v) => {
            unsafe {
                *out = v;
            }
            0
        }
        None => 1,
    }
}

#[no_mangle]
pub extern "C" fn py_op_add_f64(a: f64, b: f64) -> f64 {
    a + b
}

#[no_mangle]
pub extern "C" fn py_op_sub_f64(a: f64, b: f64) -> f64 {
    a - b
}

#[no_mangle]
pub extern "C" fn py_op_mul_f64(a: f64, b: f64) -> f64 {
    a * b
}
