#![allow(dead_code)]
#![allow(clippy::assertions_on_constants)]
#![allow(clippy::bool_comparison)]
#![allow(clippy::collapsible_else_if)]
#![allow(clippy::comparison_to_empty)]
#![allow(clippy::double_parens)] // https://github.com/adsharma/py2many/issues/17
#![allow(clippy::eq_op)]
#![allow(clippy::let_with_type_underscore)]
#![allow(clippy::map_identity)]
#![allow(clippy::needless_return)]
#![allow(clippy::nonminimal_bool)]
#![allow(clippy::partialeq_to_none)]
#![allow(clippy::print_literal)]
#![allow(clippy::ptr_arg)]
#![allow(clippy::redundant_static_lifetimes)] // https://github.com/adsharma/py2many/issues/266
#![allow(clippy::unnecessary_cast)]
#![allow(clippy::upper_case_acronyms)]
#![allow(clippy::useless_vec)]
#![allow(non_camel_case_types)]
#![allow(non_snake_case)]
#![allow(non_upper_case_globals)]
#![allow(unused_imports)]
#![allow(unused_mut)]
#![allow(unused_parens)]

use std::collections;

pub type ByteVal = i32;
pub type AlignVal = i32;
pub type EndianMode = i32;
pub fn is_struct_ws(ch: u64) -> bool {
    return match ch {
        32 => true,
        9 => true,
        10 => true,
        11 => true,
        12 => true,
        13 => true,
        _ => false,
    };
}

pub fn parse_endian_mode(ch: u64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    let two: i64 = 2;
    let three: i64 = 3;
    let four: i64 = 4;
    let neg1: i64 = (zero - one);
    return match ch {
        64 => zero,
        61 => one,
        60 => two,
        62 => three,
        33 => four,
        _ => neg1,
    };
}

pub fn field_size(ch: u64, native_long: i64) -> i64 {
    let z: i64 = 0;
    let s1: i64 = 1;
    let s2: i64 = 2;
    let s4: i64 = 4;
    let s8: i64 = 8;
    return match ch {
        120 => s1,
        99 => s1,
        98 => s1,
        66 => s1,
        63 => s1,
        104 => s2,
        72 => s2,
        105 => s4,
        73 => s4,
        108 => native_long,
        76 => native_long,
        113 => s8,
        81 => s8,
        102 => s4,
        100 => s8,
        115 => s1,
        112 => s1,
        _ => z,
    };
}

pub fn field_align(ch: u64, native_mode: bool, native_long: i64) -> i64 {
    let z: i64 = 0;
    let s1: i64 = 1;
    let s2: i64 = 2;
    let s4: i64 = 4;
    let s8: i64 = 8;
    if !(native_mode) {
        return s1;
    }
    return match ch {
        120 => s1,
        99 => s1,
        98 => s1,
        66 => s1,
        63 => s1,
        115 => s1,
        112 => s1,
        104 => s2,
        72 => s2,
        105 => s4,
        73 => s4,
        108 => native_long,
        76 => native_long,
        113 => s8,
        81 => s8,
        102 => s4,
        100 => s8,
        _ => z,
    };
}

pub fn align_offset(offset: i64, align: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    if align <= one {
        return offset;
    }
    let rem: i64 = (offset % align);
    if rem == zero {
        return offset;
    }
    return (offset + (align - rem));
}

pub fn is_ascii_digit(ch: u64) -> bool {
    return ch >= 48 && ch <= 57;
}

