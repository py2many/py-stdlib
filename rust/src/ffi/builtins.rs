use crate::ffi::common::{slice_to_str, ByteBuf};
use crate::gen::builtins_chars::{
    ascii_escape_codepoints, chr_utf8_len, int_to_base_bytes, is_valid_unicode,
    utf8_encode_scalar, utf8_to_ord,
};
use crate::gen::builtins_math::{
    abs_i64, divmod_q, divmod_r, max_i64, min_i64, pow_i64, pow_mod_i64, round_half_even_i64,
    sum_i64,
};
use crate::gen::builtins_parse::{
    complex_add_im, complex_add_re, complex_mul_im, complex_mul_re, parse_int_radix,
    parse_int_valid, validate_utf8,
};
use crate::gen::builtins_seq::{
    all_bool, any_bool, filter_gt_i64, map_add_i64, mergesort_i64, range_at, range_len,
    reverse_i64, slice_clamp_start, slice_clamp_stop, slice_len,
};

// ── 1. Math cores ───────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_builtins_abs_i64(x: i64) -> i64 {
    abs_i64(x)
}

#[no_mangle]
pub extern "C" fn py_builtins_min_i64(a: i64, b: i64) -> i64 {
    min_i64(a, b)
}

#[no_mangle]
pub extern "C" fn py_builtins_max_i64(a: i64, b: i64) -> i64 {
    max_i64(a, b)
}

#[no_mangle]
pub extern "C" fn py_builtins_sum_i64(xs: *const i64, len: usize) -> i64 {
    if xs.is_null() || len == 0 {
        return 0;
    }
    let slice = unsafe { std::slice::from_raw_parts(xs, len) };
    let v: Vec<i64> = slice.to_vec();
    sum_i64(&v)
}

#[no_mangle]
pub extern "C" fn py_builtins_divmod_q(a: i64, b: i64) -> i64 {
    divmod_q(a, b)
}

#[no_mangle]
pub extern "C" fn py_builtins_divmod_r(a: i64, b: i64) -> i64 {
    divmod_r(a, b)
}

#[no_mangle]
pub extern "C" fn py_builtins_pow_i64(base: i64, exp: i64) -> i64 {
    pow_i64(base, exp)
}

#[no_mangle]
pub extern "C" fn py_builtins_pow_mod_i64(base: i64, exp: i64, modulus: i64) -> i64 {
    pow_mod_i64(base, exp, modulus)
}

#[no_mangle]
pub extern "C" fn py_builtins_round_half_even_i64(num: i64, den: i64) -> i64 {
    round_half_even_i64(num, den)
}

#[no_mangle]
pub extern "C" fn py_builtins_round_f64(x: f64, ndigits: i32) -> f64 {
    if !x.is_finite() {
        return x;
    }
    if ndigits == 0 {
        return x.round_ties_even();
    }
    let factor = 10f64.powi(ndigits);
    if !factor.is_finite() || factor == 0.0 {
        return x;
    }
    (x * factor).round_ties_even() / factor
}

// ── 2. Character & base cores ───────────────────────────────────

#[no_mangle]
pub extern "C" fn py_builtins_is_valid_unicode(c: i64) -> bool {
    is_valid_unicode(c)
}

#[no_mangle]
pub extern "C" fn py_builtins_chr_utf8_len(c: u32) -> i32 {
    if !is_valid_unicode(c as i64) {
        return -1;
    }
    chr_utf8_len(c as i32)
}

#[no_mangle]
pub extern "C" fn py_builtins_chr_utf8(c: u32) -> ByteBuf {
    if !is_valid_unicode(c as i64) || (0xD800..=0xDFFF).contains(&c) {
        return ByteBuf::error(1, "invalid unicode scalar");
    }
    let encoded = utf8_encode_scalar(c as i64);
    let bytes: Vec<u8> = encoded.into_iter().map(|b| b as u8).collect();
    ByteBuf::from_vec(bytes)
}

