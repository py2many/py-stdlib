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
pub fn _clamp_i(idx: i32, lo: i32, hi: i32) -> i32 {
    if idx < lo {
        return lo;
    }
    if idx > hi {
        return hi;
    }
    return idx;
}

pub fn find_longest_match_i64(
    a: &Vec<i64>,
    b: &Vec<i64>,
    alo: i32,
    ahi: i32,
    blo: i32,
    bhi: i32,
) -> Vec<i32> {
    let na: i32 = a.len() as i32;
    let nb: i32 = b.len() as i32;
    let la: i32 = _clamp_i(alo, 0, na);
    let ra: i32 = _clamp_i(ahi, 0, na);
    let lb: i32 = _clamp_i(blo, 0, nb);
    let rb: i32 = _clamp_i(bhi, 0, nb);
    let mut best_i: i32 = la;
    let mut best_j: i32 = lb;
    let mut best_size: i32 = 0;
    if la >= ra {
        return vec![best_i, best_j, best_size];
    }
    if lb >= rb {
        return vec![best_i, best_j, best_size];
    }
    let mut i: i32 = la;
    while i < ra {
        if (ra - i) <= best_size {
            break;
        }
        let ai: i64 = a[i as usize];
        let mut j: i32 = lb;
        while j < rb {
            if (rb - j) <= best_size {
                break;
            }
            if b[j as usize] == ai {
                let mut k: i32 = 1;
                while (i + k) < ra && (j + k) < rb && a[(i + k) as usize] == b[(j + k) as usize] {
                    k += 1;
                }
                if k > best_size {
                    best_i = i;
                    best_j = j;
                    best_size = k;
                }
            }
            j += 1;
        }
        i += 1;
    }
    return vec![best_i, best_j, best_size];
}

pub fn lcs_match_count_i64(a: &Vec<i64>, b: &Vec<i64>) -> i32 {
    let na: i32 = a.len() as i32;
    let nb: i32 = b.len() as i32;
    if na == 0 {
        return 0;
    }
    if nb == 0 {
        return 0;
    }
    let mut st_alo: Vec<i32> = vec![0];
    let mut st_ahi: Vec<i32> = vec![na];
    let mut st_blo: Vec<i32> = vec![0];
    let mut st_bhi: Vec<i32> = vec![nb];
    let mut head: i32 = 0;
    let mut total: i32 = 0;
    while head < (st_alo.len() as i32 as i32) {
        let alo: i32 = st_alo[head as usize];
        let ahi: i32 = st_ahi[head as usize];
        let blo: i32 = st_blo[head as usize];
        let bhi: i32 = st_bhi[head as usize];
        head += 1;
        let blk: Vec<i32> = find_longest_match_i64(a, b, alo, ahi, blo, bhi);
        let mi: i32 = blk[0 as usize];
        let mj: i32 = blk[1 as usize];
        let mk: i32 = blk[2 as usize];
        if mk > 0 {
            total += mk;
            if alo < mi && blo < mj {
                st_alo.push(alo);
                st_ahi.push(mi);
                st_blo.push(blo);
                st_bhi.push(mj);
            }
            if (mi + mk) < ahi && (mj + mk) < bhi {
                st_alo.push((mi + mk));
                st_ahi.push(ahi);
                st_blo.push((mj + mk));
                st_bhi.push(bhi);
            }
        }
    }
    return total;
}

pub fn similarity_ratio_num_i64(match_cnt: i32, len_a: i32, len_b: i32) -> i32 {
    if match_cnt < 0 {
        return 0;
    }
    return (2 * match_cnt);
}

pub fn edit_distance_i64(a: &Vec<i64>, b: &Vec<i64>) -> i32 {
    let na: i32 = a.len() as i32;
    let nb: i32 = b.len() as i32;
    let mut res: i32 = 0;
    if na == 0 {
        res = nb;
    } else {
        if nb == 0 {
            res = na;
        } else {
            let mut prev: Vec<i32> = vec![];
            let mut j0: i32 = 0;
            while j0 <= nb {
                prev.push(j0);
                j0 += 1;
            }
            let mut i: i32 = 1;
            while i <= na {
                let mut curr: Vec<i32> = vec![i];
                let ai: i64 = a[(i - 1) as usize];
                let mut j: i32 = 1;
                while j <= nb {
                    let del_v: i32 = prev[j as usize];
                    let ins_v: i32 = curr[(j - 1) as usize];
                    let sub_v: i32 = prev[(j - 1) as usize];
                    let mut best: i32 = (del_v + 1);
                    let ins_c: i32 = (ins_v + 1);
                    let mut sub_c: i32 = sub_v;
                    if ai != b[(j - 1) as usize] {
                        sub_c = (sub_v + 1);
                    }
                    if ins_c < best {
                        best = ins_c;
                    }
                    if sub_c < best {
                        best = sub_c;
                    }
                    curr.push(best);
                    j += 1;
                }
                prev = curr;
                i += 1;
            }
            res = prev[nb as usize];
        }
    }
    return res;
}

