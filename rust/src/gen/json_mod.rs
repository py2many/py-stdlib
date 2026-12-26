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
pub type Depth = i32;
pub fn is_json_ws(b: i64) -> bool {
    return match b {
        32 => true,
        9 => true,
        10 => true,
        13 => true,
        _ => false,
    };
}

pub fn is_ascii_digit(b: i64) -> bool {
    return b >= 48 && b <= 57;
}

pub fn is_hex_digit(b: i64) -> bool {
    if b >= 48 && b <= 57 {
        return true;
    }
    if b >= 65 && b <= 70 {
        return true;
    }
    if b >= 97 && b <= 102 {
        return true;
    }
    return false;
}

pub fn hex_digit_val(b: i64) -> i64 {
    let err: i64 = (0 - 1);
    if b >= 48 && b <= 57 {
        return (b - (48 as i64));
    }
    if b >= 65 && b <= 70 {
        return (b - (55 as i64));
    }
    if b >= 97 && b <= 102 {
        return (b - (87 as i64));
    }
    return err;
}

pub fn to_hex_byte(n: i64) -> i64 {
    let mut v: i64 = (n % (16 as i64));
    if v < 0 {
        v += 16;
    }
    if v < (10 as i64) {
        return ((48 as i64) + v);
    }
    return ((87 as i64) + v);
}

pub fn skip_ws(data: &Vec<i64>, pos: i32) -> i32 {
    let n: i32 = data.len() as i32;
    let mut i: i32 = pos;
    while i < n && is_json_ws(data[i as usize]) {
        i += 1;
    }
    return i;
}

pub fn _utf8_bytes(cp: i64) -> Vec<i64> {
    if cp < (128 as i64) {
        return vec![cp];
    }
    if cp < (2048 as i64) {
        return vec![
            ((192 as i64) + (cp / (64 as i64))),
            ((128 as i64) + (cp % (64 as i64))),
        ];
    }
    if cp < (65536 as i64) {
        return vec![
            ((224 as i64) + (cp / (4096 as i64))),
            ((128 as i64) + ((cp / (64 as i64)) % (64 as i64))),
            ((128 as i64) + (cp % (64 as i64))),
        ];
    }
    return vec![
        ((240 as i64) + (cp / (262144 as i64))),
        ((128 as i64) + ((cp / (4096 as i64)) % (64 as i64))),
        ((128 as i64) + ((cp / (64 as i64)) % (64 as i64))),
        ((128 as i64) + (cp % (64 as i64))),
    ];
}

pub fn _escape_control_byte(b: i64) -> Vec<i64> {
    if b >= 0 && b < 32 {
        return vec![
            92,
            117,
            48,
            48,
            to_hex_byte((b / (16 as i64))),
            to_hex_byte((b % (16 as i64))),
        ];
    }
    return vec![b];
}

pub fn escape_json_byte(b: i64) -> Vec<i64> {
    return match b {
        34 => vec![92, 34],
        92 => vec![92, 92],
        8 => vec![92, 98],
        12 => vec![92, 102],
        10 => vec![92, 110],
        13 => vec![92, 114],
        9 => vec![92, 116],
        _ => _escape_control_byte(b),
    };
}

pub fn escape_json_bytes(data: &Vec<i64>) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    for b in data {
        for e in escape_json_byte(*b) {
            out.push(e);
        }
    }
    return out;
}

pub fn _parse_hex4(data: &Vec<i64>, pos: i32) -> i64 {
    let err: i64 = (0 - 1);
    if (pos + 4) > (data.len() as i32 as i32) {
        return err;
    }
    let d0: i64 = hex_digit_val(data[pos as usize]);
    let d1: i64 = hex_digit_val(data[(pos + 1) as usize]);
    let d2: i64 = hex_digit_val(data[(pos + 2) as usize]);
    let d3: i64 = hex_digit_val(data[(pos + 3) as usize]);
    if d0 < 0 || d1 < 0 || d2 < 0 || d3 < 0 {
        return err;
    }
    return ((((d0 * (4096 as i64)) + (d1 * (256 as i64))) + (d2 * (16 as i64))) + d3);
}

pub fn _simple_escape_byte(nxt: i64) -> i64 {
    let err: i64 = (0 - 1);
    return match nxt {
        34 => 34,
        92 => 92,
        47 => 47,
        98 => 8,
        102 => 12,
        110 => 10,
        114 => 13,
        116 => 9,
        _ => err,
    };
}

pub fn _is_u_byte(b: i64) -> bool {
    return match b {
        117 => true,
        _ => false,
    };
}

