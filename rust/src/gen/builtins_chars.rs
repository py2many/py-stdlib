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
    } else {
        if (c as i32) <= 2047 {
            return 2;
        } else {
            if (c as i32) <= 65535 {
                return 3;
            } else {
                return 4;
            }
        }
    }
}

pub fn utf8_encode_scalar(c: i64) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    let mut tier: i32 = 4;
    if c <= (127 as i64) {
        tier = 1;
    } else {
        if c <= (2047 as i64) {
            tier = 2;
        } else {
            if c <= (65535 as i64) {
                tier = 3;
            }
        }
    }
    if tier == 1 {
        out.push(c);
    } else {
        if tier == 2 {
            out.push(((192 as i64) + (c / (64 as i64))));
            out.push(((128 as i64) + (c % (64 as i64))));
        } else {
            if tier == 3 {
                out.push(((224 as i64) + (c / (4096 as i64))));
                out.push(((128 as i64) + ((c / (64 as i64)) % (64 as i64))));
                out.push(((128 as i64) + (c % (64 as i64))));
            } else {
                out.push(((240 as i64) + (c / (262144 as i64))));
                out.push(((128 as i64) + ((c / (4096 as i64)) % (64 as i64))));
                out.push(((128 as i64) + ((c / (64 as i64)) % (64 as i64))));
                out.push(((128 as i64) + (c % (64 as i64))));
            }
        }
    }
    return out;
}

pub fn utf8_to_ord(bs: &Vec<i64>) -> i64 {
    let err: i64 = (0 - 1);
    let n: i32 = bs.len() as i32;
    if n == 1 {
        let a0: i64 = bs[0 as usize];
        if a0 >= 0 && a0 <= 127 {
            return a0;
        }
        return err;
    } else {
        if n == 2 {
            let b0: i64 = bs[0 as usize];
            let b1: i64 = bs[1 as usize];
            if b0 >= 194 && b0 <= 223 && b1 >= 128 && b1 <= 191 {
                let cp2: i64 = (((b0 - (192 as i64)) * (64 as i64)) + (b1 - (128 as i64)));
                return cp2;
            }
            return err;
        } else {
            if n == 3 {
                let c0: i64 = bs[0 as usize];
                let c1: i64 = bs[1 as usize];
                let c2: i64 = bs[2 as usize];
                if c0 >= 224 && c0 <= 239 && c1 >= 128 && c1 <= 191 && c2 >= 128 && c2 <= 191 {
                    let cp3: i64 = ((((c0 - (224 as i64)) * (4096 as i64))
                        + ((c1 - (128 as i64)) * (64 as i64)))
                        + (c2 - (128 as i64)));
                    if cp3 >= 2048 && cp3 < 55296 || cp3 > 57343 {
                        return cp3;
                    }
                }
                return err;
            } else {
                if n == 4 {
                    let d0: i64 = bs[0 as usize];
                    let d1: i64 = bs[1 as usize];
                    let d2: i64 = bs[2 as usize];
                    let d3: i64 = bs[3 as usize];
                    if d0 >= 240
                        && d0 <= 244
                        && d1 >= 128
                        && d1 <= 191
                        && d2 >= 128
                        && d2 <= 191
                        && d3 >= 128
                        && d3 <= 191
                    {
                        let cp4: i64 = (((((d0 - (240 as i64)) * (262144 as i64))
                            + ((d1 - (128 as i64)) * (4096 as i64)))
                            + ((d2 - (128 as i64)) * (64 as i64)))
                            + (d3 - (128 as i64)));
                        if cp4 >= 65536 && cp4 <= 1114111 {
                            return cp4;
                        }
                    }
                    return err;
                } else {
                    return err;
                }
            }
        }
    }
}

pub fn hex_digit_lower(d: i64) -> i64 {
    let ten: i64 = 10;
    let forty8: i64 = 48;
    let eighty7: i64 = 87;
    if d < ten {
        let r1: i64 = (forty8 + d);
        return r1;
    } else {
        let r2: i64 = (eighty7 + d);
        return r2;
    }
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

pub fn ascii_escape_codepoints(cps: &Vec<i64>) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    let mut i: i32 = 0;
    while i < (cps.len() as i32 as i32) {
        let c: i64 = cps[i as usize];
        let esc: i64 = match c {
            92 => 92,
            9 => 116,
            10 => 110,
            13 => 114,
            _ => 0,
        };
        if esc != (0 as i64) {
            out.push(92);
            out.push(esc);
        } else {
            if c >= 32 && c <= 126 {
                out.push(c);
            } else {
                let mut hex_tier: i32 = 3;
                if c >= 0 && c <= 255 {
                    hex_tier = 1;
                } else {
                    if c >= 256 && c <= 65535 {
                        hex_tier = 2;
                    }
                }
                let esc_ch: i64 = match hex_tier {
                    1 => 120,
                    2 => 117,
                    _ => 85,
                };
                let width: i32 = match hex_tier {
                    1 => 2,
                    2 => 4,
                    _ => 8,
                };
                out.push(92);
                out.push(esc_ch);
                let hx: Vec<i64> = hex_padded_digits(c, width);
                let mut j: i32 = 0;
                while j < (hx.len() as i32 as i32) {
                    out.push(hx[j as usize]);
                    j += 1;
                }
            }
        }
        i += 1;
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
