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

pub type Capacity = i32;
pub type Count = i32;
pub fn ring_next(idx: i32, cap: i32) -> i32 {
    let nxt: i32 = (idx + 1);
    if nxt < cap {
        return nxt;
    }
    return 0;
}

pub fn ring_prev(idx: i32, cap: i32) -> i32 {
    if idx > 0 {
        return (idx - 1);
    }
    return (cap - 1);
}

pub fn ring_add(idx: i32, delta: i32, cap: i32) -> i32 {
    return ((idx + delta) % cap);
}

pub fn deque_push_len(cur_len: i32, maxlen: i32) -> i32 {
    if cur_len < maxlen {
        return (cur_len + 1);
    }
    return maxlen;
}

pub fn deque_pop_len(cur_len: i32) -> i32 {
    return match cur_len {
        0 => 0,
        _ => (cur_len - 1),
    };
}

pub fn deque_is_full(cur_len: i32, maxlen: i32) -> bool {
    return maxlen > 0 && cur_len >= maxlen;
}

pub fn list_contains_i64(items: &Vec<i32>, target: i32) -> bool {
    let mut i: i32 = 0;
    let n: i32 = items.len() as i32;
    while i < n {
        if items[i as usize] == target {
            return true;
        }
        i += 1;
    }
    return false;
}

pub fn count_occurrences_i64(items: &Vec<i32>, target: i32) -> i32 {
    let mut total: i32 = 0;
    let mut i: i32 = 0;
    let n: i32 = items.len() as i32;
    while i < n {
        if items[i as usize] == target {
            total += 1;
        }
        i += 1;
    }
    return total;
}

pub fn unique_keys_i64(items: &Vec<i32>) -> Vec<i32> {
    let mut keys: Vec<i32> = vec![];
    let mut i: i32 = 0;
    let n: i32 = items.len() as i32;
    while i < n {
        let val: i32 = items[i as usize];
        if !(list_contains_i64(&keys, val)) {
            keys.push(val);
        }
        i += 1;
    }
    return keys;
}

pub fn counter_values_i64(items: &Vec<i32>, keys: &Vec<i32>) -> Vec<i32> {
    let mut counts: Vec<i32> = vec![];
    let mut i: i32 = 0;
    let n: i32 = keys.len() as i32;
    while i < n {
        counts.push(count_occurrences_i64(items, keys[i as usize]));
        i += 1;
    }
    return counts;
}

pub fn most_common_indices(counts: &Vec<i32>, k: i32) -> Vec<i32> {
    let n: i32 = counts.len() as i32;
    let mut limit: i32 = k;
    if limit > n {
        limit = n;
    }
    let mut chosen: Vec<i32> = vec![];
    let mut step: i32 = 0;
    while step < limit {
        let mut best_idx: i32 = 0;
        let mut best_val: i32 = 0;
        let mut found_any: bool = false;
        let mut j: i32 = 0;
        while j < n {
            if !(list_contains_i64(&chosen, j)) {
                let v: i32 = counts[j as usize];
                if !(found_any) || v > best_val {
                    best_idx = j;
                    best_val = v;
                    found_any = true;
                }
            }
            j += 1;
        }
        if found_any {
            chosen.push(best_idx);
        }
        step += 1;
    }
    return chosen;
}

pub fn check_ring_roundtrip() -> bool {
    return ring_prev(ring_next(0, 4), 4) == 0 && ring_next(ring_prev(0, 4), 4) == 0;
}

pub fn check_deque_bounded() -> bool {
    let l0: i32 = 0;
    let l1: i32 = if l0 < 3 { 1 } else { 3 };
    let l2: i32 = if l1 < 3 { (l1 + 1) } else { 3 };
    let l3: i32 = if l2 < 3 { (l2 + 1) } else { 3 };
    let l4: i32 = if l3 < 3 { (l3 + 1) } else { 3 };
    return l1 == 1 && l2 == 2 && l3 == 3 && l4 == 3;
}

pub fn check_counter_and_topk() -> bool {
    let items: Vec<i32> = vec![1, 2, 1, 3, 2, 1];
    let keys: Vec<i32> = unique_keys_i64(&items);
    let counts: Vec<i32> = counter_values_i64(&items, &keys);
    let top: Vec<i32> = most_common_indices(&counts, 2);
    return keys.len() as i32 == 3
        && counts[0 as usize] == 3
        && counts[1 as usize] == 2
        && counts[2 as usize] == 1
        && top.len() as i32 == 2
        && top[0 as usize] == 0
        && top[1 as usize] == 1;
}

pub fn lemma_ring_wrap() -> bool {
    return ring_next(3, 4) == 0 && ring_prev(0, 4) == 3;
}

pub fn lemma_ring_roundtrip() -> bool {
    return check_ring_roundtrip();
}

pub fn lemma_deque_bounded() -> bool {
    return check_deque_bounded();
}

pub fn lemma_counter_and_topk() -> bool {
    return check_counter_and_topk();
}