pub fn _surrogate_codepoint(data: &Vec<i64>, pos: i32, high: i64) -> i64 {
    let err: i64 = (0 - 1);
    if high < 55296 || high > 56319 {
        return err;
    }
    if (pos + 12) > (data.len() as i32 as i32) {
        return err;
    }
    if data[(pos + 6) as usize] != 92 || data[(pos + 7) as usize] != 117 {
        return err;
    }
    let low: i64 = _parse_hex4(data, (pos + 8));
    if low < 56320 || low > 57343 {
        return err;
    }
    return (((65536 as i64) + ((high - (55296 as i64)) * (1024 as i64))) + (low - (56320 as i64)));
}

pub fn unescape_json_bytes(data: &Vec<i64>) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    let n: i32 = data.len() as i32;
    let mut i: i32 = 0;
    while i < n {
        let b: i64 = data[i as usize];
        if b != 92 || (i + 1) >= n {
            out.push(b);
            i += 1;
            continue;
        }
        let nxt: i64 = data[(i + 1) as usize];
        let simple: i64 = _simple_escape_byte(nxt);
        if simple >= (0 as i64) {
            out.push(simple);
            i += 2;
            continue;
        }
        if !(_is_u_byte(nxt)) {
            out.push(b);
            i += 1;
            continue;
        }
        let cp: i64 = _parse_hex4(data, (i + 2));
        if cp < (0 as i64) {
            out.push(b);
            i += 1;
            continue;
        }
        let pair_cp: i64 = _surrogate_codepoint(data, i, cp);
        let mut step: i32 = 6;
        let mut full_cp: i64 = cp;
        if pair_cp >= (0 as i64) {
            full_cp = pair_cp;
            step = 12;
        }
        for ub in _utf8_bytes(full_cp) {
            out.push(ub);
        }
        i += step;
    }
    return out;
}

pub fn _scan_digits(data: &Vec<i64>, start: i32) -> i32 {
    let n: i32 = data.len() as i32;
    let mut i: i32 = start;
    while i < n && is_ascii_digit(data[i as usize]) {
        i += 1;
    }
    return i;
}

pub fn _is_minus(b: i64) -> bool {
    return match b {
        45 => true,
        _ => false,
    };
}

pub fn _is_zero(b: i64) -> bool {
    return match b {
        48 => true,
        _ => false,
    };
}

pub fn _is_dot(b: i64) -> bool {
    return match b {
        46 => true,
        _ => false,
    };
}

pub fn _is_exp(b: i64) -> bool {
    return match b {
        101 => true,
        69 => true,
        _ => false,
    };
}

pub fn _is_sign(b: i64) -> bool {
    return match b {
        43 => true,
        45 => true,
        _ => false,
    };
}

pub fn validate_json_number(data: &Vec<i64>, start: i32) -> i32 {
    let err: i32 = 0;
    let n: i32 = data.len() as i32;
    let mut i: i32 = start;
    if i >= n {
        return err;
    }
    if _is_minus(data[i as usize]) {
        i += 1;
        if i >= n {
            return err;
        }
    }
    let d_int: i64 = data[i as usize];
    let lead_zero: bool = _is_zero(d_int);
    if lead_zero {
        i += 1;
        if i < n && is_ascii_digit(data[i as usize]) {
            return err;
        }
    }
    if !(lead_zero) {
        if d_int < 49 || d_int > 57 {
            return err;
        }
        i = _scan_digits(data, (i + 1));
    }
    if i < n && _is_dot(data[i as usize]) {
        i += 1;
        if i >= n || !(is_ascii_digit(data[i as usize])) {
            return err;
        }
        i = _scan_digits(data, i);
    }
    if i < n && _is_exp(data[i as usize]) {
        i += 1;
        if i >= n {
            return err;
        }
        if _is_sign(data[i as usize]) {
            i += 1;
            if i >= n {
                return err;
            }
        }
        if !(is_ascii_digit(data[i as usize])) {
            return err;
        }
        i = _scan_digits(data, i);
    }
    return i;
}

pub fn _is_valid_escape(b: i64) -> bool {
    return match b {
        34 => true,
        92 => true,
        47 => true,
        98 => true,
        102 => true,
        110 => true,
        114 => true,
        116 => true,
        _ => false,
    };
}

pub fn _validate_escape_len(data: &Vec<i64>, pos: i32) -> i32 {
    if (pos + 1) >= (data.len() as i32 as i32) {
        return 0;
    }
    let nxt: i64 = data[(pos + 1) as usize];
    if _is_valid_escape(nxt) {
        return 2;
    }
    if !(_is_u_byte(nxt)) {
        return 0;
    }
    if _parse_hex4(data, (pos + 2)) < (0 as i64) {
        return 0;
    }
    return 6;
}