pub fn struct_calcsize_bytes(fmt: &Vec<u64>, native_long: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    let four: i64 = 4;
    let eight: i64 = 8;
    let ten: i64 = 10;
    let neg1: i64 = (zero - one);
    let n: i32 = fmt.len() as i32;
    if n == 0 {
        return zero;
    }
    if native_long != four && native_long != eight {
        return neg1;
    }
    let mut i: i32 = 0;
    let mut mode: i64 = zero;
    let first_ch: u64 = fmt[i as usize];
    let parsed_mode: i64 = parse_endian_mode(first_ch);
    if parsed_mode >= zero {
        mode = parsed_mode;
        i += 1;
    }
    let native_mode: bool = mode == zero;
    let long_sz: i64 = if native_mode { native_long } else { four };
    let mut total: i64 = zero;
    let mut count: i64 = zero;
    let mut has_count: bool = false;
    while i < n {
        let ch: u64 = fmt[i as usize];
        if is_struct_ws(ch) {
            i += 1;
            continue;
        }
        if is_ascii_digit(ch) {
            let mut d: i64 = zero;
            d = match ch {
                48 => 0,
                49 => 1,
                50 => 2,
                51 => 3,
                52 => 4,
                53 => 5,
                54 => 6,
                55 => 7,
                56 => 8,
                _ => 9,
            };
            count = ((count * ten) + d);
            has_count = true;
            i += 1;
            continue;
        }
        let sz: i64 = field_size(ch, long_sz);
        if sz == zero {
            return neg1;
        }
        let al: i64 = field_align(ch, native_mode, long_sz);
        if al <= zero {
            return neg1;
        }
        let rep: i64 = if has_count { count } else { one };
        count = zero;
        has_count = false;
        total = align_offset(total, al);
        total += (rep * sz);
        i += 1;
    }
    if has_count {
        return neg1;
    }
    return total;
}

pub fn _mask_u8(x: u64) -> u64 {
    return (x & (255 as u64));
}

pub fn pack_u16_le(v: u64) -> Vec<u64> {
    return vec![_mask_u8(v), _mask_u8((v >> (8 as u64)))];
}

pub fn pack_u16_be(v: u64) -> Vec<u64> {
    return vec![_mask_u8((v >> (8 as u64))), _mask_u8(v)];
}

pub fn unpack_u16_le(bs: &Vec<u64>, offset: i32) -> u64 {
    let b0: u64 = _mask_u8(bs[offset as usize]);
    let b1: u64 = _mask_u8(bs[(offset + 1) as usize]);
    return (b0 | (b1 << (8 as u64)));
}

pub fn unpack_u16_be(bs: &Vec<u64>, offset: i32) -> u64 {
    let b0: u64 = _mask_u8(bs[offset as usize]);
    let b1: u64 = _mask_u8(bs[(offset + 1) as usize]);
    return ((b0 << (8 as u64)) | b1);
}

pub fn pack_u32_le(v: u64) -> Vec<u64> {
    return vec![
        _mask_u8(v),
        _mask_u8((v >> (8 as u64))),
        _mask_u8((v >> (16 as u64))),
        _mask_u8((v >> (24 as u64))),
    ];
}

pub fn pack_u32_be(v: u64) -> Vec<u64> {
    return vec![
        _mask_u8((v >> (24 as u64))),
        _mask_u8((v >> (16 as u64))),
        _mask_u8((v >> (8 as u64))),
        _mask_u8(v),
    ];
}

pub fn unpack_u32_le(bs: &Vec<u64>, offset: i32) -> u64 {
    let b0: u64 = _mask_u8(bs[offset as usize]);
    let b1: u64 = _mask_u8(bs[(offset + 1) as usize]);
    let b2: u64 = _mask_u8(bs[(offset + 2) as usize]);
    let b3: u64 = _mask_u8(bs[(offset + 3) as usize]);
    return (((b0 | (b1 << (8 as u64))) | (b2 << (16 as u64))) | (b3 << (24 as u64)));
}

pub fn unpack_u32_be(bs: &Vec<u64>, offset: i32) -> u64 {
    let b0: u64 = _mask_u8(bs[offset as usize]);
    let b1: u64 = _mask_u8(bs[(offset + 1) as usize]);
    let b2: u64 = _mask_u8(bs[(offset + 2) as usize]);
    let b3: u64 = _mask_u8(bs[(offset + 3) as usize]);
    return ((((b0 << (24 as u64)) | (b1 << (16 as u64))) | (b2 << (8 as u64))) | b3);
}

pub fn pack_u64_le(v: u64) -> Vec<u64> {
    return vec![
        _mask_u8(v),
        _mask_u8((v >> (8 as u64))),
        _mask_u8((v >> (16 as u64))),
        _mask_u8((v >> (24 as u64))),
        _mask_u8((v >> (32 as u64))),
        _mask_u8((v >> (40 as u64))),
        _mask_u8((v >> (48 as u64))),
        _mask_u8((v >> (56 as u64))),
    ];
}

