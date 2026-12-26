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
pub fn _is_slash(b: i64) -> bool {
    return match b {
        47 => true,
        _ => false,
    };
}

pub fn _is_dot(b: i64) -> bool {
    return match b {
        46 => true,
        _ => false,
    };
}

pub fn _is_dot_seg(bs: &Vec<i64>, start: i32, end_idx: i32) -> bool {
    let seg_len: i32 = (end_idx - start);
    return match seg_len {
        1 => _is_dot(bs[start as usize]),
        _ => false,
    };
}

pub fn _is_dotdot_seg(bs: &Vec<i64>, start: i32, end_idx: i32) -> bool {
    let seg_len: i32 = (end_idx - start);
    return match seg_len {
        2 => _is_dot(bs[start as usize]) && _is_dot(bs[(start + 1) as usize]),
        _ => false,
    };
}

pub fn path_sep_cost(has_trailing_slash: bool, b_len: i32) -> i32 {
    if b_len == 0 {
        return 0;
    }
    if has_trailing_slash {
        return 0;
    }
    return 1;
}

pub fn path_normalize(bs: &Vec<i64>) -> Vec<i64> {
    let n: i32 = bs.len() as i32;
    if n == 0 {
        return vec![46];
    }
    let is_abs: bool = _is_slash(bs[0 as usize]);
    let mut raw_starts: Vec<i32> = vec![];
    let mut raw_ends: Vec<i32> = vec![];
    let mut i: i32 = 0;
    while i < n {
        while i < n && _is_slash(bs[i as usize]) {
            i += 1;
        }
        if i >= n {
            break;
        }
        let start: i32 = i;
        while i < n && !(_is_slash(bs[i as usize])) {
            i += 1;
        }
        let seg_end: i32 = i;
        if !(_is_dot_seg(bs, start, seg_end)) {
            raw_starts.push(start);
            raw_ends.push(seg_end);
        }
    }
    let mut kept_rev: Vec<i32> = vec![];
    let mut skip: i32 = 0;
    let mut idx: i32 = raw_starts.len() as i32;
    while idx > 0 {
        idx -= 1;
        let rs: i32 = raw_starts[idx as usize];
        let re: i32 = raw_ends[idx as usize];
        if _is_dotdot_seg(bs, rs, re) {
            skip += 1;
        } else {
            if skip > 0 {
                skip -= 1;
            } else {
                kept_rev.push(idx);
            }
        }
    }
    let mut out: Vec<i64> = vec![];
    let mut wrote_any: bool = false;
    if is_abs {
        out.push(47);
    } else {
        let mut dd: i32 = 0;
        while dd < skip {
            if wrote_any {
                out.push(47);
            }
            out.push(46);
            out.push(46);
            wrote_any = true;
            dd += 1;
        }
    }
    let mut kr: i32 = kept_rev.len() as i32;
    while kr > 0 {
        kr -= 1;
        if wrote_any {
            out.push(47);
        }
        let sel: i32 = kept_rev[kr as usize];
        let mut k: i32 = raw_starts[sel as usize];
        let ke: i32 = raw_ends[sel as usize];
        while k < ke {
            out.push(bs[k as usize]);
            k += 1;
        }
        wrote_any = true;
    }
    if (out.len() as i32 as i32) == 0 {
        return vec![46];
    }
    return out;
}

pub fn path_join(a: &Vec<i64>, b: &Vec<i64>) -> Vec<i64> {
    let na: i32 = a.len() as i32;
    let nb: i32 = b.len() as i32;
    let mut out: Vec<i64> = vec![];
    if nb > 0 {
        if _is_slash(b[0 as usize]) {
            let mut j: i32 = 0;
            while j < nb {
                out.push(b[j as usize]);
                j += 1;
            }
            return out;
        }
    }
    if na == 0 {
        let mut j2: i32 = 0;
        while j2 < nb {
            out.push(b[j2 as usize]);
            j2 += 1;
        }
        return out;
    }
    if nb == 0 {
        let mut i0: i32 = 0;
        while i0 < na {
            out.push(a[i0 as usize]);
            i0 += 1;
        }
        return out;
    }
    let mut end_a: i32 = na;
    while end_a > 1 && _is_slash(a[(end_a - 1) as usize]) {
        end_a -= 1;
    }
    let mut i: i32 = 0;
    while i < end_a {
        out.push(a[i as usize]);
        i += 1;
    }
    if !(_is_slash(out[((out.len() as i32 as i32) - 1) as usize])) {
        out.push(47);
    }
    let mut j3: i32 = 0;
    while j3 < nb {
        out.push(b[j3 as usize]);
        j3 += 1;
    }
    return out;
}

