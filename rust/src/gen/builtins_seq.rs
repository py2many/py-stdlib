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

pub type NonNeg = i32;
pub type PosStep = i32;
pub fn range_len(start: i64, stop: i64, step: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    let mut dir_tag: i64 = 0;
    if step > zero {
        dir_tag = 1;
    } else {
        if step < zero {
            dir_tag = 2;
        }
    }
    return match dir_tag {
        1 => {
            if start < stop {
                ((((stop - start) - one) / step) + one)
            } else {
                zero
            }
        }
        2 => {
            if start > stop {
                ((((start - stop) - one) / -(step)) + one)
            } else {
                zero
            }
        }
        _ => zero,
    };
}

pub fn range_at(start: i64, step: i64, idx: i64) -> i64 {
    let r: i64 = (start + (idx * step));
    return r;
}

pub fn slice_clamp_start(length: i64, start: i64, step: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    let neg1: i64 = (zero - one);
    let step_dir: i32 = if step >= zero { 0 } else { 1 };
    let mut s: i64 = start;
    if s < zero {
        s += length;
    }
    return match step_dir {
        0 => {
            if s < zero {
                zero
            } else {
                if s > length {
                    length
                } else {
                    s
                }
            }
        }
        _ => {
            if s < neg1 {
                neg1
            } else {
                if s >= length {
                    (length - one)
                } else {
                    s
                }
            }
        }
    };
}

pub fn slice_clamp_stop(length: i64, stop: i64, step: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    let neg1: i64 = (zero - one);
    let step_dir: i32 = if step >= zero { 0 } else { 1 };
    let mut e: i64 = stop;
    if e < zero {
        e += length;
    }
    return match step_dir {
        0 => {
            if e < zero {
                zero
            } else {
                if e > length {
                    length
                } else {
                    e
                }
            }
        }
        _ => {
            if e < neg1 {
                neg1
            } else {
                if e >= length {
                    (length - one)
                } else {
                    e
                }
            }
        }
    };
}

pub fn slice_len(length: i64, start: i64, stop: i64, step: i64) -> i64 {
    let zero: i64 = 0;
    if step == zero {
        return zero;
    }
    let cs: i64 = slice_clamp_start(length, start, step);
    let ce: i64 = slice_clamp_stop(length, stop, step);
    let r: i64 = range_len(cs, ce, step);
    return r;
}

pub fn merge_i64(left: &Vec<i64>, right: &Vec<i64>) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    let mut i: i32 = 0;
    let mut j: i32 = 0;
    while i < left.len() as i32 && j < right.len() as i32 {
        let lv: i64 = left[i as usize];
        let rv: i64 = right[j as usize];
        if lv <= rv {
            out.push(lv);
            i += 1;
        } else {
            out.push(rv);
            j += 1;
        }
    }
    while i < (left.len() as i32 as i32) {
        out.push(left[i as usize]);
        i += 1;
    }
    while j < (right.len() as i32 as i32) {
        out.push(right[j as usize]);
        j += 1;
    }
    return out;
}

pub fn take_i64(xs: &Vec<i64>, n: i32) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    let mut i: i32 = 0;
    while i < n && i < xs.len() as i32 {
        out.push(xs[i as usize]);
        i += 1;
    }
    return out;
}

pub fn drop_i64(xs: &Vec<i64>, n: i32) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    let mut i: i32 = n;
    while i < (xs.len() as i32 as i32) {
        out.push(xs[i as usize]);
        i += 1;
    }
    return out;
}

pub fn mergesort_i64(xs: &Vec<i64>) -> Vec<i64> {
    if (xs.len() as i32 as i32) <= 1 {
        return xs.to_vec();
    }
    let mid: i32 = ((xs.len() as i32 as i32) / 2);
    let left: Vec<i64> = mergesort_i64(&take_i64(xs, mid));
    let right: Vec<i64> = mergesort_i64(&drop_i64(xs, mid));
    return merge_i64(&left, &right);
}

