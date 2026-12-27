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
pub type QuoteStyle = i32;
pub fn mask_byte(x: u64) -> u64 {
    return (x & (255 as u64));
}

pub fn _bytes_eq(a: &Vec<u64>, b: &Vec<u64>) -> bool {
    if a.len() as i32 != b.len() as i32 {
        return false;
    }
    for i in (0..a.len() as i32) {
        if a[i as usize] != b[i as usize] {
            return false;
        }
    }
    return true;
}

pub fn _contains_u64(xs: &Vec<u64>, target: u64) -> bool {
    for i in (0..xs.len() as i32) {
        if xs[i as usize] == target {
            return true;
        }
    }
    return false;
}

pub fn csv_needs_quoting(
    field_bytes: &Vec<u64>,
    delim: u64,
    quote: u64,
    term_bytes: &Vec<u64>,
) -> bool {
    let has_quote: bool = quote < (256 as u64);
    for i in (0..field_bytes.len() as i32) {
        let c: u64 = mask_byte(field_bytes[i as usize]);
        if c == delim {
            return true;
        }
        if has_quote && c == quote {
            return true;
        }
        if _contains_u64(term_bytes, c) {
            return true;
        }
    }
    return false;
}

pub fn _csv_escape_none(
    field_bytes: &Vec<u64>,
    delim: u64,
    quote: u64,
    escape: u64,
    term_bytes: &Vec<u64>,
) -> Vec<u64> {
    let has_quote: bool = quote < (256 as u64);
    let has_escape: bool = escape < (256 as u64);
    if !(has_escape) {
        if csv_needs_quoting(field_bytes, delim, quote, term_bytes) {
            return vec![2];
        }
        let mut out_plain: Vec<u64> = vec![0];
        for i in (0..field_bytes.len() as i32) {
            out_plain.push(mask_byte(field_bytes[i as usize]));
        }
        return out_plain;
    }
    let mut out: Vec<u64> = vec![0];
    for i in (0..field_bytes.len() as i32) {
        let c: u64 = mask_byte(field_bytes[i as usize]);
        let mut is_special: bool = c == escape || c == delim;
        if !(is_special) && has_quote && c == quote {
            is_special = true;
        }
        if !(is_special) && _contains_u64(&term_bytes, c) {
            is_special = true;
        }
        if is_special {
            out.push(mask_byte(escape));
        }
        out.push(c);
    }
    return out;
}

pub fn csv_escape_field_bytes(
    field_bytes: &Vec<u64>,
    delim: u64,
    quote: u64,
    escape: u64,
    doublequote: bool,
    quoting: u64,
    is_numeric: bool,
    term_bytes: &Vec<u64>,
) -> Vec<u64> {
    let has_quote: bool = quote < (256 as u64);
    let has_escape: bool = escape < (256 as u64);
    if quoting == (3 as u64) {
        return _csv_escape_none(field_bytes, delim, quote, escape, term_bytes);
    }
    let mut needs_q: bool = false;
    if quoting == (1 as u64) {
        if !(has_quote) {
            return vec![3];
        }
        needs_q = true;
    } else {
        if quoting == (0 as u64) {
            if has_quote && csv_needs_quoting(&field_bytes, delim, quote, &term_bytes) {
                needs_q = true;
            }
        } else {
            if quoting == (2 as u64) {
                if !(has_quote) {
                    return vec![3];
                }
                if !(is_numeric) {
                    needs_q = true;
                } else {
                    if csv_needs_quoting(field_bytes, delim, quote, term_bytes) {
                        needs_q = true;
                    }
                }
            }
        }
    }
    if !(needs_q) {
        let mut out_plain: Vec<u64> = vec![0];
        for i in (0..field_bytes.len() as i32) {
            out_plain.push(mask_byte(field_bytes[i as usize]));
        }
        return out_plain;
    }
    let qc: u64 = mask_byte(quote);
    let ec: u64 = mask_byte(escape);
    let mut out: Vec<u64> = vec![0, qc];
    if doublequote {
        for i in (0..field_bytes.len() as i32) {
            let c: u64 = mask_byte(field_bytes[i as usize]);
            if c == qc {
                out.push(qc);
            }
            out.push(c);
        }
    } else {
        if has_escape {
            for i in (0..field_bytes.len() as i32) {
                let c2: u64 = mask_byte(field_bytes[i as usize]);
                if c2 == ec || c2 == qc {
                    out.push(ec);
                }
                out.push(c2);
            }
        } else {
            for i in (0..field_bytes.len() as i32) {
                let c3: u64 = mask_byte(field_bytes[i as usize]);
                if c3 == qc {
                    return vec![4];
                }
                out.push(c3);
            }
        }
    }
    out.push(qc);
    return out;
}