pub fn path_parent(bs: &Vec<i64>) -> Vec<i64> {
    let n: i32 = bs.len() as i32;
    if n == 0 {
        return vec![46];
    }
    let mut end_idx: i32 = n;
    while end_idx > 1 && _is_slash(bs[(end_idx - 1) as usize]) {
        end_idx -= 1;
    }
    if end_idx == 1 {
        if _is_slash(bs[0 as usize]) {
            return vec![47];
        }
        return vec![46];
    }
    let mut found_slash: bool = false;
    let mut last_slash: i32 = 0;
    let mut i: i32 = 0;
    while i < end_idx {
        if _is_slash(bs[i as usize]) {
            found_slash = true;
            last_slash = i;
        }
        i += 1;
    }
    if !(found_slash) {
        return vec![46];
    }
    let mut p_end: i32 = last_slash;
    while p_end > 1 && _is_slash(bs[(p_end - 1) as usize]) {
        p_end -= 1;
    }
    if p_end == 0 {
        return vec![47];
    }
    let mut out: Vec<i64> = vec![];
    let mut k: i32 = 0;
    while k < p_end {
        out.push(bs[k as usize]);
        k += 1;
    }
    return out;
}

pub fn path_basename(bs: &Vec<i64>) -> Vec<i64> {
    let n: i32 = bs.len() as i32;
    let mut end_idx: i32 = n;
    while end_idx > 0 && _is_slash(bs[(end_idx - 1) as usize]) {
        end_idx -= 1;
    }
    let mut out: Vec<i64> = vec![];
    if end_idx == 0 {
        return out;
    }
    let mut found_slash: bool = false;
    let mut last_slash: i32 = 0;
    let mut i: i32 = 0;
    while i < end_idx {
        if _is_slash(bs[i as usize]) {
            found_slash = true;
            last_slash = i;
        }
        i += 1;
    }
    let mut start: i32 = 0;
    if found_slash {
        start = (last_slash + 1);
    }
    let mut k: i32 = start;
    while k < end_idx {
        out.push(bs[k as usize]);
        k += 1;
    }
    return out;
}

pub fn _find_class_end_plus1(pattern: &Vec<i64>, start: i32) -> i32 {
    let plen: i32 = pattern.len() as i32;
    let mut j: i32 = (start + 1);
    if j >= plen {
        return 0;
    }
    let p_bang: i64 = pattern[j as usize];
    let skip_bang: i32 = match p_bang {
        33 => 1,
        _ => 0,
    };
    j += skip_bang;
    if j < plen {
        let p_close: i64 = pattern[j as usize];
        let skip_close: i32 = match p_close {
            93 => 1,
            _ => 0,
        };
        j += skip_close;
    }
    while j < plen {
        let p_cur: i64 = pattern[j as usize];
        if p_cur == (93 as i64) {
            return (j + 1);
        } else {
            j += 1;
        }
    }
    return 0;
}