pub fn pack_u64_be(v: u64) -> Vec<u64> {
    return vec![
        _mask_u8((v >> (56 as u64))),
        _mask_u8((v >> (48 as u64))),
        _mask_u8((v >> (40 as u64))),
        _mask_u8((v >> (32 as u64))),
        _mask_u8((v >> (24 as u64))),
        _mask_u8((v >> (16 as u64))),
        _mask_u8((v >> (8 as u64))),
        _mask_u8(v),
    ];
}

pub fn unpack_u64_le(bs: &Vec<u64>, offset: i32) -> u64 {
    let b0: u64 = _mask_u8(bs[offset as usize]);
    let b1: u64 = _mask_u8(bs[(offset + 1) as usize]);
    let b2: u64 = _mask_u8(bs[(offset + 2) as usize]);
    let b3: u64 = _mask_u8(bs[(offset + 3) as usize]);
    let b4: u64 = _mask_u8(bs[(offset + 4) as usize]);
    let b5: u64 = _mask_u8(bs[(offset + 5) as usize]);
    let b6: u64 = _mask_u8(bs[(offset + 6) as usize]);
    let b7: u64 = _mask_u8(bs[(offset + 7) as usize]);
    return (((((((b0 | (b1 << (8 as u64))) | (b2 << (16 as u64))) | (b3 << (24 as u64)))
        | (b4 << (32 as u64)))
        | (b5 << (40 as u64)))
        | (b6 << (48 as u64)))
        | (b7 << (56 as u64)));
}

pub fn unpack_u64_be(bs: &Vec<u64>, offset: i32) -> u64 {
    let b0: u64 = _mask_u8(bs[offset as usize]);
    let b1: u64 = _mask_u8(bs[(offset + 1) as usize]);
    let b2: u64 = _mask_u8(bs[(offset + 2) as usize]);
    let b3: u64 = _mask_u8(bs[(offset + 3) as usize]);
    let b4: u64 = _mask_u8(bs[(offset + 4) as usize]);
    let b5: u64 = _mask_u8(bs[(offset + 5) as usize]);
    let b6: u64 = _mask_u8(bs[(offset + 6) as usize]);
    let b7: u64 = _mask_u8(bs[(offset + 7) as usize]);
    return ((((((((b0 << (56 as u64)) | (b1 << (48 as u64))) | (b2 << (40 as u64)))
        | (b3 << (32 as u64)))
        | (b4 << (24 as u64)))
        | (b5 << (16 as u64)))
        | (b6 << (8 as u64)))
        | b7);
}

pub fn u8_to_i8(v: i64) -> i64 {
    let m: i64 = (v & (255 as i64));
    let half: i64 = 128;
    let full: i64 = 256;
    return if m >= half { (m - full) } else { m };
}

pub fn u16_to_i16(v: i64) -> i64 {
    let half: i64 = 32768;
    let full: i64 = 65536;
    let m: i64 = (v % full);
    return if m >= half { (m - full) } else { m };
}

pub fn u32_to_i32(v: i64) -> i64 {
    let one: i64 = 1;
    let half: i64 = (one << (31 as i64));
    let full: i64 = (one << (32 as i64));
    let m: i64 = (v % full);
    return if m >= half { (m - full) } else { m };
}

pub fn lemma_calcsize_native_alignment() -> bool {
    return struct_calcsize_bytes(&vec![], 8) == 0
        && struct_calcsize_bytes(&vec![98, 104, 105], 8) == 8
        && struct_calcsize_bytes(&vec![98, 113, 105], 8) == 20
        && struct_calcsize_bytes(&vec![105, 98], 8) == 5
        && struct_calcsize_bytes(&vec![98, 100], 8) == 16
        && struct_calcsize_bytes(&vec![108], 8) == 8
        && struct_calcsize_bytes(&vec![108], 4) == 4
        && struct_calcsize_bytes(&vec![64, 32, 51, 104], 8) == 6
        && struct_calcsize_bytes(&vec![49, 48, 112], 8) == 10
        && struct_calcsize_bytes(&vec![48, 105], 8) == 0
        && struct_calcsize_bytes(&vec![98, 48, 105], 8) == 4
        && struct_calcsize_bytes(&vec![98, 48, 104], 8) == 2
        && struct_calcsize_bytes(&vec![98, 48, 115], 8) == 1;
}