pub fn validate_json_string(data: &Vec<i64>, start: i32) -> i32 {
    let err: i32 = 0;
    let n: i32 = data.len() as i32;
    if start >= n || data[start as usize] != 34 {
        return err;
    }
    let mut i: i32 = (start + 1);
    while i < n {
        let b: i64 = data[i as usize];
        if b == (34 as i64) {
            return (i + 1);
        }
        if b == (92 as i64) {
            let esc_len: i32 = _validate_escape_len(data, i);
            if esc_len == 0 {
                return err;
            }
            i += esc_len;
            continue;
        }
        if b >= 0 && b < 32 {
            return err;
        }
        i += 1;
    }
    return err;
}

pub fn _match_literal4(data: &Vec<i64>, pos: i32, c0: i64, c1: i64, c2: i64, c3: i64) -> bool {
    if (pos + 4) > (data.len() as i32 as i32) {
        return false;
    }
    if data[pos as usize] != c0 {
        return false;
    }
    if data[(pos + 1) as usize] != c1 {
        return false;
    }
    if data[(pos + 2) as usize] != c2 {
        return false;
    }
    if data[(pos + 3) as usize] != c3 {
        return false;
    }
    return true;
}

pub fn _match_false(data: &Vec<i64>, pos: i32) -> bool {
    if (pos + 5) > (data.len() as i32 as i32) {
        return false;
    }
    if data[pos as usize] != (102 as i64) {
        return false;
    }
    if data[(pos + 1) as usize] != (97 as i64) {
        return false;
    }
    if data[(pos + 2) as usize] != (108 as i64) {
        return false;
    }
    if data[(pos + 3) as usize] != (115 as i64) {
        return false;
    }
    if data[(pos + 4) as usize] != (101 as i64) {
        return false;
    }
    return true;
}

pub fn _stack_push(xs: &Vec<i64>, val: i64) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    for x in xs {
        out.push(*x);
    }
    out.push(val);
    return out;
}

pub fn _stack_drop_last(xs: &Vec<i64>) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    let n: i32 = xs.len() as i32;
    let mut i: i32 = 0;
    while (i + 1) < n {
        out.push(xs[i as usize]);
        i += 1;
    }
    return out;
}

pub fn _json_value_kind(b: i64) -> i32 {
    return match b {
        123 => 1,
        91 => 2,
        34 => 3,
        116 => 4,
        102 => 5,
        110 => 6,
        45 => 7,
        _ => 0,
    };
}

pub fn _after_value_state(stack: &Vec<i64>) -> i32 {
    if (stack.len() as i32 as i32) == 0 {
        return 8;
    }
    let top_k: i64 = stack[((stack.len() as i32 as i32) - 1) as usize];
    return match top_k {
        1 => 5,
        _ => 7,
    };
}

pub fn _scalar_value_end(data: &Vec<i64>, pos: i32, b: i64, vkind: i32) -> i32 {
    if vkind == 3 {
        return validate_json_string(data, pos);
    }
    if vkind == 4 {
        if _match_literal4(data, pos, 116, 114, 117, 101) {
            return (pos + 4);
        }
        return 0;
    }
    if vkind == 5 {
        if _match_false(data, pos) {
            return (pos + 5);
        }
        return 0;
    }
    if vkind == 6 {
        if _match_literal4(data, pos, 110, 117, 108, 108) {
            return (pos + 4);
        }
        return 0;
    }
    if vkind == 7 || is_ascii_digit(b) {
        return validate_json_number(data, pos);
    }
    return 0;
}

pub fn _container_open_state(vkind: i32) -> i32 {
    return match vkind {
        1 => 1,
        _ => 6,
    };
}