pub fn _triple_eq(t: &Vec<i32>, i: i32, j: i32, k: i32) -> bool {
    if (t.len() as i32 as i32) != 3 {
        return false;
    }
    return t[0 as usize] == i && t[1 as usize] == j && t[2 as usize] == k;
}

pub fn _ratio_bounded(m: i32, la: i32, lb: i32) -> bool {
    let num: i32 = similarity_ratio_num_i64(m, la, lb);
    if num < 0 {
        return false;
    }
    return num <= (la + lb);
}

pub fn check_find_longest_match_cases() -> bool {
    let c1: bool = _triple_eq(
        &find_longest_match_i64(&vec![97, 98, 99, 100], &vec![98, 99, 100, 101], 0, 4, 0, 4),
        1,
        0,
        3,
    );
    let c2: bool = _triple_eq(
        &find_longest_match_i64(&vec![97, 98, 97, 98], &vec![98, 97, 98, 97], 0, 4, 0, 4),
        0,
        1,
        3,
    );
    let c3: bool = _triple_eq(
        &find_longest_match_i64(&vec![], &vec![1, 2, 3], 0, 0, 0, 3),
        0,
        0,
        0,
    );
    let c4: bool = _triple_eq(
        &find_longest_match_i64(&vec![1, 2], &vec![3, 4], 0, 2, 0, 2),
        0,
        0,
        0,
    );
    let c5: bool = _triple_eq(
        &find_longest_match_i64(&vec![1, 2, 3, 4, 5], &vec![9, 3, 4, 8], 1, 4, 1, 4),
        2,
        1,
        2,
    );
    return c1 && c2 && c3 && c4 && c5;
}

pub fn check_lcs_and_ratio_cases() -> bool {
    let a: Vec<i64> = vec![1, 2, 3, 4];
    let b: Vec<i64> = vec![2, 3, 5, 4];
    let m_ab: i32 = lcs_match_count_i64(&a, &b);
    let m_aa: i32 = lcs_match_count_i64(&a, &a);
    let m_empty: i32 = lcs_match_count_i64(&a, &vec![]);
    let c1: bool = m_ab == 3;
    let c2: bool = m_aa == 4;
    let c3: bool = m_empty == 0;
    let c4: bool = _ratio_bounded(m_ab, a.len() as i32, b.len() as i32);
    let c5: bool = _ratio_bounded(m_aa, a.len() as i32, a.len() as i32);
    return c1 && c2 && c3 && c4 && c5;
}

pub fn check_edit_distance_identity_empty_symmetry() -> bool {
    let a: Vec<i64> = vec![1, 2, 3, 4];
    let b: Vec<i64> = vec![1, 9, 3, 5, 4];
    let c1: bool = edit_distance_i64(&a, &a) == 0;
    let c2: bool = edit_distance_i64(&vec![], &vec![]) == 0;
    let c3: bool = edit_distance_i64(&a, &vec![]) == (a.len() as i32 as i32);
    let c4: bool = edit_distance_i64(&vec![], &b) == (b.len() as i32 as i32);
    let c5: bool = edit_distance_i64(&a, &b) == edit_distance_i64(&b, &a);
    let c6: bool = edit_distance_i64(&a, &b) == 2;
    return c1 && c2 && c3 && c4 && c5 && c6;
}

pub fn lemma_find_longest_match_exact() -> bool {
    return check_find_longest_match_cases();
}

pub fn lemma_lcs_and_ratio_cases() -> bool {
    return check_lcs_and_ratio_cases();
}

pub fn lemma_similarity_ratio_bounds(m: i32, la: i32, lb: i32) -> bool {
    return (2 * m) <= (la + lb);
}

pub fn lemma_edit_distance_identity_empty_symmetry() -> bool {
    return check_edit_distance_identity_empty_symmetry();
}
