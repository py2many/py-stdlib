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
pub type NonNeg = i32;
pub fn _is_bang(b: i64) -> bool {
    return match b {
        33 => true,
        _ => false,
    };
}

pub fn _is_dash(b: i64) -> bool {
    return match b {
        45 => true,
        _ => false,
    };
}

pub fn _is_rbracket(b: i64) -> bool {
    return match b {
        93 => true,
        _ => false,
    };
}

pub fn _is_single_quote(b: i64) -> bool {
    return match b {
        39 => true,
        _ => false,
    };
}

pub fn _is_space_or_tab(b: i64) -> bool {
    return match b {
        32 => true,
        9 => true,
        _ => false,
    };
}

pub fn _is_newline(b: i64) -> bool {
    return match b {
        10 => true,
        _ => false,
    };
}

pub fn _is_ascii_ws(b: i64) -> bool {
    return match b {
        32 => true,
        9 => true,
        10 => true,
        11 => true,
        12 => true,
        13 => true,
        _ => false,
    };
}

pub fn is_ascii_lower(b: i64) -> bool {
    return b >= 97 && b <= 122;
}

pub fn is_ascii_upper(b: i64) -> bool {
    return b >= 65 && b <= 90;
}

pub fn is_ascii_digit_b(b: i64) -> bool {
    return b >= 48 && b <= 57;
}

pub fn is_ascii_ident_start(b: i64) -> bool {
    if is_ascii_lower(b) {
        return true;
    }
    if is_ascii_upper(b) {
        return true;
    }
    return b == (95 as i64);
}

pub fn is_ascii_ident_cont(b: i64) -> bool {
    if is_ascii_ident_start(b) {
        return true;
    }
    return is_ascii_digit_b(b);
}

pub fn _to_ascii_upper(b: i64) -> i64 {
    if is_ascii_lower(b) {
        return (b - (32 as i64));
    }
    return b;
}

pub fn _to_ascii_lower(b: i64) -> i64 {
    if is_ascii_upper(b) {
        return (b + (32 as i64));
    }
    return b;
}

pub fn _find_class_end_plus1(pattern: &Vec<i64>, start: i32) -> i32 {
    let plen: i32 = pattern.len() as i32;
    let mut j: i32 = (start + 1);
    if j >= plen {
        return 0;
    }
    if _is_bang(pattern[j as usize]) {
        j += 1;
    }
    if j < plen && _is_rbracket(pattern[j as usize]) {
        j += 1;
    }
    while j < plen {
        if _is_rbracket(pattern[j as usize]) {
            return (j + 1);
        }
        j += 1;
    }
    return 0;
}

pub fn _match_char_class(pattern: &Vec<i64>, start: i32, close_idx: i32, ch: i64) -> bool {
    let mut negated: bool = false;
    let mut j: i32 = (start + 1);
    if j < close_idx {
        negated = _is_bang(pattern[j as usize]);
        if negated {
            j += 1;
        }
    }
    let mut matched: bool = false;
    while j < close_idx {
        let c1: i64 = pattern[j as usize];
        if (j + 2) < close_idx && _is_dash(pattern[(j + 1) as usize]) {
            let c2: i64 = pattern[(j + 2) as usize];
            if ch >= c1 && ch <= c2 {
                matched = true;
            }
            j += 3;
            continue;
        }
        if ch == c1 {
            matched = true;
        }
        j += 1;
    }
    if negated {
        return !(matched);
    }
    return matched;
}

pub fn _fnmatch_kind(pb: i64) -> i32 {
    return match pb {
        42 => 1,
        63 => 2,
        91 => 3,
        _ => 0,
    };
}

pub fn _fnmatch_step_star(prev: &Vec<bool>, tlen: i32) -> Vec<bool> {
    let mut curr: Vec<bool> = vec![prev[0 as usize]];
    let mut tj: i32 = 1;
    while tj <= tlen {
        curr.push(prev[tj as usize] || curr[(tj - 1) as usize]);
        tj += 1;
    }
    return curr;
}

pub fn _fnmatch_step_any(prev: &Vec<bool>, tlen: i32) -> Vec<bool> {
    let mut curr: Vec<bool> = vec![false];
    let mut tj: i32 = 1;
    while tj <= tlen {
        curr.push(prev[(tj - 1) as usize]);
        tj += 1;
    }
    return curr;
}

