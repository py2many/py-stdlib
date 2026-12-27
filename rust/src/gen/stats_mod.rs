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
pub type SampleCount = i32;
pub fn sum_i64(xs: &Vec<i64>) -> i64 {
    let mut total: i64 = 0;
    for v in xs {
        total += *v;
    }
    return total;
}

pub fn mean_i64_floor(xs: &Vec<i64>) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    let mut n: i64 = zero;
    let mut s: i64 = zero;
    for v in xs {
        s += *v;
        n += one;
    }
    if n == zero {
        return zero;
    }
    let q: i64 = (s / n);
    let r: i64 = (s - (q * n));
    if r < zero {
        return (q - one);
    }
    return q;
}

pub fn _take_i64(xs: &Vec<i64>, n: i32) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    let mut i: i32 = 0;
    while i < n && i < xs.len() as i32 {
        out.push(xs[i as usize]);
        i += 1;
    }
    return out;
}

pub fn _drop_i64(xs: &Vec<i64>, n: i32) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    let mut i: i32 = n;
    while i < (xs.len() as i32 as i32) {
        out.push(xs[i as usize]);
        i += 1;
    }
    return out;
}

pub fn _merge_i64(left: &Vec<i64>, right: &Vec<i64>) -> Vec<i64> {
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

pub fn sorted_i64(xs: &Vec<i64>) -> Vec<i64> {
    if (xs.len() as i32 as i32) <= 1 {
        return xs.to_vec();
    }
    let mid: i32 = ((xs.len() as i32 as i32) / 2);
    let left: Vec<i64> = sorted_i64(&_take_i64(xs, mid));
    let right: Vec<i64> = sorted_i64(&_drop_i64(xs, mid));
    return _merge_i64(&left, &right);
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

pub fn median_i64_x2(xs: &Vec<i64>) -> i64 {
    let zero: i64 = 0;
    let n: i32 = xs.len() as i32;
    if n == 0 {
        return zero;
    }
    let s: Vec<i64> = sorted_i64(xs);
    let mid: i32 = (n / 2);
    if (n % 2) == 1 {
        let v: i64 = s[mid as usize];
        return (v + v);
    }
    let lo: i64 = s[(mid - 1) as usize];
    let hi: i64 = s[mid as usize];
    return (lo + hi);
}

pub fn mode_index_i64(xs: &Vec<i64>) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    let n: i32 = xs.len() as i32;
    if n == 0 {
        return (zero - one);
    }
    let mut best_idx: i64 = zero;
    let mut cur_idx: i64 = zero;
    let mut best_count: i32 = 0;
    let mut i: i32 = 0;
    while i < n {
        let val: i64 = xs[i as usize];
        let mut first_seen: bool = true;
        let mut p: i32 = 0;
        while p < i {
            if xs[p as usize] == val {
                first_seen = false;
            }
            p += 1;
        }
        if first_seen {
            let mut cnt: i32 = 0;
            let mut j: i32 = i;
            while j < n {
                if xs[j as usize] == val {
                    cnt += 1;
                }
                j += 1;
            }
            if cnt > best_count {
                best_count = cnt;
                best_idx = cur_idx;
            }
        }
        i += 1;
        cur_idx += one;
    }
    return best_idx;
}

pub fn mean_f64(xs: &Vec<f64>) -> f64 {
    let n: i32 = xs.len() as i32;
    if n == 0 {
        return 0.0;
    }
    let mut total: f64 = 0.0;
    let mut i: i32 = 0;
    while i < n {
        let v: f64 = xs[i as usize];
        total += v;
        i += 1;
    }
    return (total / n as f64);
}

pub fn variance_f64(xs: &Vec<f64>, ddof: i32) -> f64 {
    let n: i32 = xs.len() as i32;
    let denom: i32 = (n - ddof);
    if denom <= 0 {
        return 0.0;
    }
    let m: f64 = mean_f64(xs);
    let mut acc: f64 = 0.0;
    let mut i: i32 = 0;
    while i < n {
        let v: f64 = xs[i as usize];
        let d: f64 = (v - m);
        acc += (d * d);
        i += 1;
    }
    return (acc / denom as f64);
}

pub fn _take_f64(xs: &Vec<f64>, n: i32) -> Vec<f64> {
    let mut out: Vec<f64> = vec![];
    let mut i: i32 = 0;
    while i < n && i < xs.len() as i32 {
        out.push(xs[i as usize]);
        i += 1;
    }
    return out;
}

pub fn _drop_f64(xs: &Vec<f64>, n: i32) -> Vec<f64> {
    let mut out: Vec<f64> = vec![];
    let mut i: i32 = n;
    while i < (xs.len() as i32 as i32) {
        out.push(xs[i as usize]);
        i += 1;
    }
    return out;
}

pub fn _merge_f64(left: &Vec<f64>, right: &Vec<f64>) -> Vec<f64> {
    let mut out: Vec<f64> = vec![];
    let mut i: i32 = 0;
    let mut j: i32 = 0;
    while i < left.len() as i32 && j < right.len() as i32 {
        let lv: f64 = left[i as usize];
        let rv: f64 = right[j as usize];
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

pub fn sorted_f64(xs: &Vec<f64>) -> Vec<f64> {
    if (xs.len() as i32 as i32) <= 1 {
        return xs.to_vec();
    }
    let mid: i32 = ((xs.len() as i32 as i32) / 2);
    let left: Vec<f64> = sorted_f64(&_take_f64(xs, mid));
    let right: Vec<f64> = sorted_f64(&_drop_f64(xs, mid));
    return _merge_f64(&left, &right);
}

pub fn median_f64(xs: &Vec<f64>) -> f64 {
    let n: i32 = xs.len() as i32;
    if n == 0 {
        return 0.0;
    }
    let s: Vec<f64> = sorted_f64(xs);
    let mid: i32 = (n / 2);
    if (n % 2) == 1 {
        let v: f64 = s[mid as usize];
        return v;
    }
    let a: f64 = s[(mid - 1) as usize];
    let b: f64 = s[mid as usize];
    let two: f64 = 2.0;
    return ((a + b) / two);
}

pub fn sum_and_mean_bounds() -> bool {
    return sum_i64(&vec![]) == 0
        && sum_i64(&vec![2, 4, 6, 8]) == 20
        && mean_i64_floor(&vec![2, 4, 6, 8]) == 5
        && (mean_i64_floor(&vec![2, 4, 6, 8]) * 4) <= sum_i64(&vec![2, 4, 6, 8])
        && sum_i64(&vec![2, 4, 6, 8]) <= ((mean_i64_floor(&vec![2, 4, 6, 8]) + 1) * 4)
        && mean_i64_floor(&vec![1, 2, 4]) == 2
        && (mean_i64_floor(&vec![1, 2, 4]) * 3) <= sum_i64(&vec![1, 2, 4])
        && sum_i64(&vec![1, 2, 4]) <= ((mean_i64_floor(&vec![1, 2, 4]) + 1) * 3)
        && mean_i64_floor(&vec![(0 - 5), (0 - 2), 1]) == (0 - 2)
        && (mean_i64_floor(&vec![(0 - 5), (0 - 2), 1]) * 3) <= sum_i64(&vec![(0 - 5), (0 - 2), 1])
        && sum_i64(&vec![(0 - 5), (0 - 2), 1])
            <= ((mean_i64_floor(&vec![(0 - 5), (0 - 2), 1]) + 1) * 3);
}

pub fn sorted_i64_verified() -> bool {
    return sorted_i64(&vec![9, (0 - 3), 4, 4, 1, 0, (0 - 7)])
        == vec![(0 - 7), (0 - 3), 0, 1, 4, 4, 9]
        && is_sorted_i64(&sorted_i64(&vec![9, (0 - 3), 4, 4, 1, 0, (0 - 7)]));
}

pub fn median_i64_x2_cases() -> bool {
    return median_i64_x2(&vec![7]) == 14
        && median_i64_x2(&vec![9, 1, 5]) == 10
        && median_i64_x2(&vec![1, 2, 3, 4]) == 5
        && median_i64_x2(&vec![10, (0 - 2), 4, 0]) == 4
        && median_i64_x2(&vec![(0 - 5), (0 - 1), (0 - 3)]) == (0 - 6);
}

pub fn mode_index_cases() -> bool {
    return mode_index_i64(&vec![]) == (0 - 1)
        && mode_index_i64(&vec![42]) == 0
        && mode_index_i64(&vec![1, 2, 2, 3, 3, 3]) == 3
        && mode_index_i64(&vec![5, 1, 1, 5, 2]) == 0
        && mode_index_i64(&vec![3, 1, 2, 2, 1]) == 1
        && mode_index_i64(&vec![(0 - 1), 2, (0 - 1), 3]) == 0;
}
