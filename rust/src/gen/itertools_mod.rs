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

pub type PosStep = i32;
pub type NonNeg = i32;
pub fn chain_i64(a: &Vec<i32>, b: &Vec<i32>) -> Vec<i32> {
    let mut out: Vec<i32> = vec![];
    let mut i: i32 = 0;
    while i < (a.len() as i32 as i32) {
        out.push(a[i as usize]);
        i += 1;
    }
    let mut j: i32 = 0;
    while j < (b.len() as i32 as i32) {
        out.push(b[j as usize]);
        j += 1;
    }
    return out;
}

pub fn islice_len(n: i32, start: i32, stop: i32, step: i32) -> i32 {
    let mut end: i32 = stop;
    if end > n {
        end = n;
    }
    if start >= end {
        return 0;
    }
    let span: i32 = (end - start);
    return (((span + step) - 1) / step);
}

pub fn islice_i64(items: &Vec<i32>, start: i32, stop: i32, step: i32) -> Vec<i32> {
    let mut out: Vec<i32> = vec![];
    if step <= 0 {
        return out;
    }
    let mut end: i32 = stop;
    if end > items.len() as i32 {
        end = items.len() as i32;
    }
    let mut idx: i32 = start;
    while idx < end {
        out.push(items[idx as usize]);
        idx += step;
    }
    return out;
}

pub fn product_count(sizes: &Vec<i32>) -> i32 {
    if (sizes.len() as i32 as i32) == 0 {
        return 1;
    }
    let mut total: i32 = 1;
    let mut i: i32 = 0;
    while i < (sizes.len() as i32 as i32) {
        let sz: i32 = sizes[i as usize];
        total *= sz;
        i += 1;
    }
    return total;
}

pub fn product_coords_i64(sizes: &Vec<i32>, idx: i32) -> Vec<i32> {
    let k: i32 = sizes.len() as i32;
    let mut rev: Vec<i32> = vec![];
    let mut rem: i32 = idx;
    let mut i: i32 = k;
    while i > 0 {
        i -= 1;
        let sz: i32 = sizes[i as usize];
        let digit: i32 = match sz {
            0 => 0,
            _ => (rem % sz),
        };
        rem = match sz {
            0 => rem,
            _ => (rem / sz),
        };
        rev.push(digit);
    }
    let mut out: Vec<i32> = vec![];
    let mut j: i32 = rev.len() as i32;
    while j > 0 {
        j -= 1;
        out.push(rev[j as usize]);
    }
    return out;
}

pub fn permutations_count(n: i32, r: i32) -> i32 {
    if r > n {
        return 0;
    }
    let mut total: i32 = 1;
    let mut i: i32 = 0;
    while i < r {
        total *= (n - i);
        i += 1;
    }
    return total;
}

pub fn combinations_count(n: i32, r: i32) -> i32 {
    if r > n {
        return 0;
    }
    if r == 0 || r == n {
        return 1;
    }
    let mut num: i32 = 1;
    let mut den: i32 = 1;
    let mut i: i32 = 0;
    while i < r {
        num *= (n - i);
        den *= (i + 1);
        i += 1;
    }
    return (num / den);
}

pub fn list_has_i64(items: &Vec<i32>, target: i32) -> bool {
    let mut i: i32 = 0;
    while i < (items.len() as i32 as i32) {
        if items[i as usize] == target {
            return true;
        }
        i += 1;
    }
    return false;
}

pub fn replace_at_i64(items: &Vec<i32>, idx: i32, val: i32) -> Vec<i32> {
    let mut out: Vec<i32> = vec![];
    let mut i: i32 = 0;
    while i < (items.len() as i32 as i32) {
        if i == idx {
            out.push(val);
        } else {
            out.push(items[i as usize]);
        }
        i += 1;
    }
    return out;
}

pub fn combinations_next_i64(indices: &Vec<i32>, n: i32, r: i32) -> Vec<i32> {
    if r == 0 || r > n || indices.len() as i32 != r {
        return vec![] as Vec<i32>;
    }
    let mut pos: i32 = r;
    let mut found: bool = false;
    while pos > 0 && !(found) {
        pos -= 1;
        if indices[pos as usize] != ((pos + n) - r) {
            found = true;
        }
    }
    if !(found) {
        return vec![] as Vec<i32>;
    }
    let val_at_pos: i32 = indices[pos as usize];
    let base: i32 = (val_at_pos + 1);
    let mut out: Vec<i32> = vec![];
    let mut i: i32 = 0;
    while i < pos {
        out.push(indices[i as usize]);
        i += 1;
    }
    let mut j: i32 = pos;
    while j < r {
        out.push((base + (j - pos)));
        j += 1;
    }
    return out;
}

pub fn combinations_i64(n: i32, r: i32) -> Vec<i32> {
    let mut out: Vec<i32> = vec![];
    if r > n || r == 0 {
        return out;
    }
    let mut cur: Vec<i32> = vec![];
    let mut i: i32 = 0;
    while i < r {
        cur.push(i);
        i += 1;
    }
    let total: i32 = combinations_count(n, r);
    let mut step: i32 = 0;
    while step < total {
        let mut j: i32 = 0;
        while j < r {
            out.push(cur[j as usize]);
            j += 1;
        }
        cur = combinations_next_i64(&cur, n, r);
        step += 1;
    }
    return out;
}

