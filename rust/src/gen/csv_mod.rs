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
    for x in xs {
        if *x == target {
            return true;
        }
    }
    return false;
}

pub fn csv_needs_quote(
    field_bytes: &Vec<i64>,
    delim: i64,
    quote: i64,
    lineterminator_bytes: &Vec<i64>,
) -> bool {
    for c in field_bytes {
        if *c == delim {
            return true;
        }
        if quote >= 0 && *c == quote {
            return true;
        }
        if _contains_code(lineterminator_bytes, *c) {
            return true;
        }
    }
    return false;
}

pub fn _list_len_i64(xs: &Vec<i64>) -> i64 {
    let mut total: i64 = 0;
    let one: i64 = 1;
    for _x in xs {
        total += one;
    }
    return total;
}

pub fn _flush_field(out: &Vec<i64>, field: &Vec<i64>, flen: i64) -> Vec<i64> {
    let mut res: Vec<i64> = vec![];
    for x in out {
        res.push(*x);
    }
    res.push(flen);
    for y in field {
        res.push(*y);
    }
    return res;
}

pub fn _err_result(code: i64, detail: i64) -> Vec<i64> {
    return vec![code, detail];
}

pub fn _quote_enabled(quoting: i64) -> bool {
    return match quoting {
        3 => false,
        _ => true,
    };
}

pub fn _esc_without_quote(quoting: i64, has_quote: bool) -> bool {
    return match quoting {
        3 => true,
        _ => !(has_quote),
    };
}

pub fn _end_error_code(state: i32) -> i64 {
    return match state {
        2 => 4,
        4 => 5,
        _ => 0,
    };
}

pub fn _csv_start_action(
    ch: i64,
    delim: i64,
    quote: i64,
    escape: i64,
    has_quote: bool,
    has_escape: bool,
    quote_enabled: bool,
    skipinitialspace: bool,
) -> i32 {
    if skipinitialspace && csv_is_ws(ch) {
        return 5;
    }
    if has_quote && quote_enabled && ch == quote {
        return 2;
    }
    if has_escape && ch == escape {
        return 3;
    }
    if ch == delim {
        return 4;
    }
    return 1;
}

pub fn _csv_in_field_action(
    ch: i64,
    delim: i64,
    escape: i64,
    has_escape: bool,
    esc_without_quote: bool,
) -> i32 {
    if has_escape && ch == escape && esc_without_quote {
        return 3;
    }
    if ch == delim {
        return 4;
    }
    return 0;
}

pub fn _csv_quoted_action(
    ch: i64,
    is_dq: bool,
    quote: i64,
    escape: i64,
    has_quote: bool,
    has_escape: bool,
) -> i32 {
    if has_escape && ch == escape {
        return 3;
    }
    if is_dq {
        return 6;
    }
    if has_quote && ch == quote {
        return 7;
    }
    return 0;
}

pub fn _csv_after_quote_action(ch: i64, delim: i64, strict: bool) -> i32 {
    if ch == delim {
        return 4;
    }
    if csv_is_ws(ch) {
        return 5;
    }
    if strict {
        return 8;
    }
    return 9;
}

pub fn _csv_step_action(
    state: i32,
    ch: i64,
    is_dq: bool,
    delim: i64,
    quote: i64,
    escape: i64,
    has_quote: bool,
    has_escape: bool,
    quote_enabled: bool,
    esc_without_quote: bool,
    skipinitialspace: bool,
    strict: bool,
) -> i32 {
    return match state {
        0 => _csv_start_action(
            ch,
            delim,
            quote,
            escape,
            has_quote,
            has_escape,
            quote_enabled,
            skipinitialspace,
        ),
        1 => _csv_in_field_action(ch, delim, escape, has_escape, esc_without_quote),
        2 => _csv_quoted_action(ch, is_dq, quote, escape, has_quote, has_escape),
        3 => _csv_after_quote_action(ch, delim, strict),
        _ => 10,
    };
}

pub fn _is_doublequote_at(
    line_bytes: &Vec<i64>,
    idx: i32,
    quote: i64,
    has_quote: bool,
    doublequote: bool,
) -> bool {
    if !(has_quote) || !(doublequote) {
        return false;
    }
    if line_bytes[idx as usize] != quote {
        return false;
    }
    if (idx + 1) >= (line_bytes.len() as i32 as i32) {
        return false;
    }
    return line_bytes[(idx + 1) as usize] == quote;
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
    let quote_enabled: bool = _quote_enabled(quoting);
    let esc_without_quote: bool = _esc_without_quote(quoting, has_quote);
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
    while idx < len_row {
        let ch: i64 = line_bytes[idx as usize];
        if state == 0 {
            cur_start = cur.len() as i32;
            cur_len = 0;
        }
        let is_dq: bool = _is_doublequote_at(line_bytes, idx, quote, has_quote, doublequote);
        let action: i32 = _csv_step_action(
            state,
            ch,
            is_dq,
            delim,
            quote,
            escape,
            has_quote,
            has_escape,
            quote_enabled,
            esc_without_quote,
            skipinitialspace,
            strict,
        );
        if action == 8 {
            return _err_result(2, quote);
        }
        if action == 9 {
            return _err_result(3, ch);
        }
        if action == 5 {
            idx += 1;
            continue;
        }
        if action == 0 {
            cur.push(ch);
            cur_len += 1;
        }
        if action == 1 {
            cur.push(ch);
            cur_len += 1;
            state = 1;
            prev_state = 1;
        }
        if action == 2 {
            state = 2;
            prev_state = 2;
        }
        if action == 3 {
            prev_state = state;
            state = 4;
        }
        if action == 6 {
            cur.push(quote);
            cur_len += 1;
        }
        if action == 7 {
            state = 3;
        }
        if action == 10 {
            cur.push(ch);
            cur_len += 1;
            state = prev_state;
        }
        if action == 4 {
            out.push(cur_len);
            let mut fj: i32 = cur_start;
            while fj < (cur.len() as i32 as i32) {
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
        let step: i32 = match action {
            6 => 2,
            _ => 1,
        };
        idx += step;
    }
    let end_err: i64 = _end_error_code(state);
    if end_err == (5 as i64) {
        return _err_result(5, 0);
    }
    if end_err == (4 as i64) {
        if strict {
            return _err_result(4, 0);
        }
        let ends_with_esc: bool =
            has_escape && len_row > 0 && line_bytes[(len_row - 1) as usize] == escape;
        if !(ends_with_esc) {
            return _err_result(4, 0);
        }
    }
    out.push(cur_len);
    let mut tj: i32 = cur_start;
    while tj < (cur.len() as i32 as i32) {
        let tail_elem: i64 = cur[tj as usize];
        out.push(tail_elem);
        tj += 1;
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
    if r1.len() as i32 == 0 || r2.len() as i32 == 0 || r3.len() as i32 == 0 {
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