#[no_mangle]
pub extern "C" fn py_builtins_utf8_to_ord(ptr: *const u8, len: usize) -> i64 {
    if ptr.is_null() || len == 0 || len > 4 {
        return -1;
    }
    let slice = unsafe { std::slice::from_raw_parts(ptr, len) };
    let v: Vec<i64> = slice.iter().map(|&b| b as i64).collect();
    utf8_to_ord(&v)
}

#[no_mangle]
pub extern "C" fn py_builtins_int_to_base(n: i64, radix: i32) -> ByteBuf {
    if radix != 2 && radix != 8 && radix != 16 {
        return ByteBuf::error(1, "invalid radix");
    }
    let encoded = int_to_base_bytes(n, radix as i64);
    let bytes: Vec<u8> = encoded.into_iter().map(|b| b as u8).collect();
    ByteBuf::from_vec(bytes)
}

#[no_mangle]
pub extern "C" fn py_builtins_ascii_escape(ptr: *const u8, len: usize) -> ByteBuf {
    let s = match unsafe { slice_to_str(ptr, len) } {
        Ok(st) => st,
        Err(_) => return ByteBuf::error(1, "invalid utf-8"),
    };
    let cps: Vec<i64> = s.chars().map(|ch| ch as u32 as i64).collect();
    let escaped = ascii_escape_codepoints(&cps);
    let bytes: Vec<u8> = escaped.into_iter().map(|b| b as u8).collect();
    ByteBuf::from_vec(bytes)
}

// ── 3. Sequence / range / slice / sort / HOF cores ──────────────

#[no_mangle]
pub extern "C" fn py_builtins_range_len(start: i64, stop: i64, step: i64) -> i64 {
    if step == 0 {
        return 0;
    }
    if step > 0 {
        if start >= stop {
            return 0;
        }
        if stop.checked_sub(start).and_then(|d| d.checked_sub(1)).is_none() {
            return -1;
        }
    } else {
        if start <= stop {
            return 0;
        }
        if start
            .checked_sub(stop)
            .and_then(|d| d.checked_sub(1))
            .is_none()
            || step == i64::MIN
        {
            return -1;
        }
    }
    range_len(start, stop, step)
}

#[no_mangle]
pub extern "C" fn py_builtins_range_at(start: i64, step: i64, idx: i64) -> i64 {
    range_at(start, step, idx)
}

#[no_mangle]
pub extern "C" fn py_builtins_slice_clamp_start(length: i64, start: i64, step: i64) -> i64 {
    slice_clamp_start(length, start, step)
}

#[no_mangle]
pub extern "C" fn py_builtins_slice_clamp_stop(length: i64, stop: i64, step: i64) -> i64 {
    slice_clamp_stop(length, stop, step)
}

#[no_mangle]
pub extern "C" fn py_builtins_slice_len(length: i64, start: i64, stop: i64, step: i64) -> i64 {
    slice_len(length, start, stop, step)
}

#[no_mangle]
pub extern "C" fn py_builtins_sort_i64(xs: *const i64, len: usize, out: *mut i64) {
    if xs.is_null() || out.is_null() || len == 0 {
        return;
    }
    let slice = unsafe { std::slice::from_raw_parts(xs, len) };
    let v: Vec<i64> = slice.to_vec();
    let sorted = mergesort_i64(&v);
    let out_slice = unsafe { std::slice::from_raw_parts_mut(out, len) };
    out_slice.copy_from_slice(&sorted);
}

#[no_mangle]
pub extern "C" fn py_builtins_reverse_i64(xs: *const i64, len: usize, out: *mut i64) {
    if xs.is_null() || out.is_null() || len == 0 {
        return;
    }
    let slice = unsafe { std::slice::from_raw_parts(xs, len) };
    let v: Vec<i64> = slice.to_vec();
    let rev = reverse_i64(&v);
    let out_slice = unsafe { std::slice::from_raw_parts_mut(out, len) };
    out_slice.copy_from_slice(&rev);
}

