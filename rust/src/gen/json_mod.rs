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
    let mut u: Vec<i64> = vec![];
    if cp < (128 as i64) {
        u.push(cp);
    } else {
        if cp < (2048 as i64) {
            u.push(((192 as i64) + (cp / (64 as i64))));
            u.push(((128 as i64) + (cp % (64 as i64))));
        } else {
            if cp < (65536 as i64) {
                u.push(((224 as i64) + (cp / (4096 as i64))));
                u.push(((128 as i64) + ((cp / (64 as i64)) % (64 as i64))));
                u.push(((128 as i64) + (cp % (64 as i64))));
            } else {
                u.push(((240 as i64) + (cp / (262144 as i64))));
                u.push(((128 as i64) + ((cp / (4096 as i64)) % (64 as i64))));
                u.push(((128 as i64) + ((cp / (64 as i64)) % (64 as i64))));
                u.push(((128 as i64) + (cp % (64 as i64))));
            }
        }
    }
    return u;
}

pub fn escape_json_bytes(data: &Vec<i64>) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    let n: i32 = data.len() as i32;
    let mut i: i32 = 0;
    while i < n {
        let b: i64 = data[i as usize];
        let esc_ch: i64 = match b {
            34 => 34,
            92 => 92,
            8 => 98,
            12 => 102,
            10 => 110,
            13 => 114,
            9 => 116,
            _ => 0,
        };
        if esc_ch != (0 as i64) {
            out.push(92);
            out.push(esc_ch);
        } else {
            if b >= 0 && b < 32 {
                out.push(92);
                out.push(117);
                out.push(48);
                out.push(48);
                out.push(to_hex_byte((b / (16 as i64))));
                out.push(to_hex_byte((b % (16 as i64))));
            } else {
                out.push(b);
            }
        }
        i += 1;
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
    if d0 < (0 as i64) {
        return err;
    }
    if d1 < (0 as i64) {
        return err;
    }
    if d2 < (0 as i64) {
        return err;
    }
    if d3 < (0 as i64) {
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

pub fn unescape_json_bytes(data: &Vec<i64>) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    let n: i32 = data.len() as i32;
    let mut i: i32 = 0;
    while i < n {
        let b: i64 = data[i as usize];
        if b != (92 as i64) {
            out.push(b);
            i += 1;
            continue;
        }
        if (i + 1) >= n {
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
        let is_u: bool = match nxt {
            117 => true,
            _ => false,
        };
        if !(is_u) {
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
        let mut step: i32 = 6;
        let mut full_cp: i64 = cp;
        if cp >= 55296 && cp <= 56319 {
            if (i + 12) <= n {
                if data[(i + 6) as usize] == 92 && data[(i + 7) as usize] == 117 {
                    let low: i64 = _parse_hex4(data, (i + 8));
                    if low >= 56320 && low <= 57343 {
                        full_cp = (((65536 as i64) + ((cp - (55296 as i64)) * (1024 as i64)))
                            + (low - (56320 as i64)));
                        step = 12;
                    }
                }
            }
        }
        let u: Vec<i64> = _utf8_bytes(full_cp);
        let mut j: i32 = 0;
        let ulen: i32 = u.len() as i32;
        while j < ulen {
            out.push(u[j as usize]);
            j += 1;
        }
        i += step;
    }
    return out;
}

pub fn validate_json_number(data: &Vec<i64>, start: i32) -> i32 {
    let err: i32 = 0;
    let n: i32 = data.len() as i32;
    let mut i: i32 = start;
    if i >= n {
        return err;
    }
    let d_lead: i64 = data[i as usize];
    let lead_sign: bool = match d_lead {
        45 => true,
        _ => false,
    };
    if lead_sign {
        i += 1;
        if i >= n {
            return err;
        }
    }
    let d_int: i64 = data[i as usize];
    let lead_zero: bool = match d_int {
        48 => true,
        _ => false,
    };
    if lead_zero {
        i += 1;
        if i < n && is_ascii_digit(data[i as usize]) {
            return err;
        }
    } else {
        if d_int >= 49 && d_int <= 57 {
            i += 1;
            while i < n && is_ascii_digit(data[i as usize]) {
                i += 1;
            }
        } else {
            return err;
        }
    }
    if i < n {
        let d_dot: i64 = data[i as usize];
        let has_dot: bool = match d_dot {
            46 => true,
            _ => false,
        };
        if has_dot {
            i += 1;
            if i >= n {
                return err;
            }
            if !(is_ascii_digit(data[i as usize])) {
                return err;
            }
            while i < n && is_ascii_digit(data[i as usize]) {
                i += 1;
            }
        }
    }
    if i < n {
        let ch: i64 = data[i as usize];
        let is_exp: bool = match ch {
            101 => true,
            69 => true,
            _ => false,
        };
        if is_exp {
            i += 1;
            if i >= n {
                return err;
            }
            let sgn: i64 = data[i as usize];
            let is_sgn: bool = match sgn {
                43 => true,
                45 => true,
                _ => false,
            };
            if is_sgn {
                i += 1;
                if i >= n {
                    return err;
                }
            }
            if !(is_ascii_digit(data[i as usize])) {
                return err;
            }
            while i < n && is_ascii_digit(data[i as usize]) {
                i += 1;
            }
        }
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

pub fn validate_json_string(data: &Vec<i64>, start: i32) -> i32 {
    let err: i32 = 0;
    let n: i32 = data.len() as i32;
    if start >= n {
        return err;
    }
    if data[start as usize] != (34 as i64) {
        return err;
    }
    let mut i: i32 = (start + 1);
    while i < n {
        let b: i64 = data[i as usize];
        let b_kind: i32 = match b {
            34 => 1,
            92 => 2,
            _ => 0,
        };
        if b_kind == 1 {
            return (i + 1);
        } else {
            if b_kind == 2 {
                if (i + 1) >= n {
                    return err;
                }
                let nxt: i64 = data[(i + 1) as usize];
                if _is_valid_escape(nxt) {
                    i += 2;
                } else {
                    let is_u_esc: bool = match nxt {
                        117 => true,
                        _ => false,
                    };
                    if !(is_u_esc) {
                        return err;
                    }
                    let cp: i64 = _parse_hex4(data, (i + 2));
                    if cp < (0 as i64) {
                        return err;
                    }
                    i += 6;
                }
            } else {
                if b >= 0 && b < 32 {
                    return err;
                }
                i += 1;
            }
        }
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
    let n: i32 = xs.len() as i32;
    let mut i: i32 = 0;
    while i < n {
        out.push(xs[i as usize]);
        i += 1;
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
        let mut do_pop: bool = false;
        let mut push_val: i64 = 0;
        if state == 8 {
            return false;
        } else {
            if state == 1 {
                if b == (125 as i64) {
                    do_pop = true;
                    pos += 1;
                } else {
                    if b == (34 as i64) {
                        let end_s: i32 = validate_json_string(data, pos);
                        if end_s == 0 {
                            return false;
                        }
                        pos = end_s;
                        state = 3;
                    } else {
                        return false;
                    }
                }
            } else {
                if state == 2 {
                    if b == (34 as i64) {
                        let end_k: i32 = validate_json_string(data, pos);
                        if end_k == 0 {
                            return false;
                        }
                        pos = end_k;
                        state = 3;
                    } else {
                        return false;
                    }
                } else {
                    if state == 3 {
                        if b == (58 as i64) {
                            pos += 1;
                            state = 4;
                        } else {
                            return false;
                        }
                    } else {
                        if state == 5 {
                            if b == (44 as i64) {
                                pos += 1;
                                state = 2;
                            } else {
                                if b == (125 as i64) {
                                    do_pop = true;
                                    pos += 1;
                                } else {
                                    return false;
                                }
                            }
                        } else {
                            if state == 7 {
                                if b == (44 as i64) {
                                    pos += 1;
                                    state = 0;
                                } else {
                                    if b == (93 as i64) {
                                        do_pop = true;
                                        pos += 1;
                                    } else {
                                        return false;
                                    }
                                }
                            } else {
                                if state == 6 && b == 93 {
                                    do_pop = true;
                                    pos += 1;
                                } else {
                                    let vkind: i32 = match b {
                                        123 => 1,
                                        91 => 2,
                                        34 => 3,
                                        116 => 4,
                                        102 => 5,
                                        110 => 6,
                                        45 => 7,
                                        _ => 0,
                                    };
                                    if vkind == 1 {
                                        if (stack.len() as i32 as i32) >= 512 {
                                            return false;
                                        }
                                        push_val = 1;
                                        pos += 1;
                                        state = 1;
                                    } else {
                                        if vkind == 2 {
                                            if (stack.len() as i32 as i32) >= 512 {
                                                return false;
                                            }
                                            push_val = 2;
                                            pos += 1;
                                            state = 6;
                                        } else {
                                            let mut end_v: i32 = 0;
                                            if vkind == 3 {
                                                end_v = validate_json_string(data, pos);
                                            } else {
                                                if vkind == 4 {
                                                    if _match_literal4(
                                                        data, pos, 116, 114, 117, 101,
                                                    ) {
                                                        end_v = (pos + 4);
                                                    }
                                                } else {
                                                    if vkind == 5 {
                                                        if _match_false(data, pos) {
                                                            end_v = (pos + 5);
                                                        }
                                                    } else {
                                                        if vkind == 6 {
                                                            if _match_literal4(
                                                                data, pos, 110, 117, 108, 108,
                                                            ) {
                                                                end_v = (pos + 4);
                                                            }
                                                        } else {
                                                            if vkind == 7 {
                                                                end_v =
                                                                    validate_json_number(data, pos);
                                                            } else {
                                                                if is_ascii_digit(b) {
                                                                    end_v = validate_json_number(
                                                                        data, pos,
                                                                    );
                                                                }
                                                            }
                                                        }
                                                    }
                                                }
                                            }
                                            if end_v == 0 {
                                                return false;
                                            }
                                            pos = end_v;
                                            if (stack.len() as i32 as i32) == 0 {
                                                state = 8;
                                            } else {
                                                let top_k: i64 = stack
                                                    [((stack.len() as i32 as i32) - 1) as usize];
                                                state = match top_k {
                                                    1 => 5,
                                                    _ => 7,
                                                };
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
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
            } else {
                let pop_top: i64 = stack[((stack.len() as i32 as i32) - 1) as usize];
                state = match pop_top {
                    1 => 5,
                    _ => 7,
                };
            }
        }
        if push_val != (0 as i64) {
            stack.push(push_val);
        }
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
