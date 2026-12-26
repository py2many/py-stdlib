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

pub type Radix = i32;
pub type ByteVal = i32;
pub fn is_ascii_ws(code: i64) -> bool {
    return match code {
        32 => true,
        9 => true,
        10 => true,
        11 => true,
        12 => true,
        13 => true,
        _ => false,
    };
}

pub fn char_to_digit(code: i64, radix: i64) -> i64 {
    let err: i64 = (0 - 1);
    let mut d: i64 = err;
    if code >= 48 && code <= 57 {
        d = (code - (48 as i64));
    } else {
        if code >= 65 && code <= 90 {
            d = (code - (55 as i64));
        } else {
            if code >= 97 && code <= 122 {
                d = (code - (87 as i64));
            } else {
                return err;
            }
        }
    }
    if d < radix {
        return d;
    } else {
        return err;
    }
}

pub fn _is_prefix_pair(b0: i64, b1: i64, radix: i64) -> bool {
    return match b0 {
        48 => match radix {
            16 => match b1 {
                120 => true,
                88 => true,
                _ => false,
            },
            2 => match b1 {
                98 => true,
                66 => true,
                _ => false,
            },
            8 => match b1 {
                111 => true,
                79 => true,
                _ => false,
            },
            _ => false,
        },
        _ => false,
    };
}

pub fn _is_prefix_char(ch: i64) -> bool {
    return match ch {
        120 => true,
        88 => true,
        98 => true,
        66 => true,
        111 => true,
        79 => true,
        _ => false,
    };
}

pub fn parse_int_valid(codes: &Vec<i64>, radix: i64) -> bool {
    let n: i32 = codes.len() as i32;
    let mut i: i32 = 0;
    while i < n && is_ascii_ws(codes[i as usize]) {
        i += 1;
    }
    let mut end: i32 = n;
    while end > i && is_ascii_ws(codes[(end - 1) as usize]) {
        end -= 1;
    }
    if i >= end {
        return false;
    }
    let ch_s: i64 = codes[i as usize];
    let is_sign: i32 = match ch_s {
        43 => 1,
        45 => 1,
        _ => 0,
    };
    if is_sign == 1 {
        i += 1;
        if i >= end {
            return false;
        }
    }
    if (i + 1) < end {
        if _is_prefix_pair(codes[i as usize], codes[(i + 1) as usize], radix) {
            i += 2;
            if i >= end {
                return false;
            }
        }
    }
    if codes[i as usize] == (95 as i64) {
        if i >= 2 {
            if codes[(i - 2) as usize] == 48 && _is_prefix_char(codes[(i - 1) as usize]) {
                i += 1;
                if i >= end {
                    return false;
                }
            } else {
                return false;
            }
        } else {
            return false;
        }
    }
    let mut saw_digit: bool = false;
    let mut prev_us: bool = false;
    while i < end {
        let c: i64 = codes[i as usize];
        if c == (95 as i64) {
            if prev_us {
                return false;
            }
            prev_us = true;
        } else {
            let d: i64 = char_to_digit(c, radix);
            if d < (0 as i64) {
                return false;
            }
            saw_digit = true;
            prev_us = false;
        }
        i += 1;
    }
    return saw_digit && !(prev_us);
}

pub fn parse_int_radix(codes: &Vec<i64>, radix: i64) -> i64 {
    let n: i32 = codes.len() as i32;
    let mut i: i32 = 0;
    while i < n && is_ascii_ws(codes[i as usize]) {
        i += 1;
    }
    let mut end: i32 = n;
    while end > i && is_ascii_ws(codes[(end - 1) as usize]) {
        end -= 1;
    }
    let mut neg: bool = false;
    if i < end {
        let ch0: i64 = codes[i as usize];
        let sign_step: i32 = match ch0 {
            45 => 1,
            43 => 1,
            _ => 0,
        };
        neg = match ch0 {
            45 => true,
            _ => false,
        };
        i += sign_step;
    }
    if (i + 1) < end {
        if _is_prefix_pair(codes[i as usize], codes[(i + 1) as usize], radix) {
            i += 2;
        }
    }
    let mut acc: i64 = 0;
    while i < end {
        let c: i64 = codes[i as usize];
        if c != (95 as i64) {
            let d: i64 = char_to_digit(c, radix);
            if d >= (0 as i64) {
                acc = ((acc * radix) + d);
            }
        }
        i += 1;
    }
    if neg {
        return -(acc);
    } else {
        return acc;
    }
}

pub fn _is_cont(b: i64) -> bool {
    return b >= 128 && b <= 191;
}