pub fn _match_char_class(pattern: &Vec<i64>, start: i32, close_idx: i32, ch: i64) -> bool {
    let mut negated: bool = false;
    let mut j: i32 = (start + 1);
    if j < close_idx {
        let p_neg: i64 = pattern[j as usize];
        negated = match p_neg {
            33 => true,
            _ => false,
        };
        if negated {
            j += 1;
        }
    }
    let mut matched: bool = false;
    while j < close_idx {
        let c1: i64 = pattern[j as usize];
        if (j + 2) < close_idx {
            let p_dash: i64 = pattern[(j + 1) as usize];
            let is_range: bool = match p_dash {
                45 => true,
                _ => false,
            };
            if is_range {
                let c2: i64 = pattern[(j + 2) as usize];
                if ch >= c1 && ch <= c2 {
                    matched = true;
                }
                j = (j + 3);
            } else {
                if ch == c1 {
                    matched = true;
                }
                j = (j + 1);
            }
        } else {
            if ch == c1 {
                matched = true;
            }
            j += 1;
        }
    }
    if negated {
        return !(matched);
    }
    return matched;
}

pub fn glob_match(pattern: &Vec<i64>, text: &Vec<i64>) -> bool {
    let plen: i32 = pattern.len() as i32;
    let tlen: i32 = text.len() as i32;
    let eq_b = |a, b| a == b;
    let mut prev: Vec<bool> = vec![true];
    let mut ti: i32 = 0;
    while ti < tlen {
        prev.push(false);
        ti += 1;
    }
    let mut pi: i32 = 0;
    while pi < plen {
        let pb: i64 = pattern[pi as usize];
        let mut curr: Vec<bool> = vec![];
        let pb_kind: i32 = match pb {
            42 => 1,
            63 => 2,
            91 => 3,
            _ => 0,
        };
        if pb_kind == 1 {
            let p0: bool = prev[0 as usize];
            curr.push(p0);
            let mut tj: i32 = 1;
            while tj <= tlen {
                let pv: bool = prev[tj as usize];
                let cv: bool = curr[(tj - 1) as usize];
                if pv {
                    curr.push(true);
                } else {
                    curr.push(cv);
                }
                tj += 1;
            }
            pi += 1;
        } else {
            if pb_kind == 2 {
                curr.push(false);
                let mut tj2: i32 = 1;
                while tj2 <= tlen {
                    let pv2: bool = prev[(tj2 - 1) as usize];
                    curr.push(pv2);
                    tj2 += 1;
                }
                pi += 1;
            } else {
                let close_p1: i32 = match pb_kind {
                    3 => _find_class_end_plus1(pattern, pi),
                    _ => 0,
                };
                if close_p1 > 0 {
                    let close_idx: i32 = (close_p1 - 1);
                    curr.push(false);
                    let mut tj3: i32 = 1;
                    while tj3 <= tlen {
                        let pv3: bool = prev[(tj3 - 1) as usize];
                        if pv3 {
                            curr.push(_match_char_class(
                                pattern,
                                pi,
                                close_idx,
                                text[(tj3 - 1) as usize],
                            ));
                        } else {
                            curr.push(false);
                        }
                        tj3 += 1;
                    }
                    pi = close_p1;
                } else {
                    curr.push(false);
                    let mut tj4: i32 = 1;
                    while tj4 <= tlen {
                        let pv4: bool = prev[(tj4 - 1) as usize];
                        if pv4 {
                            curr.push(eq_b(text[(tj4 - 1) as usize], pb));
                        } else {
                            curr.push(false);
                        }
                        tj4 += 1;
                    }
                    pi += 1;
                }
            }
        }
        prev = curr;
    }
    return prev[tlen as usize];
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

pub fn check_path_normalize_cases() -> bool {
    let c1: bool = _bytes_eq(
        &path_normalize(&vec![97, 47, 47, 98, 47, 46, 47, 99, 47, 46, 46, 47, 100]),
        &vec![97, 47, 98, 47, 100],
    );
    let c2: bool = _bytes_eq(
        &path_normalize(&vec![47, 97, 47, 47, 98, 47, 46, 46, 47, 99]),
        &vec![47, 97, 47, 99],
    );
    let c3: bool = _bytes_eq(&path_normalize(&vec![47, 46, 46]), &vec![47]);
    let c4: bool = _bytes_eq(&path_normalize(&vec![97, 47, 46, 46]), &vec![46]);
    let c5: bool = _bytes_eq(
        &path_normalize(&vec![97, 47, 46, 46, 47, 46, 46, 47, 98]),
        &vec![46, 46, 47, 98],
    );
    let c6: bool = _bytes_eq(&path_normalize(&vec![]), &vec![46]);
    if !(c1) || !(c2) || !(c3) {
        return false;
    }
    if !(c4) || !(c5) || !(c6) {
        return false;
    }
    return true;
}

pub fn check_path_join_cases() -> bool {
    let c1: bool = _bytes_eq(&path_join(&vec![97], &vec![98]), &vec![97, 47, 98]);
    let c2: bool = _bytes_eq(&path_join(&vec![97, 47], &vec![98]), &vec![97, 47, 98]);
    let c3: bool = _bytes_eq(&path_join(&vec![47, 97], &vec![47, 98]), &vec![47, 98]);
    let c4: bool = _bytes_eq(&path_join(&vec![47], &vec![97]), &vec![47, 97]);
    let c5: bool = _bytes_eq(&path_join(&vec![], &vec![98]), &vec![98]);
    if !(c1) || !(c2) || !(c3) {
        return false;
    }
    if !(c4) || !(c5) {
        return false;
    }
    return true;
}

pub fn check_path_parent_basename_cases() -> bool {
    let c1: bool = _bytes_eq(&path_parent(&vec![47, 97, 47, 98]), &vec![47, 97]);
    let c2: bool = _bytes_eq(&path_parent(&vec![47, 97]), &vec![47]);
    let c3: bool = _bytes_eq(&path_parent(&vec![97, 47, 98]), &vec![97]);
    let c4: bool = _bytes_eq(&path_parent(&vec![97]), &vec![46]);
    let c5: bool = _bytes_eq(&path_basename(&vec![47, 97, 47, 98, 47]), &vec![98]);
    let c6: bool = _bytes_eq(&path_basename(&vec![47]), &vec![]);
    let c7: bool = _bytes_eq(&path_basename(&vec![97]), &vec![97]);
    if !(c1) || !(c2) || !(c3) || !(c4) {
        return false;
    }
    if !(c5) || !(c6) || !(c7) {
        return false;
    }
    return true;
}

pub fn check_glob_match_cases() -> bool {
    let c1: bool = glob_match(&vec![42, 46, 112, 121], &vec![102, 111, 111, 46, 112, 121]);
    let c2: bool = !(glob_match(&vec![42, 46, 112, 121], &vec![102, 111, 111, 46, 114, 115]));
    let c3: bool = glob_match(
        &vec![116, 101, 115, 116, 95, 63, 46, 112, 121],
        &vec![116, 101, 115, 116, 95, 49, 46, 112, 121],
    );
    let c4: bool = !(glob_match(
        &vec![116, 101, 115, 116, 95, 63, 46, 112, 121],
        &vec![116, 101, 115, 116, 95, 49, 50, 46, 112, 121],
    ));
    let c5: bool = glob_match(
        &vec![91, 97, 45, 99, 93, 42, 46, 116, 120, 116],
        &vec![98, 97, 114, 46, 116, 120, 116],
    );
    let c6: bool = !(glob_match(
        &vec![91, 97, 45, 99, 93, 42, 46, 116, 120, 116],
        &vec![100, 111, 103, 46, 116, 120, 116],
    ));
    let c7: bool = glob_match(&vec![91, 33, 97, 93, 98], &vec![99, 98]);
    let c8: bool = !(glob_match(&vec![91, 33, 97, 93, 98], &vec![97, 98]));
    if !(c1) || !(c2) || !(c3) || !(c4) {
        return false;
    }
    if !(c5) || !(c6) || !(c7) || !(c8) {
        return false;
    }
    return true;
}

pub fn lemma_path_normalize() -> bool {
    return check_path_normalize_cases();
}

pub fn lemma_path_join() -> bool {
    return check_path_join_cases();
}

pub fn lemma_path_parent_basename() -> bool {
    return check_path_parent_basename_cases();
}

pub fn lemma_glob_match() -> bool {
    return check_glob_match_cases();
}
