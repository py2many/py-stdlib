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

pub type UnicodeScalar = i32;
pub type ByteVal = i32;
pub type BaseRadix = i32;
pub fn is_valid_unicode(c: i64) -> bool {
    return c >= 0 && c <= 1114111;
}

pub fn is_surrogate(c: i64) -> bool {
    return c >= 55296 && c <= 57343;
}

pub fn chr_utf8_len(c: UnicodeScalar) -> i32 {
    if (c as i32) <= 127 {
        return 1;
    }
    if (c as i32) <= 2047 {
        return 2;
    }
    if (c as i32) <= 65535 {
        return 3;
    }
    return 4;
}

pub fn _utf8_tier(c: i64) -> i32 {
    if c <= (127 as i64) {
        return 1;
    }
    if c <= (2047 as i64) {
        return 2;
    }
    if c <= (65535 as i64) {
        return 3;
    }
    return 4;
}

pub fn utf8_encode_scalar(c: i64) -> Vec<i64> {
    return match _utf8_tier(c) {
        1 => vec![c],
        2 => vec![
            ((192 as i64) + (c / (64 as i64))),
            ((128 as i64) + (c % (64 as i64))),
        ],
        3 => vec![
            ((224 as i64) + (c / (4096 as i64))),
            ((128 as i64) + ((c / (64 as i64)) % (64 as i64))),
            ((128 as i64) + (c % (64 as i64))),
        ],
        _ => vec![
            ((240 as i64) + (c / (262144 as i64))),
            ((128 as i64) + ((c / (4096 as i64)) % (64 as i64))),
            ((128 as i64) + ((c / (64 as i64)) % (64 as i64))),
            ((128 as i64) + (c % (64 as i64))),
        ],
    };
}

pub fn _is_cont(b: i64) -> bool {
    return b >= 128 && b <= 191;
}

pub fn _utf8_dec1(a0: i64) -> i64 {
    return if a0 >= 0 && a0 <= 127 { a0 } else { (0 - 1) };
}

pub fn _utf8_dec2(b0: i64, b1: i64) -> i64 {
    let err: i64 = (0 - 1);
    if b0 >= 194 && b0 <= 223 && _is_cont(b1) {
        let cp: i64 = (((b0 - (192 as i64)) * (64 as i64)) + (b1 - (128 as i64)));
        return cp;
    }
    return err;
}

pub fn _utf8_dec3(c0: i64, c1: i64, c2: i64) -> i64 {
    let err: i64 = (0 - 1);
    if !(c0 >= 224 && c0 <= 239 && _is_cont(c1) && _is_cont(c2)) {
        return err;
    }
    let cp: i64 = ((((c0 - (224 as i64)) * (4096 as i64)) + ((c1 - (128 as i64)) * (64 as i64)))
        + (c2 - (128 as i64)));
    if cp < (2048 as i64) {
        return err;
    }
    if cp >= 55296 && cp <= 57343 {
        return err;
    }
    return cp;
}

pub fn _utf8_dec4(d0: i64, d1: i64, d2: i64, d3: i64) -> i64 {
    let err: i64 = (0 - 1);
    if !(d0 >= 240 && d0 <= 244 && _is_cont(d1) && _is_cont(d2) && _is_cont(d3)) {
        return err;
    }
    let cp: i64 = (((((d0 - (240 as i64)) * (262144 as i64))
        + ((d1 - (128 as i64)) * (4096 as i64)))
        + ((d2 - (128 as i64)) * (64 as i64)))
        + (d3 - (128 as i64)));
    if cp >= 65536 && cp <= 1114111 {
        return cp;
    }
    return err;
}

pub fn utf8_to_ord(bs: &Vec<i64>) -> i64 {
    return match bs.len() as i32 {
        1 => _utf8_dec1(bs[0 as usize]),
        2 => _utf8_dec2(bs[0 as usize], bs[1 as usize]),
        3 => _utf8_dec3(bs[0 as usize], bs[1 as usize], bs[2 as usize]),
        4 => _utf8_dec4(
            bs[0 as usize],
            bs[1 as usize],
            bs[2 as usize],
            bs[3 as usize],
        ),
        _ => (0 - 1),
    };
}

pub fn hex_digit_lower(d: i64) -> i64 {
    return if d < (10 as i64) {
        ((48 as i64) + d)
    } else {
        ((87 as i64) + d)
    };
}