pub fn json_validate(data: &Vec<i64>) -> bool {
    let n: i32 = data.len() as i32;
    let mut pos: i32 = skip_ws(data, 0);
    if pos >= n {
        return false;
    }
    let mut stack: Vec<i64> = vec![];
    let mut state: i32 = 0;
    while pos < n {
        pos = skip_ws(data, pos);
        if pos >= n {
            return state == 8;
        }
        let b: i64 = data[pos as usize];
        if state == 8 {
            return false;
        }
        let mut do_pop: bool = false;
        if state == 1 {
            if b == (125 as i64) {
                do_pop = true;
            }
            if b != (125 as i64) {
                if b != (34 as i64) {
                    return false;
                }
                let end_s: i32 = validate_json_string(data, pos);
                if end_s == 0 {
                    return false;
                }
                pos = end_s;
                state = 3;
                continue;
            }
        }
        if state == 2 {
            if b != (34 as i64) {
                return false;
            }
            let end_k: i32 = validate_json_string(data, pos);
            if end_k == 0 {
                return false;
            }
            pos = end_k;
            state = 3;
            continue;
        }
        if state == 3 {
            if b != (58 as i64) {
                return false;
            }
            pos += 1;
            state = 4;
            continue;
        }
        if state == 5 {
            if b == (44 as i64) {
                pos += 1;
                state = 2;
                continue;
            }
            if b != (125 as i64) {
                return false;
            }
            do_pop = true;
        }
        if state == 7 {
            if b == (44 as i64) {
                pos += 1;
                state = 0;
                continue;
            }
            if b != (93 as i64) {
                return false;
            }
            do_pop = true;
        }
        if state == 6 && b == 93 {
            do_pop = true;
        }
        if do_pop {
            let mut next_stack: Vec<i64> = vec![];
            let slen: i32 = stack.len() as i32;
            let mut si: i32 = 0;
            while (si + 1) < slen {
                next_stack.push(stack[si as usize]);
                si += 1;
            }
            stack = next_stack;
            if (stack.len() as i32 as i32) == 0 {
                state = 8;
            }
            if (stack.len() as i32 as i32) > 0 {
                let pop_top: i64 = stack[((stack.len() as i32 as i32) - 1) as usize];
                state = match pop_top {
                    1 => 5,
                    _ => 7,
                };
            }
            pos += 1;
            continue;
        }
        let vkind: i32 = _json_value_kind(b);
        if vkind == 1 || vkind == 2 {
            if (stack.len() as i32 as i32) >= 512 {
                return false;
            }
            let push_k: i64 = match vkind {
                1 => 1,
                _ => 2,
            };
            stack.push(push_k);
            pos += 1;
            state = _container_open_state(vkind);
            continue;
        }
        let end_v: i32 = _scalar_value_end(data, pos, b, vkind);
        if end_v == 0 {
            return false;
        }
        pos = end_v;
        state = _after_value_state(&stack);
    }
    return state == 8;
}

pub fn _list_eq(a: &Vec<i64>, b: &Vec<i64>) -> bool {
    if a.len() as i32 != b.len() as i32 {
        return false;
    }
    let mut i: i32 = 0;
    while i < (a.len() as i32 as i32) {
        if a[i as usize] != b[i as usize] {
            return false;
        }
        i += 1;
    }
    return true;
}

pub fn check_escape_unescape_roundtrip() -> bool {
    let raw: Vec<i64> = vec![97, 34, 98, 92, 99, 10, 9, 13, 8, 12, 1];
    let esc: Vec<i64> = escape_json_bytes(&raw);
    let rt: Vec<i64> = unescape_json_bytes(&esc);
    return _list_eq(&raw, &rt);
}

pub fn check_valid_json_docs() -> bool {
    if !(json_validate(&vec![123, 125])) {
        return false;
    }
    if !(json_validate(&vec![91, 93])) {
        return false;
    }
    let doc: Vec<i64> = vec![
        123, 34, 97, 34, 58, 32, 91, 49, 44, 32, 116, 114, 117, 101, 44, 32, 110, 117, 108, 108,
        44, 32, 34, 104, 105, 92, 110, 34, 93, 125,
    ];
    return json_validate(&doc);
}

pub fn check_invalid_json_docs() -> bool {
    if json_validate(&vec![91, 49, 44, 93]) {
        return false;
    }
    if json_validate(&vec![123, 97, 58, 49, 125]) {
        return false;
    }
    if json_validate(&vec![48, 49]) {
        return false;
    }
    if json_validate(&vec![49, 46]) {
        return false;
    }
    if json_validate(&vec![123, 34, 97, 34, 58, 49, 44, 125]) {
        return false;
    }
    if json_validate(&vec![]) {
        return false;
    }
    return true;
}

pub fn lemma_skip_ws() -> bool {
    return skip_ws(&vec![32, 9, 13, 10, 52, 50], 0) == 4;
}

pub fn lemma_escape_unescape_roundtrip() -> bool {
    return check_escape_unescape_roundtrip();
}

pub fn lemma_valid_json_docs() -> bool {
    return check_valid_json_docs();
}

pub fn lemma_invalid_json_docs() -> bool {
    return check_invalid_json_docs();
}

pub fn lemma_validate_number() -> bool {
    return validate_json_number(&vec![45, 49, 50, 46, 51, 52, 101, 43, 53], 0) == 9
        && validate_json_number(&vec![48, 49], 0) == 0;
}