pub fn _fnmatch_step_class(
    prev: &Vec<bool>,
    pattern: &Vec<i64>,
    pi: i32,
    close_idx: i32,
    text: &Vec<i64>,
    tlen: i32,
) -> Vec<bool> {
    let mut curr: Vec<bool> = vec![false];
    let mut tj: i32 = 1;
    while tj <= tlen {
        let pv: bool = prev[(tj - 1) as usize];
        let mut hit: bool = false;
        if pv {
            hit = _match_char_class(pattern, pi, close_idx, text[(tj - 1) as usize]);
        }
        curr.push(hit);
        tj += 1;
    }
    return curr;
}

pub fn _fnmatch_step_lit(prev: &Vec<bool>, pb: i64, text: &Vec<i64>, tlen: i32) -> Vec<bool> {
    let mut curr: Vec<bool> = vec![false];
    let mut tj: i32 = 1;
    while tj <= tlen {
        let pv: bool = prev[(tj - 1) as usize];
        let mut hit: bool = false;
        if pv {
            hit = text[(tj - 1) as usize] == pb;
        }
        curr.push(hit);
        tj += 1;
    }
    return curr;
}

pub fn _fnmatch_step(
    prev: &Vec<bool>,
    pb_kind: i32,
    pb: i64,
    pattern: &Vec<i64>,
    pi: i32,
    close_p1: i32,
    text: &Vec<i64>,
    tlen: i32,
) -> Vec<bool> {
    return match pb_kind {
        1 => _fnmatch_step_star(prev, tlen),
        2 => _fnmatch_step_any(prev, tlen),
        3 => _fnmatch_step_class(prev, pattern, pi, (close_p1 - 1), text, tlen),
        _ => _fnmatch_step_lit(prev, pb, text, tlen),
    };
}

pub fn fnmatch_bytes(pattern: &Vec<i64>, text: &Vec<i64>) -> bool {
    let plen: i32 = pattern.len() as i32;
    let tlen: i32 = text.len() as i32;
    let mut prev: Vec<bool> = vec![true];
    let mut ti: i32 = 0;
    while ti < tlen {
        prev.push(false);
        ti += 1;
    }
    let mut pi: i32 = 0;
    while pi < plen {
        let pb: i64 = pattern[pi as usize];
        let pb_kind: i32 = _fnmatch_kind(pb);
        let mut close_p1: i32 = 0;
        let mut eff_kind: i32 = pb_kind;
        if pb_kind == 3 {
            close_p1 = _find_class_end_plus1(pattern, pi);
            if close_p1 == 0 {
                eff_kind = 0;
            }
        }
        prev = _fnmatch_step(&prev, eff_kind, pb, pattern, pi, close_p1, text, tlen);
        let mut step: i32 = 1;
        if eff_kind == 3 {
            step = (close_p1 - pi);
        }
        pi += step;
    }
    return prev[tlen as usize];
}

pub fn _is_shlex_safe_punct(b: i64) -> bool {
    return match b {
        64 => true,
        37 => true,
        43 => true,
        61 => true,
        58 => true,
        44 => true,
        46 => true,
        47 => true,
        45 => true,
        _ => false,
    };
}

pub fn is_shlex_safe_byte(b: i64) -> bool {
    if is_ascii_ident_cont(b) {
        return true;
    }
    return _is_shlex_safe_punct(b);
}

pub fn shlex_needs_quote(bs: &Vec<i64>) -> bool {
    let n: i32 = bs.len() as i32;
    if n == 0 {
        return true;
    }
    let mut i: i32 = 0;
    while i < n {
        if !(is_shlex_safe_byte(bs[i as usize])) {
            return true;
        }
        i += 1;
    }
    return false;
}

pub fn shlex_quote_bytes(bs: &Vec<i64>) -> Vec<i64> {
    let n: i32 = bs.len() as i32;
    if n == 0 {
        return vec![39, 39];
    }
    let mut out: Vec<i64> = vec![];
    if !(shlex_needs_quote(bs)) {
        let mut i0: i32 = 0;
        while i0 < n {
            out.push(bs[i0 as usize]);
            i0 += 1;
        }
        return out;
    }
    out.push(39);
    let mut i: i32 = 0;
    while i < n {
        let ch: i64 = bs[i as usize];
        if _is_single_quote(ch) {
            out.push(39);
            out.push(34);
            out.push(39);
            out.push(34);
            out.push(39);
        } else {
            out.push(ch);
        }
        i += 1;
    }
    out.push(39);
    return out;
}