pub fn is_sorted_i64(xs: &Vec<i64>) -> bool {
    if (xs.len() as i32 as i32) <= 1 {
        return true;
    }
    let mut i: i32 = 0;
    while (i + 1) < (xs.len() as i32 as i32) {
        let a: i64 = xs[i as usize];
        let b: i64 = xs[(i + 1) as usize];
        if a > b {
            return false;
        }
        i += 1;
    }
    return true;
}

pub fn reverse_i64(xs: &Vec<i64>) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    let mut i: i32 = xs.len() as i32;
    while i > 0 {
        i -= 1;
        out.push(xs[i as usize]);
    }
    return out;
}

pub fn all_bool(xs: &Vec<bool>) -> bool {
    let mut i: i32 = 0;
    while i < (xs.len() as i32 as i32) {
        let flag: bool = xs[i as usize];
        if !(flag) {
            return false;
        }
        i += 1;
    }
    return true;
}

pub fn any_bool(xs: &Vec<bool>) -> bool {
    let mut i: i32 = 0;
    while i < (xs.len() as i32 as i32) {
        let flag: bool = xs[i as usize];
        if flag {
            return true;
        }
        i += 1;
    }
    return false;
}

pub fn map_add_i64(xs: &Vec<i64>, delta: i64) -> Vec<i64> {
    let add_fn = |v, d| (v + d);
    let mut out: Vec<i64> = vec![];
    let mut i: i32 = 0;
    while i < (xs.len() as i32 as i32) {
        let v: i64 = xs[i as usize];
        out.push(add_fn(v, delta));
        i += 1;
    }
    return out;
}

pub fn filter_gt_i64(xs: &Vec<i64>, threshold: i64) -> Vec<i64> {
    let pred = |v, t| v > t;
    let mut out: Vec<i64> = vec![];
    let mut i: i32 = 0;
    while i < (xs.len() as i32 as i32) {
        let v: i64 = xs[i as usize];
        if pred(v, threshold) {
            out.push(v);
        }
        i += 1;
    }
    return out;
}

pub fn range_len_cases() -> bool {
    return range_len(0, 10, 2) == 5
        && range_len(0, 10, 3) == 4
        && range_len(10, 0, (0 - 3)) == 4
        && range_len(10, 0, 1) == 0
        && range_len(0, 10, (0 - 1)) == 0
        && range_at(2, 3, 4) == 14;
}

pub fn slice_clamp_bounds() -> bool {
    return slice_clamp_start(10, (0 - 3), 1) == 7
        && slice_clamp_stop(10, 20, 1) == 10
        && slice_clamp_start(10, (0 - 20), 1) == 0
        && slice_clamp_start(10, 20, (0 - 1)) == 9
        && slice_clamp_stop(10, (0 - 20), (0 - 1)) == (0 - 1)
        && slice_len(10, 1, 8, 2) == 4;
}

pub fn mergesort_verified() -> bool {
    return mergesort_i64(&vec![5, (0 - 2), 9, 1, 5, 0, (0 - 7), 3])
        == vec![(0 - 7), (0 - 2), 0, 1, 3, 5, 5, 9]
        && is_sorted_i64(&mergesort_i64(&vec![5, (0 - 2), 9, 1, 5, 0, (0 - 7), 3]));
}

pub fn reverse_involution() -> bool {
    return reverse_i64(&reverse_i64(&vec![1, 2, 3, 4, 5])) == vec![1, 2, 3, 4, 5]
        && reverse_i64(&vec![1, 2, 3]) == vec![3, 2, 1];
}

pub fn all_any_laws() -> bool {
    return all_bool(&vec![])
        && !(any_bool(&vec![]))
        && all_bool(&vec![true, true])
        && !(all_bool(&vec![true, false]))
        && any_bool(&vec![false, true])
        && !(any_bool(&vec![false, false]));
}

pub fn map_filter_laws() -> bool {
    return map_add_i64(&vec![1, 2, 3], 10) == vec![11, 12, 13]
        && filter_gt_i64(&vec![1, 5, 2, 8, 3], 3) == vec![5, 8];
}
