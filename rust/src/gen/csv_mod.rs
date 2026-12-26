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

pub type QuoteStyle = i32;
pub type FieldLimit = i32;
pub type ByteVal = i32;
pub fn csv_is_ws(b: i64) -> bool {
    return match b {
        32 => true,
        9 => true,
        13 => true,
        10 => true,
        11 => true,
        12 => true,
        _ => false,
    };
}

pub fn _contains_code(xs: &Vec<i64>, target: i64) -> bool {
    let n: i32 = xs.len() as i32;
    let mut i: i32 = 0;
    while i < n {
        if xs[i as usize] == target {
            return true;
        }
        i += 1;
    }
    return false;
}

pub fn csv_needs_quote(
    field_bytes: &Vec<i64>,
    delim: i64,
    quote: i64,
    lineterminator_bytes: &Vec<i64>,
) -> bool {
    let n: i32 = field_bytes.len() as i32;
    let mut i: i32 = 0;
    while i < n {
        let c: i64 = field_bytes[i as usize];
        if c == delim {
            return true;
        }
        if quote >= 0 && c == quote {
            return true;
        }
        if _contains_code(lineterminator_bytes, c) {
            return true;
        }
        i += 1;
    }
    return false;
}

pub fn _list_len_i64(xs: &Vec<i64>) -> i64 {
    let mut total: i64 = 0;
    let one: i64 = 1;
    let mut i: i32 = 0;
    let n: i32 = xs.len() as i32;
    while i < n {
        total += one;
        i += 1;
    }
    return total;
}

pub fn _flush_field(out: &Vec<i64>, field: &Vec<i64>, flen: i64) -> Vec<i64> {
    let mut res: Vec<i64> = vec![];
    let mut i: i32 = 0;
    let olen: i32 = out.len() as i32;
    while i < olen {
        res.push(out[i as usize]);
        i += 1;
    }
    res.push(flen);
    let mut j: i32 = 0;
    let n: i32 = field.len() as i32;
    while j < n {
        res.push(field[j as usize]);
        j += 1;
    }
    return res;
}

pub fn _err_result(code: i64, detail: i64) -> Vec<i64> {
    let mut res: Vec<i64> = vec![];
    res.push(code);
    res.push(detail);
    return res;
}

