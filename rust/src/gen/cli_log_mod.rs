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
pub type LogLevel = i32;
pub type TokenKind = i32;
pub fn _is_slash(b: i64) -> bool {
    return b == (47 as i64);
}

pub fn _is_dot(b: i64) -> bool {
    return b == (46 as i64);
}

pub fn _is_dash(b: i64) -> bool {
    return b == (45 as i64);
}

pub fn _to_upper(b: i64) -> i64 {
    if b >= 97 && b <= 122 {
        return (b - (32 as i64));
    }
    return b;
}

pub fn log_should_emit(record_level: i64, effective_level: i64) -> bool {
    if effective_level <= (0 as i64) {
        return record_level >= (0 as i64);
    }
    return record_level >= effective_level;
}

pub fn log_effective_level(own_level: i64, parent_level: i64) -> i64 {
    if own_level != (0 as i64) {
        return own_level;
    }
    return parent_level;
}

pub fn _ascii_eq_ci(xs: &Vec<i64>, ys: &Vec<i64>) -> bool {
    if xs.len() as i32 != ys.len() as i32 {
        return false;
    }
    let n: i32 = xs.len() as i32;
    let mut i: i32 = 0;
    while i < n {
        if _to_upper(xs[i as usize]) != _to_upper(ys[i as usize]) {
            return false;
        }
        i += 1;
    }
    return true;
}

pub fn log_parse_level(name: &Vec<i64>) -> i64 {
    let mut r: i64 = 0;
    r -= 1 as i64;
    if _ascii_eq_ci(name, &vec![78, 79, 84, 83, 69, 84]) {
        r = 0;
    } else {
        if _ascii_eq_ci(name, &vec![68, 69, 66, 85, 71]) {
            r = 10;
        } else {
            if _ascii_eq_ci(name, &vec![73, 78, 70, 79]) {
                r = 20;
            } else {
                if _ascii_eq_ci(name, &vec![87, 65, 82, 78, 73, 78, 71]) {
                    r = 30;
                } else {
                    if _ascii_eq_ci(name, &vec![87, 65, 82, 78]) {
                        r = 30;
                    } else {
                        if _ascii_eq_ci(name, &vec![69, 82, 82, 79, 82]) {
                            r = 40;
                        } else {
                            if _ascii_eq_ci(name, &vec![67, 82, 73, 84, 73, 67, 65, 76]) {
                                r = 50;
                            } else {
                                if _ascii_eq_ci(name, &vec![70, 65, 84, 65, 76]) {
                                    r = 50;
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    return r;
}

pub fn cli_classify_token(tok: &Vec<i64>) -> i64 {
    let mut r: i64 = 0;
    let n: i32 = tok.len() as i32;
    if n >= 2 && _is_dash(tok[0 as usize]) {
        if _is_dash(tok[1 as usize]) {
            if n == 2 {
                r = 3;
            } else {
                r = 2;
            }
        } else {
            r = 1;
        }
    }
    return r;
}

pub fn path_splitext_idx(path: &Vec<i64>) -> i32 {
    let n: i32 = path.len() as i32;
    let mut has_sep: bool = false;
    let mut has_dot: bool = false;
    let mut sep_idx: i32 = 0;
    let mut dot_idx: i32 = 0;
    let mut i: i32 = 0;
    while i < n {
        let ch: i64 = path[i as usize];
        if _is_slash(ch) {
            has_sep = true;
            sep_idx = i;
        } else {
            if _is_dot(ch) {
                has_dot = true;
                dot_idx = i;
            }
        }
        i += 1;
    }
    if has_dot && !(has_sep) || dot_idx > sep_idx {
        let mut filename_idx: i32 = 0;
        if has_sep {
            filename_idx = (sep_idx + 1);
        }
        while filename_idx < dot_idx {
            if !(_is_dot(path[filename_idx as usize])) {
                return dot_idx;
            }
            filename_idx += 1;
        }
    }
    return n;
}

pub fn check_path_splitext_idx() -> bool {
    let c0: bool = path_splitext_idx(&vec![]) == 0;
    let c1: bool = path_splitext_idx(&vec![102, 111, 111, 46, 112, 121]) == 3;
    let c2: bool = path_splitext_idx(&vec![46, 98, 97, 115, 104, 114, 99]) == 7;
    let c3: bool = path_splitext_idx(&vec![46, 46, 98, 97, 115, 104, 114, 99]) == 8;
    let c4: bool = path_splitext_idx(&vec![46, 102, 111, 111, 46, 98, 97, 114]) == 4;
    let c5: bool = path_splitext_idx(&vec![47, 97, 46, 98, 47, 99]) == 6;
    let c6: bool = path_splitext_idx(&vec![47, 97, 46, 98, 47, 46, 99]) == 7;
    let c7: bool = path_splitext_idx(&vec![47, 97, 46, 98, 47, 46, 99, 46, 100]) == 7;
    let c8: bool = path_splitext_idx(&vec![97, 47, 98, 47, 99, 46]) == 5;
    let c9: bool = path_splitext_idx(&vec![97, 47, 98, 47, 46, 46]) == 6;
    return c0 && c1 && c2 && c3 && c4 && c5 && c6 && c7 && c8 && c9;
}

pub fn check_log_should_emit() -> bool {
    let c1: bool = log_should_emit(20, 20);
    let c2: bool = log_should_emit(30, 20);
    let c3: bool = !(log_should_emit(10, 20));
    let c4: bool = log_should_emit(10, 0);
    let c5: bool = log_should_emit(50, 40);
    let c6: bool = !(log_should_emit(30, 40));
    let e1: bool = log_effective_level(0, 30) == (30 as i64);
    let e2: bool = log_effective_level(10, 30) == (10 as i64);
    let p1: bool = log_parse_level(&vec![100, 101, 98, 117, 103]) == (10 as i64);
    let p2: bool = log_parse_level(&vec![73, 78, 70, 79]) == (20 as i64);
    let p3: bool = log_parse_level(&vec![87, 65, 82, 78, 73, 78, 71]) == (30 as i64);
    let p4: bool = log_parse_level(&vec![69, 82, 82, 79, 82]) == (40 as i64);
    let p5: bool = log_parse_level(&vec![67, 82, 73, 84, 73, 67, 65, 76]) == (50 as i64);
    let mut neg1: i64 = 0;
    neg1 -= 1 as i64;
    let p6: bool = log_parse_level(&vec![120, 121, 122]) == neg1;
    return c1 && c2 && c3 && c4 && c5 && c6 && e1 && e2 && p1 && p2 && p3 && p4 && p5 && p6;
}

pub fn check_cli_classify_token() -> bool {
    let c0: bool = cli_classify_token(&vec![]) == (0 as i64);
    let c1: bool = cli_classify_token(&vec![45]) == (0 as i64);
    let c2: bool = cli_classify_token(&vec![102, 111, 111]) == (0 as i64);
    let c3: bool = cli_classify_token(&vec![45, 118]) == (1 as i64);
    let c4: bool = cli_classify_token(&vec![45, 97, 98, 99]) == (1 as i64);
    let c5: bool = cli_classify_token(&vec![45, 45]) == (3 as i64);
    let c6: bool =
        cli_classify_token(&vec![45, 45, 118, 101, 114, 98, 111, 115, 101]) == (2 as i64);
    return c0 && c1 && c2 && c3 && c4 && c5 && c6;
}

pub fn lemma_path_splitext_idx() -> bool {
    return check_path_splitext_idx();
}

pub fn lemma_log_should_emit() -> bool {
    return check_log_should_emit();
}

pub fn lemma_cli_classify_token() -> bool {
    return check_cli_classify_token();
}