pub fn int_to_base_bytes(n: i64, radix: i64) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    let mut mag: i64 = n;
    if n < (0 as i64) {
        out.push(45);
        mag = -(n);
    }
    out.push(48);
    let base_ch: i64 = match radix {
        2 => 98,
        8 => 111,
        _ => 120,
    };
    out.push(base_ch);
    if mag == (0 as i64) {
        out.push(48);
        return out;
    }
    let mut digits: Vec<i64> = vec![];
    while mag > (0 as i64) {
        let d: i64 = (mag % radix);
        digits.push(hex_digit_lower(d));
        mag /= radix;
    }
    let mut i: i32 = digits.len() as i32;
    while i > 0 {
        i -= 1;
        out.push(digits[i as usize]);
    }
    return out;
}

pub fn hex_padded_digits(val: i64, width: i32) -> Vec<i64> {
    let mut res: Vec<i64> = vec![];
    let mut shift: i32 = width;
    while shift > 0 {
        shift -= 1;
        let mut div: i64 = 1;
        let mut k: i32 = 0;
        while k < shift {
            div *= 16 as i64;
            k += 1;
        }
        let d: i64 = ((val / div) % (16 as i64));
        res.push(hex_digit_lower(d));
    }
    return res;
}

pub fn _hex_tier(c: i64) -> i32 {
    if c >= 0 && c <= 255 {
        return 1;
    }
    if c >= 256 && c <= 65535 {
        return 2;
    }
    return 3;
}

pub fn _hex_escape(c: i64) -> Vec<i64> {
    let tier: i32 = _hex_tier(c);
    let esc_ch: i64 = match tier {
        1 => 120,
        2 => 117,
        _ => 85,
    };
    let width: i32 = match tier {
        1 => 2,
        2 => 4,
        _ => 8,
    };
    let mut out: Vec<i64> = vec![92, esc_ch];
    for d in hex_padded_digits(c, width) {
        out.push(d);
    }
    return out;
}

pub fn ascii_escape_codepoint(c: i64) -> Vec<i64> {
    return match c {
        92 => vec![92, 92],
        9 => vec![92, 116],
        10 => vec![92, 110],
        13 => vec![92, 114],
        _ => {
            if c >= 32 && c <= 126 {
                vec![c]
            } else {
                _hex_escape(c)
            }
        }
    };
}

pub fn ascii_escape_codepoints(cps: &Vec<i64>) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    for c in cps {
        for b in ascii_escape_codepoint(*c) {
            out.push(b);
        }
    }
    return out;
}

pub fn unicode_bounds_check() -> bool {
    return is_valid_unicode(0)
        && is_valid_unicode(65)
        && is_valid_unicode(1114111)
        && !(is_valid_unicode((0 - 1)))
        && !(is_valid_unicode(1114112))
        && is_surrogate(55296)
        && is_surrogate(57343)
        && !(is_surrogate(65));
}

pub fn utf8_len_tiers() -> bool {
    return chr_utf8_len(65) == 1
        && chr_utf8_len(233) == 2
        && chr_utf8_len(8364) == 3
        && chr_utf8_len(128512) == 4;
}

pub fn utf8_roundtrip_all_tiers() -> bool {
    return utf8_to_ord(&utf8_encode_scalar(65)) == 65
        && utf8_to_ord(&utf8_encode_scalar(233)) == 233
        && utf8_to_ord(&utf8_encode_scalar(8364)) == 8364
        && utf8_to_ord(&utf8_encode_scalar(128512)) == 128512
        && utf8_to_ord(&vec![237, 160, 128]) == (0 - 1);
}

pub fn int_to_base_examples() -> bool {
    return int_to_base_bytes(0, 2) == vec![48, 98, 48]
        && int_to_base_bytes(42, 8) == vec![48, 111, 53, 50]
        && int_to_base_bytes((0 - 255), 16) == vec![45, 48, 120, 102, 102];
}

pub fn ascii_escape_examples() -> bool {
    return ascii_escape_codepoints(&vec![10]) == vec![92, 110]
        && ascii_escape_codepoints(&vec![233]) == vec![92, 120, 101, 57]
        && ascii_escape_codepoints(&vec![65, 66]) == vec![65, 66];
}