pub fn ini_is_ws(b: u64) -> bool {
    let c: u64 = mask_byte(b);
    return match c {
        32 => true,
        9 => true,
        13 => true,
        10 => true,
        11 => true,
        12 => true,
        _ => false,
    };
}

pub fn ini_classify_line(line_bytes: &Vec<u64>) -> u64 {
    let n: i32 = line_bytes.len() as i32;
    let mut first_non_ws: i32 = n;
    for i in (0..n) {
        if !(ini_is_ws(line_bytes[i as usize])) {
            first_non_ws = i;
            break;
        }
    }
    let mut res: u64 = 4;
    if first_non_ws >= n {
        res = 0;
    } else {
        let ch: u64 = mask_byte(line_bytes[first_non_ws as usize]);
        if ch == 35 || ch == 59 {
            res = 1;
        } else {
            if first_non_ws > 0 {
                res = 2;
            } else {
                if ch == (91 as u64) {
                    res = 3;
                }
            }
        }
    }
    return res;
}

pub fn _u32_max() -> u64 {
    let hi: u64 = 65535;
    let lo: u64 = 65535;
    return ((hi << (16 as u64)) | lo);
}

pub fn ini_split_kv_pos(line_bytes: &Vec<u64>) -> u64 {
    let n: i32 = line_bytes.len() as i32;
    let mut i: i32 = 0;
    let mut pos: u64 = 0;
    let mut res: u64 = _u32_max();
    let mut found: bool = false;
    while i < n && !(found) {
        let ch: u64 = mask_byte(line_bytes[i as usize]);
        if ch == 61 || ch == 58 {
            res = pos;
            found = true;
        }
        i += 1;
        pos += 1 as u64;
    }
    return res;
}

pub fn toml_is_bare_key_byte(b: u64) -> bool {
    let c: u64 = mask_byte(b);
    if c >= 65 && c <= 90 {
        return true;
    }
    if c >= 97 && c <= 122 {
        return true;
    }
    if c >= 48 && c <= 57 {
        return true;
    }
    if c == 45 || c == 95 {
        return true;
    }
    return false;
}

pub fn toml_is_bare_key(data: &Vec<u64>) -> bool {
    if (data.len() as i32 as i32) == 0 {
        return false;
    }
    for i in (0..data.len() as i32) {
        if !(toml_is_bare_key_byte(data[i as usize])) {
            return false;
        }
    }
    return true;
}

pub fn toml_unescape_basic_char(b: u64) -> u64 {
    let c: u64 = mask_byte(b);
    let res: u64 = match c {
        98 => 8,
        116 => 9,
        110 => 10,
        102 => 12,
        114 => 13,
        34 => 34,
        92 => 92,
        _ => 256,
    };
    return res;
}

pub fn lemma_csv_needs_quoting() -> bool {
    return csv_needs_quoting(&vec![97, 44, 98], 44, 34, &vec![13, 10])
        && csv_needs_quoting(&vec![97, 34, 98], 44, 34, &vec![13, 10])
        && csv_needs_quoting(&vec![97, 10, 98], 44, 34, &vec![13, 10])
        && !(csv_needs_quoting(&vec![97, 98, 99], 44, 34, &vec![13, 10]));
}