pub fn csv_parse_row(
    line_bytes: &Vec<i64>,
    delim: i64,
    quote: i64,
    escape: i64,
    doublequote: bool,
    skipinitialspace: bool,
    quoting: i64,
    strict: bool,
    field_limit: i64,
) -> Vec<i64> {
    let none_val: i64 = (0 - 1);
    let has_quote: bool = quote != none_val;
    let has_escape: bool = escape != none_val;
    let quote_enabled: bool = match quoting {
        3 => false,
        _ => true,
    };
    let esc_without_quote: bool = match quoting {
        3 => true,
        _ => !(has_quote),
    };
    let len_row: i32 = line_bytes.len() as i32;
    let row_len_i64: i64 = _list_len_i64(line_bytes);
    if row_len_i64 > field_limit {
        return _err_result(1, field_limit);
    }
    let mut state: i32 = 0;
    let mut prev_state: i32 = 1;
    let mut out: Vec<i64> = vec![0];
    let mut cur: Vec<i64> = vec![];
    let mut cur_start: i32 = 0;
    let mut cur_len: i64 = 0;
    let mut idx: i32 = 0;
    let mut fj: i32 = 0;
    while idx < len_row {
        let ch: i64 = line_bytes[idx as usize];
        let mut do_flush: bool = false;
        let mut step: i32 = 1;
        if state == 0 {
            cur_start = cur.len() as i32;
            cur_len = 0;
            if skipinitialspace && csv_is_ws(ch) {
                idx += 1;
                continue;
            }
            if has_quote && ch == quote {
                if quoting == (3 as i64) {
                    if has_escape && ch == escape {
                        prev_state = 1;
                        state = 4;
                    } else {
                        if ch == delim {
                            do_flush = true;
                        } else {
                            cur.push(ch);
                            cur_len += 1;
                            state = 1;
                            prev_state = 1;
                        }
                    }
                } else {
                    if quote_enabled {
                        state = 2;
                        prev_state = 2;
                    }
                }
            } else {
                if has_escape && ch == escape {
                    prev_state = 1;
                    state = 4;
                } else {
                    if ch == delim {
                        do_flush = true;
                    } else {
                        cur.push(ch);
                        cur_len += 1;
                        state = 1;
                        prev_state = 1;
                    }
                }
            }
        } else {
            if state == 1 {
                let mut is_esc_in_field: bool = false;
                if has_escape && ch == escape {
                    is_esc_in_field = esc_without_quote;
                }
                if is_esc_in_field {
                    prev_state = 1;
                    state = 4;
                } else {
                    if ch == delim {
                        do_flush = true;
                    } else {
                        cur.push(ch);
                        cur_len += 1;
                    }
                }
            } else {
                if state == 2 {
                    if has_escape && ch == escape {
                        prev_state = 2;
                        state = 4;
                    } else {
                        let mut is_dq: bool = false;
                        if has_quote && ch == quote {
                            if doublequote && (idx + 1) < len_row {
                                if line_bytes[(idx + 1) as usize] == quote {
                                    is_dq = true;
                                }
                            }
                        }
                        if is_dq {
                            cur.push(quote);
                            cur_len += 1;
                            step = 2;
                        } else {
                            if has_quote && ch == quote {
                                state = 3;
                            } else {
                                cur.push(ch);
                                cur_len += 1;
                            }
                        }
                    }
                } else {
                    if state == 3 {
                        if ch == delim {
                            do_flush = true;
                        } else {
                            if csv_is_ws(ch) {
                                step = 1;
                            } else {
                                if strict {
                                    return _err_result(2, quote);
                                }
                                return _err_result(3, ch);
                            }
                        }
                    } else {
                        cur.push(ch);
                        cur_len += 1;
                        state = prev_state;
                    }
                }
            }
        }
        if do_flush {
            out.push(cur_len);
            fj = cur_start;
            while fj < cur.len() as i32 {
                let f_elem: i64 = cur[fj as usize];
                out.push(f_elem);
                fj += 1;
            }
            if (cur_len as i64) > field_limit {
                return _err_result(1, field_limit);
            }
            cur_start = cur.len() as i32;
            cur_len = 0;
            state = 0;
        }
        if cur_len > field_limit {
            return _err_result(1, field_limit);
        }
        idx += step;
    }
    let end_err: i64 = match state {
        2 => 4,
        4 => 5,
        _ => 0,
    };
    if end_err == (4 as i64) {
        if strict {
            return _err_result(4, 0);
        }
        let mut ends_with_esc: bool = false;
        if has_escape && len_row > 0 {
            if line_bytes[(len_row - 1) as usize] == escape {
                ends_with_esc = true;
            }
        }
        if !(ends_with_esc) {
            return _err_result(4, 0);
        }
    } else {
        if end_err == (5 as i64) {
            return _err_result(5, 0);
        } else {
            /* pass */
        }
    }
    out.push(cur_len);
    fj = cur_start;
    while fj < (cur.len() as i32 as i32) {
        let tail_elem: i64 = cur[fj as usize];
        out.push(tail_elem);
        fj += 1;
    }
    if cur_len > field_limit {
        return _err_result(1, field_limit);
    }
    return out;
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

pub fn check_basic_row() -> bool {
    let res: Vec<i64> = csv_parse_row(
        &vec![97, 44, 98, 44, 99],
        44,
        34,
        (0 - 1),
        true,
        false,
        0,
        false,
        1024,
    );
    return _list_eq(&res, &vec![0, 1, 97, 1, 98, 1, 99]);
}

pub fn check_quoted_delim_and_doublequote() -> bool {
    let row: Vec<i64> = vec![34, 97, 44, 98, 34, 44, 34, 99, 34, 34, 100, 34];
    let res: Vec<i64> = csv_parse_row(&row, 44, 34, (0 - 1), true, false, 0, false, 1024);
    let expected: Vec<i64> = vec![0, 3, 97, 44, 98, 3, 99, 34, 100];
    return _list_eq(&res, &expected);
}

pub fn check_skipinitialspace() -> bool {
    let row: Vec<i64> = vec![97, 44, 32, 98, 44, 32, 32, 99];
    let res: Vec<i64> = csv_parse_row(&row, 44, 34, (0 - 1), true, true, 0, false, 1024);
    return _list_eq(&res, &vec![0, 1, 97, 1, 98, 1, 99]);
}

pub fn check_quote_none_escapechar() -> bool {
    let row: Vec<i64> = vec![97, 44, 98, 92, 44, 99, 44, 100];
    let res: Vec<i64> = csv_parse_row(&row, 44, 34, 92, true, false, 3, false, 1024);
    return _list_eq(&res, &vec![0, 1, 97, 3, 98, 44, 99, 1, 100]);
}

pub fn check_unclosed_quote_and_field_limit() -> bool {
    let r1: Vec<i64> = csv_parse_row(
        &vec![97, 44, 34, 98],
        44,
        34,
        (0 - 1),
        true,
        false,
        0,
        false,
        1024,
    );
    let r2: Vec<i64> = csv_parse_row(
        &vec![34, 97, 98, 99, 100, 34],
        44,
        34,
        (0 - 1),
        true,
        false,
        0,
        false,
        3,
    );
    let r3: Vec<i64> = csv_parse_row(
        &vec![34, 97, 34, 98],
        44,
        34,
        (0 - 1),
        true,
        false,
        0,
        true,
        1024,
    );
    if (r1.len() as i32 as i32) == 0 {
        return false;
    }
    if (r2.len() as i32 as i32) == 0 {
        return false;
    }
    if (r3.len() as i32 as i32) == 0 {
        return false;
    }
    return r1[0 as usize] == 4 && r2[0 as usize] == 1 && r3[0 as usize] == 2;
}

pub fn lemma_csv_basic_row() -> bool {
    return check_basic_row();
}

pub fn lemma_csv_quoted_delim_and_doublequote() -> bool {
    return check_quoted_delim_and_doublequote();
}

pub fn lemma_csv_skipinitialspace() -> bool {
    return check_skipinitialspace();
}

pub fn lemma_csv_quote_none_escapechar() -> bool {
    return check_quote_none_escapechar();
}

pub fn lemma_csv_errors() -> bool {
    return check_unclosed_quote_and_field_limit();
}

pub fn lemma_csv_needs_quote() -> bool {
    return csv_needs_quote(&vec![97, 44, 98], 44, 34, &vec![13, 10])
        && !(csv_needs_quote(&vec![97, 98, 99], 44, 34, &vec![13, 10]));
}