pub fn dedent_min_indent_bytes(bs: &Vec<i64>) -> i32 {
    let n: i32 = bs.len() as i32;
    let mut has_margin: bool = false;
    let mut m_start: i32 = 0;
    let mut m_len: i32 = 0;
    let mut i: i32 = 0;
    while i < n {
        let line_start: i32 = i;
        while i < n && _is_space_or_tab(bs[i as usize]) {
            i += 1;
        }
        let ind_len: i32 = (i - line_start);
        let mut is_blank: bool = true;
        if i < n {
            is_blank = _is_newline(bs[i as usize]);
        }
        while i < n && !(_is_newline(bs[i as usize])) {
            i += 1;
        }
        if i < n {
            i += 1;
        }
        if is_blank {
            continue;
        }
        if !(has_margin) {
            has_margin = true;
            m_start = line_start;
            m_len = ind_len;
        } else {
            let mut lim: i32 = m_len;
            if ind_len < lim {
                lim = ind_len;
            }
            let mut k: i32 = 0;
            while k < lim && bs[(m_start + k) as usize] == bs[(line_start + k) as usize] {
                k += 1;
            }
            m_len = k;
        }
    }
    if m_len > n {
        return n;
    } else {
        return m_len;
    }
}

pub fn capwords_bytes(bs: &Vec<i64>) -> Vec<i64> {
    let n: i32 = bs.len() as i32;
    let mut out: Vec<i64> = vec![];
    let mut i: i32 = 0;
    let mut wrote_word: bool = false;
    while i < n {
        while i < n && _is_ascii_ws(bs[i as usize]) {
            i += 1;
        }
        if i >= n {
            break;
        }
        if wrote_word {
            out.push(32);
        }
        out.push(_to_ascii_upper(bs[i as usize]));
        i += 1;
        while i < n && !(_is_ascii_ws(bs[i as usize])) {
            out.push(_to_ascii_lower(bs[i as usize]));
            i += 1;
        }
        wrote_word = true;
    }
    return out;
}

pub fn _bytes_eq(a: &Vec<i64>, b: &Vec<i64>) -> bool {
    if a.len() as i32 != b.len() as i32 {
        return false;
    }
    let mut i: i32 = 0;
    let n: i32 = a.len() as i32;
    while i < n {
        if a[i as usize] != b[i as usize] {
            return false;
        }
        i += 1;
    }
    return true;
}

pub fn _check_shlex_quoted_safe(bs: &Vec<i64>) -> bool {
    let q: Vec<i64> = shlex_quote_bytes(bs);
    let nq: i32 = q.len() as i32;
    if nq == 0 {
        return false;
    }
    if !(shlex_needs_quote(bs)) {
        return _bytes_eq(&q, bs);
    }
    return _is_single_quote(q[0 as usize]) && _is_single_quote(q[(nq - 1) as usize]);
}

pub fn check_fnmatch_star_qmark() -> bool {
    let c1: bool = fnmatch_bytes(&vec![42, 46, 112, 121], &vec![102, 111, 111, 46, 112, 121]);
    let c2: bool = !(fnmatch_bytes(&vec![42, 46, 112, 121], &vec![102, 111, 111, 46, 114, 115]));
    let c3: bool = fnmatch_bytes(&vec![97, 63, 99], &vec![97, 98, 99]);
    let c4: bool = !(fnmatch_bytes(&vec![97, 63, 99], &vec![97, 99]));
    let c5: bool = !(fnmatch_bytes(&vec![97, 63, 99], &vec![97, 98, 98, 99]));
    let c6: bool = fnmatch_bytes(&vec![42], &vec![]);
    return c1 && c2 && c3 && c4 && c5 && c6;
}