pub fn lemma_calcsize_standard_packed() -> bool {
    return struct_calcsize_bytes(&vec![60, 98, 104, 105], 8) == 7
        && struct_calcsize_bytes(&vec![62, 98, 113, 105], 8) == 13
        && struct_calcsize_bytes(&vec![33, 108, 76], 8) == 8
        && struct_calcsize_bytes(&vec![61, 50, 115, 32, 102], 8) == 6
        && struct_calcsize_bytes(&vec![60, 63, 99, 120, 66], 8) == 4;
}

pub fn lemma_calcsize_invalid_formats() -> bool {
    return struct_calcsize_bytes(&vec![122], 8) == (0 - 1)
        && struct_calcsize_bytes(&vec![51], 8) == (0 - 1)
        && struct_calcsize_bytes(&vec![51, 60, 105], 8) == (0 - 1)
        && struct_calcsize_bytes(&vec![32, 60, 105], 8) == (0 - 1)
        && struct_calcsize_bytes(&vec![105], 5) == (0 - 1);
}

pub fn lemma_align_offset_rules() -> bool {
    return align_offset(0, 8) == 0
        && align_offset(1, 4) == 4
        && align_offset(4, 4) == 4
        && align_offset(5, 4) == 8
        && align_offset(5, 1) == 5
        && align_offset(align_offset(3, 8), 8) == 8;
}

pub fn _check_u16_roundtrip() -> bool {
    let v: u64 = 4660;
    let le: Vec<u64> = pack_u16_le(v);
    let be: Vec<u64> = pack_u16_be(v);
    return unpack_u16_le(&le, 0) == v
        && unpack_u16_be(&be, 0) == v
        && le[0 as usize] == 52
        && le[1 as usize] == 18
        && be[0 as usize] == 18
        && be[1 as usize] == 52;
}

pub fn _check_u32_roundtrip() -> bool {
    let a: u64 = 305419;
    let b: u64 = 123;
    let v: u64 = ((a << (10 as u64)) | b);
    let le: Vec<u64> = pack_u32_le(v);
    let be: Vec<u64> = pack_u32_be(v);
    return unpack_u32_le(&le, 0) == v
        && unpack_u32_be(&be, 0) == v
        && le.len() as i32 == 4
        && be.len() as i32 == 4;
}

pub fn _check_u64_roundtrip() -> bool {
    let h1: u64 = 1000;
    let h2: u64 = 2000;
    let l1: u64 = 3000;
    let l2: u64 = 4000;
    let hi: u64 = ((h1 << (16 as u64)) | h2);
    let lo: u64 = ((l1 << (16 as u64)) | l2);
    let v: u64 = ((hi << (32 as u64)) | lo);
    let le: Vec<u64> = pack_u64_le(v);
    let be: Vec<u64> = pack_u64_be(v);
    return unpack_u64_le(&le, 0) == v
        && unpack_u64_be(&be, 0) == v
        && le.len() as i32 == 8
        && be.len() as i32 == 8;
}

pub fn _check_signed_conversions() -> bool {
    let one: i64 = 1;
    let max_i32: i64 = ((one << (31 as i64)) - one);
    let min_i32_u: i64 = (one << (31 as i64));
    return u8_to_i8(0) == 0
        && u8_to_i8(127) == 127
        && u8_to_i8(128) == (0 - 128)
        && u8_to_i8(255) == (0 - 1)
        && u16_to_i16(32767) == 32767
        && u16_to_i16(32768) == (0 - 32768)
        && u16_to_i16(65535) == (0 - 1)
        && u32_to_i32(max_i32) == max_i32
        && u32_to_i32(min_i32_u) == (0 - min_i32_u);
}

pub fn lemma_u16_roundtrip() -> bool {
    return _check_u16_roundtrip();
}

pub fn lemma_u32_roundtrip() -> bool {
    return _check_u32_roundtrip();
}

pub fn lemma_u64_roundtrip() -> bool {
    return _check_u64_roundtrip();
}

pub fn lemma_signed_conversions() -> bool {
    return _check_signed_conversions();
}