#[no_mangle]
pub extern "C" fn py_builtins_all_bool(xs: *const u8, len: usize) -> bool {
    if xs.is_null() || len == 0 {
        return true;
    }
    let slice = unsafe { std::slice::from_raw_parts(xs, len) };
    let v: Vec<bool> = slice.iter().map(|&b| b != 0).collect();
    all_bool(&v)
}

#[no_mangle]
pub extern "C" fn py_builtins_any_bool(xs: *const u8, len: usize) -> bool {
    if xs.is_null() || len == 0 {
        return false;
    }
    let slice = unsafe { std::slice::from_raw_parts(xs, len) };
    let v: Vec<bool> = slice.iter().map(|&b| b != 0).collect();
    any_bool(&v)
}

#[no_mangle]
pub extern "C" fn py_builtins_map_add_i64(
    xs: *const i64,
    len: usize,
    delta: i64,
    out: *mut i64,
) {
    if xs.is_null() || out.is_null() || len == 0 {
        return;
    }
    let slice = unsafe { std::slice::from_raw_parts(xs, len) };
    let v: Vec<i64> = slice.to_vec();
    let mapped = map_add_i64(&v, delta);
    let out_slice = unsafe { std::slice::from_raw_parts_mut(out, len) };
    out_slice.copy_from_slice(&mapped);
}

#[no_mangle]
pub extern "C" fn py_builtins_filter_gt_i64(
    xs: *const i64,
    len: usize,
    threshold: i64,
    out: *mut i64,
) -> usize {
    if xs.is_null() || out.is_null() || len == 0 {
        return 0;
    }
    let slice = unsafe { std::slice::from_raw_parts(xs, len) };
    let v: Vec<i64> = slice.to_vec();
    let kept = filter_gt_i64(&v, threshold);
    let out_slice = unsafe { std::slice::from_raw_parts_mut(out, kept.len()) };
    out_slice.copy_from_slice(&kept);
    kept.len()
}

// ── 4. Parse & validation cores ─────────────────────────────────

#[no_mangle]
pub extern "C" fn py_builtins_parse_int_radix(
    ptr: *const u8,
    len: usize,
    radix: i32,
    out: *mut i64,
) -> i32 {
    if ptr.is_null() || out.is_null() || len == 0 || !(2..=36).contains(&radix) {
        return 1;
    }
    let slice = unsafe { std::slice::from_raw_parts(ptr, len) };
    let codes: Vec<i64> = slice.iter().map(|&b| b as i64).collect();
    if !parse_int_valid(&codes, radix as i64) {
        return 1;
    }
    unsafe {
        *out = parse_int_radix(&codes, radix as i64);
    }
    0
}

#[no_mangle]
pub extern "C" fn py_builtins_validate_utf8(ptr: *const u8, len: usize) -> bool {
    if len == 0 {
        return true;
    }
    if ptr.is_null() {
        return false;
    }
    let slice = unsafe { std::slice::from_raw_parts(ptr, len) };
    let v: Vec<i64> = slice.iter().map(|&b| b as i64).collect();
    validate_utf8(&v)
}

#[no_mangle]
pub extern "C" fn py_builtins_complex_add_re(ar: i64, ai: i64, br: i64, bi: i64) -> i64 {
    complex_add_re(ar, ai, br, bi)
}

#[no_mangle]
pub extern "C" fn py_builtins_complex_add_im(ar: i64, ai: i64, br: i64, bi: i64) -> i64 {
    complex_add_im(ar, ai, br, bi)
}

#[no_mangle]
pub extern "C" fn py_builtins_complex_mul_re(ar: i64, ai: i64, br: i64, bi: i64) -> i64 {
    complex_mul_re(ar, ai, br, bi)
}

#[no_mangle]
pub extern "C" fn py_builtins_complex_mul_im(ar: i64, ai: i64, br: i64, bi: i64) -> i64 {
    complex_mul_im(ar, ai, br, bi)
}