pub fn check_fnmatch_char_classes() -> bool {
    let c1: bool = fnmatch_bytes(&vec![91, 97, 45, 122, 93], &vec![109]);
    let c2: bool = !(fnmatch_bytes(&vec![91, 97, 45, 122, 93], &vec![53]));
    let c3: bool = fnmatch_bytes(&vec![91, 33, 48, 45, 57, 93], &vec![120]);
    let c4: bool = !(fnmatch_bytes(&vec![91, 33, 48, 45, 57, 93], &vec![55]));
    let c5: bool = fnmatch_bytes(&vec![91, 93, 93], &vec![93]);
    let c6: bool = fnmatch_bytes(&vec![91, 33, 93, 93], &vec![97]);
    let c7: bool = !(fnmatch_bytes(&vec![91, 33, 93, 93], &vec![93]));
    let c8: bool = fnmatch_bytes(&vec![91, 97], &vec![91, 97]);
    return c1 && c2 && c3 && c4 && c5 && c6 && c7 && c8;
}

pub fn check_shlex_needs_quote() -> bool {
    let c1: bool = shlex_needs_quote(&vec![]);
    let c2: bool = !(shlex_needs_quote(&vec![
        97, 98, 99, 95, 49, 50, 51, 47, 102, 111, 111, 46, 112, 121,
    ]));
    let c3: bool = shlex_needs_quote(&vec![97, 32, 98]);
    let c4: bool = shlex_needs_quote(&vec![97, 59, 98]);
    let c5: bool = !(shlex_needs_quote(&vec![64, 37, 43, 61, 58, 44, 46, 47, 45]));
    return c1 && c2 && c3 && c4 && c5;
}

pub fn check_shlex_quote_safety() -> bool {
    let c1: bool = _bytes_eq(&shlex_quote_bytes(&vec![]), &vec![39, 39]);
    let c2: bool = _bytes_eq(&shlex_quote_bytes(&vec![97, 98, 99]), &vec![97, 98, 99]);
    let c3: bool = _bytes_eq(
        &shlex_quote_bytes(&vec![97, 32, 98]),
        &vec![39, 97, 32, 98, 39],
    );
    let c4: bool = _bytes_eq(
        &shlex_quote_bytes(&vec![97, 39, 98]),
        &vec![39, 97, 39, 34, 39, 34, 39, 98, 39],
    );
    let c5: bool = _check_shlex_quoted_safe(&vec![]);
    let c6: bool = _check_shlex_quoted_safe(&vec![97, 32, 98]);
    let c7: bool = _check_shlex_quoted_safe(&vec![97, 39, 98]);
    return c1 && c2 && c3 && c4 && c5 && c6 && c7;
}

pub fn check_capwords_cases() -> bool {
    let c1: bool = _bytes_eq(
        &capwords_bytes(&vec![
            32, 32, 104, 101, 108, 108, 111, 32, 32, 32, 119, 79, 82, 76, 68, 9, 33,
        ]),
        &vec![72, 101, 108, 108, 111, 32, 87, 111, 114, 108, 100, 32, 33],
    );
    let c2: bool = _bytes_eq(&capwords_bytes(&vec![]), &vec![]);
    let c3: bool = _bytes_eq(&capwords_bytes(&vec![32, 32, 32, 9, 10, 32, 32]), &vec![]);
    let c4: bool = _bytes_eq(&capwords_bytes(&vec![97]), &vec![65]);
    return c1 && c2 && c3 && c4;
}

pub fn check_dedent_margin_cases() -> bool {
    let c1: bool = dedent_min_indent_bytes(&vec![
        32, 32, 97, 10, 32, 32, 32, 32, 98, 10, 32, 32, 10, 32, 32, 32, 99,
    ]) == 2;
    let c2: bool = dedent_min_indent_bytes(&vec![32, 9, 97, 10, 32, 32, 98]) == 1;
    let c3: bool = dedent_min_indent_bytes(&vec![32, 97, 10, 9, 98]) == 0;
    let c4: bool = dedent_min_indent_bytes(&vec![]) == 0;
    return c1 && c2 && c3 && c4;
}

pub fn lemma_fnmatch_star_qmark() -> bool {
    return check_fnmatch_star_qmark();
}

pub fn lemma_fnmatch_char_classes() -> bool {
    return check_fnmatch_char_classes();
}

pub fn lemma_shlex_needs_quote() -> bool {
    return check_shlex_needs_quote();
}

pub fn lemma_shlex_quote_safety() -> bool {
    return check_shlex_quote_safety();
}

pub fn lemma_capwords_bytes() -> bool {
    return check_capwords_cases();
}

pub fn lemma_dedent_margin() -> bool {
    return check_dedent_margin_cases();
}