pub fn permutations_next_i64(indices: &Vec<i32>, n: i32, r: i32) -> Vec<i32> {
    if r == 0 || r > n || indices.len() as i32 != r {
        return vec![] as Vec<i32>;
    }
    let mut pos: i32 = r;
    let mut found_pos: bool = false;
    let mut next_val: i32 = 0;
    while pos > 0 && !(found_pos) {
        pos -= 1;
        let mut used_prefix: Vec<i32> = vec![];
        let mut p: i32 = 0;
        while p < pos {
            used_prefix.push(indices[p as usize]);
            p += 1;
        }
        let prev_at_pos: i32 = indices[pos as usize];
        let mut cand: i32 = (prev_at_pos + 1);
        while cand < n && !(found_pos) {
            if !(list_has_i64(&used_prefix, cand)) {
                next_val = cand;
                found_pos = true;
            }
            cand += 1;
        }
    }
    if !(found_pos) {
        return vec![] as Vec<i32>;
    }
    let mut out: Vec<i32> = vec![];
    let mut i: i32 = 0;
    while i < pos {
        out.push(indices[i as usize]);
        i += 1;
    }
    out.push(next_val);
    while (out.len() as i32 as i32) < r {
        let mut c: i32 = 0;
        let mut picked: bool = false;
        while c < n && !(picked) {
            if !(list_has_i64(&out, c)) {
                out.push(c);
                picked = true;
            }
            c += 1;
        }
    }
    return out;
}

pub fn permutations_i64(n: i32, r: i32) -> Vec<i32> {
    let mut out: Vec<i32> = vec![];
    if r > n || r == 0 {
        return out;
    }
    let mut cur: Vec<i32> = vec![];
    let mut i: i32 = 0;
    while i < r {
        cur.push(i);
        i += 1;
    }
    let total: i32 = permutations_count(n, r);
    let mut step: i32 = 0;
    while step < total {
        let mut j: i32 = 0;
        while j < r {
            out.push(cur[j as usize]);
            j += 1;
        }
        cur = permutations_next_i64(&cur, n, r);
        step += 1;
    }
    return out;
}

pub fn groupby_runs_i64(keys: &Vec<i32>) -> Vec<i32> {
    let mut out: Vec<i32> = vec![];
    let n: i32 = keys.len() as i32;
    if n == 0 {
        return out;
    }
    let mut start: i32 = 0;
    let mut cur_key: i32 = keys[0 as usize];
    let mut i: i32 = 1;
    while i < n {
        if keys[i as usize] != cur_key {
            out.push(cur_key);
            out.push(start);
            out.push(i);
            start = i;
            cur_key = keys[i as usize];
        }
        i += 1;
    }
    out.push(cur_key);
    out.push(start);
    out.push(n);
    return out;
}

pub fn check_chain_len() -> bool {
    let a: Vec<i32> = vec![1, 2, 3];
    let b: Vec<i32> = vec![4, 5];
    let c: Vec<i32> = chain_i64(&a, &b);
    return c.len() as i32 == (a.len() as i32 + b.len() as i32)
        && c[0 as usize] == 1
        && c[4 as usize] == 5;
}

pub fn check_islice_bounds() -> bool {
    let xs: Vec<i32> = vec![0, 1, 2, 3, 4, 5, 6, 7];
    let s: Vec<i32> = islice_i64(&xs, 1, 7, 2);
    return s.len() as i32 == islice_len(xs.len() as i32, 1, 7, 2)
        && s.len() as i32 == 3
        && s[0 as usize] == 1
        && s[1 as usize] == 3
        && s[2 as usize] == 5;
}

pub fn check_combos_and_perms() -> bool {
    let c: Vec<i32> = combinations_i64(4, 2);
    let p: Vec<i32> = permutations_i64(3, 2);
    return c.len() as i32 == 12
        && p.len() as i32 == 12
        && c[0 as usize] == 0
        && c[1 as usize] == 1
        && c[10 as usize] == 2
        && c[11 as usize] == 3;
}

pub fn check_groupby_runs() -> bool {
    let runs: Vec<i32> = groupby_runs_i64(&vec![1, 1, 2, 2, 2, 1]);
    return runs.len() as i32 == 9
        && runs[0 as usize] == 1
        && runs[1 as usize] == 0
        && runs[2 as usize] == 2
        && runs[3 as usize] == 2
        && runs[4 as usize] == 2
        && runs[5 as usize] == 5
        && runs[6 as usize] == 1
        && runs[7 as usize] == 5
        && runs[8 as usize] == 6;
}

pub fn lemma_combinations_4_2() -> bool {
    return combinations_count(4, 2) == 6;
}

pub fn lemma_permutations_3_2() -> bool {
    return permutations_count(3, 2) == 6;
}

pub fn lemma_product_count() -> bool {
    return product_count(&vec![2, 3, 4]) == 24 && product_count(&vec![]) == 1;
}

pub fn lemma_chain_len() -> bool {
    return check_chain_len();
}

pub fn lemma_islice_bounds() -> bool {
    return check_islice_bounds();
}

pub fn lemma_combos_and_perms() -> bool {
    return check_combos_and_perms();
}

pub fn lemma_groupby_runs() -> bool {
    return check_groupby_runs();
}