pub fn _utf8_seq_len(b0: i64) -> i32 {
    if b0 >= 0 && b0 <= 127 {
        return 1;
    }
    if b0 >= 194 && b0 <= 223 {
        return 2;
    }
    if b0 >= 224 && b0 <= 239 {
        return 3;
    }
    if b0 >= 240 && b0 <= 244 {
        return 4;
    }
    return 0;
}

pub fn _utf8_c1_ok(b0: i64, c1: i64) -> bool {
    if !(_is_cont(c1)) {
        return false;
    }
    return match b0 {
        224 => c1 >= (160 as i64),
        237 => c1 < (160 as i64),
        _ => true,
    };
}

pub fn _utf8_d1_ok(b0: i64, d1: i64) -> bool {
    if !(_is_cont(d1)) {
        return false;
    }
    return match b0 {
        240 => d1 >= (144 as i64),
        244 => d1 < (144 as i64),
        _ => true,
    };
}

pub fn validate_utf8(bs: &Vec<i64>) -> bool {
    let n: i32 = bs.len() as i32;
    let mut i: i32 = 0;
    while i < n {
        let b0: i64 = bs[i as usize];
        let seq_len: i32 = _utf8_seq_len(b0);
        if seq_len == 1 {
            i += 1;
        } else {
            if seq_len == 2 {
                if (i + 1) >= n || !(_is_cont(bs[(i + 1) as usize])) {
                    return false;
                }
                i += 2;
            } else {
                if seq_len == 3 {
                    if (i + 2) >= n {
                        return false;
                    }
                    if !(_utf8_c1_ok(b0, bs[(i + 1) as usize])) || !(_is_cont(bs[(i + 2) as usize]))
                    {
                        return false;
                    }
                    i += 3;
                } else {
                    if seq_len == 4 {
                        if (i + 3) >= n {
                            return false;
                        }
                        if !(_utf8_d1_ok(b0, bs[(i + 1) as usize]))
                            || !(_is_cont(bs[(i + 2) as usize]))
                            || !(_is_cont(bs[(i + 3) as usize]))
                        {
                            return false;
                        }
                        i += 4;
                    } else {
                        return false;
                    }
                }
            }
        }
    }
    return true;
}

pub fn complex_add_re(ar: i64, ai: i64, br: i64, bi: i64) -> i64 {
    return (ar + br);
}

pub fn complex_add_im(ar: i64, ai: i64, br: i64, bi: i64) -> i64 {
    return (ai + bi);
}

pub fn complex_mul_re(ar: i64, ai: i64, br: i64, bi: i64) -> i64 {
    return ((ar * br) - (ai * bi));
}

pub fn complex_mul_im(ar: i64, ai: i64, br: i64, bi: i64) -> i64 {
    return ((ar * bi) + (ai * br));
}

pub fn digit_parsing_cases() -> bool {
    return char_to_digit(48, 10) == 0
        && char_to_digit(57, 10) == 9
        && char_to_digit(65, 16) == 10
        && char_to_digit(102, 16) == 15
        && char_to_digit(103, 16) == (0 - 1)
        && char_to_digit(50, 2) == (0 - 1);
}

pub fn parse_int_examples() -> bool {
    return parse_int_valid(&vec![32, 45, 52, 50, 32], 10)
        && parse_int_radix(&vec![32, 45, 52, 50, 32], 10) == (0 - 42)
        && parse_int_radix(&vec![48, 120, 102, 102], 16) == 255
        && parse_int_radix(&vec![49, 95, 48, 48, 48], 10) == 1000
        && parse_int_radix(&vec![48, 98, 49, 48, 49, 48], 2) == 10
        && !(parse_int_valid(&vec![49, 95], 10))
        && !(parse_int_valid(&vec![95, 49], 10))
        && !(parse_int_valid(&vec![49, 95, 95, 48], 10));
}

pub fn validate_utf8_cases() -> bool {
    return validate_utf8(&vec![65, 66, 67])
        && validate_utf8(&vec![195, 169])
        && validate_utf8(&vec![226, 130, 172])
        && validate_utf8(&vec![240, 159, 152, 128])
        && !(validate_utf8(&vec![192, 175]))
        && !(validate_utf8(&vec![237, 160, 128]))
        && !(validate_utf8(&vec![244, 144, 128, 128]))
        && !(validate_utf8(&vec![195]));
}

pub fn complex_mul_i_squared() -> bool {
    return complex_mul_re(0, 1, 0, 1) == (0 - 1)
        && complex_mul_im(0, 1, 0, 1) == 0
        && complex_add_re(2, 3, 4, (0 - 1)) == 6
        && complex_add_im(2, 3, 4, (0 - 1)) == 2;
}