pub fn _check_csv_escape_minimal_and_all() -> bool {
    let r_plain: Vec<u64> = csv_escape_field_bytes(
        &vec![97, 98, 99],
        44,
        34,
        256,
        true,
        0,
        false,
        &vec![13, 10],
    );
    let r_comma: Vec<u64> = csv_escape_field_bytes(
        &vec![97, 44, 98],
        44,
        34,
        256,
        true,
        0,
        false,
        &vec![13, 10],
    );
    let r_dq: Vec<u64> = csv_escape_field_bytes(
        &vec![97, 34, 98],
        44,
        34,
        256,
        true,
        0,
        false,
        &vec![13, 10],
    );
    let r_num: Vec<u64> =
        csv_escape_field_bytes(&vec![52, 50], 44, 34, 256, true, 2, true, &vec![13, 10]);
    let r_all: Vec<u64> =
        csv_escape_field_bytes(&vec![104, 105], 44, 34, 256, true, 1, true, &vec![13, 10]);
    return _bytes_eq(&r_plain, &vec![0, 97, 98, 99])
        && _bytes_eq(&r_comma, &vec![0, 34, 97, 44, 98, 34])
        && _bytes_eq(&r_dq, &vec![0, 34, 97, 34, 34, 98, 34])
        && _bytes_eq(&r_num, &vec![0, 52, 50])
        && _bytes_eq(&r_all, &vec![0, 34, 104, 105, 34]);
}

pub fn _check_csv_escape_none_and_errors() -> bool {
    let r_esc: Vec<u64> =
        csv_escape_field_bytes(&vec![97, 44, 98], 44, 34, 92, true, 3, false, &vec![13, 10]);
    let r_err2: Vec<u64> = csv_escape_field_bytes(
        &vec![97, 44, 98],
        44,
        34,
        256,
        true,
        3,
        false,
        &vec![13, 10],
    );
    let r_err3: Vec<u64> =
        csv_escape_field_bytes(&vec![97], 44, 256, 256, true, 1, false, &vec![13, 10]);
    let r_err4: Vec<u64> = csv_escape_field_bytes(
        &vec![97, 34, 98],
        44,
        34,
        256,
        false,
        1,
        false,
        &vec![13, 10],
    );
    return _bytes_eq(&r_esc, &vec![0, 97, 92, 44, 98])
        && _bytes_eq(&r_err2, &vec![2])
        && _bytes_eq(&r_err3, &vec![3])
        && _bytes_eq(&r_err4, &vec![4]);
}

pub fn lemma_csv_escape_minimal_and_all() -> bool {
    return _check_csv_escape_minimal_and_all();
}

pub fn lemma_csv_escape_none_and_errors() -> bool {
    return _check_csv_escape_none_and_errors();
}

pub fn lemma_ini_classify_lines() -> bool {
    return ini_classify_line(&vec![32, 9]) == 0
        && ini_classify_line(&vec![32, 35, 97]) == 1
        && ini_classify_line(&vec![59, 98]) == 1
        && ini_classify_line(&vec![32, 97, 98]) == 2
        && ini_classify_line(&vec![91, 97, 93]) == 3
        && ini_classify_line(&vec![107, 61, 118]) == 4;
}

pub fn lemma_ini_split_kv_pos() -> bool {
    return ini_split_kv_pos(&vec![107, 61, 118]) == 1
        && ini_split_kv_pos(&vec![107, 58, 118]) == 1
        && ini_split_kv_pos(&vec![97, 98, 99]) == _u32_max();
}

pub fn lemma_toml_bare_key_and_escape() -> bool {
    return toml_is_bare_key(&vec![97, 95, 48, 45, 90])
        && !(toml_is_bare_key(&vec![]))
        && !(toml_is_bare_key(&vec![97, 46, 98]))
        && !(toml_is_bare_key(&vec![97, 32, 98]))
        && toml_unescape_basic_char(110) == 10
        && toml_unescape_basic_char(116) == 9
        && toml_unescape_basic_char(114) == 13
        && toml_unescape_basic_char(98) == 8
        && toml_unescape_basic_char(102) == 12
        && toml_unescape_basic_char(34) == 34
        && toml_unescape_basic_char(92) == 92
        && toml_unescape_basic_char(120) == 256;
}
