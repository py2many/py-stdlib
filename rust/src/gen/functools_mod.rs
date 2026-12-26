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
pub fn lru_find_key(keys: &Vec<i32>, key: i32) -> i32 {
    let mut i: i32 = 0;
    let n: i32 = keys.len() as i32;
    while i < n {
        if keys[i as usize] == key {
            return i;
        }
        i += 1;
    }
    return n;
}

pub fn lru_touch(keys: &Vec<i32>, idx: i32) -> Vec<i32> {
    let n: i32 = keys.len() as i32;
    if idx >= n {
        return keys.to_vec();
    }
    let mut out: Vec<i32> = vec![];
    let mut i: i32 = 0;
    while i < n {
        if i != idx {
            out.push(keys[i as usize]);
        }
        i += 1;
    }
    out.push(keys[idx as usize]);
    return out;
}

pub fn lru_will_evict(keys: &Vec<i32>, key: i32, capacity: i32) -> bool {
    if capacity == 0 {
        return false;
    }
    let idx: i32 = lru_find_key(keys, key);
    if idx < (keys.len() as i32 as i32) {
        return false;
    }
    return (keys.len() as i32 as i32) >= capacity;
}

pub fn lru_insert(keys: &Vec<i32>, key: i32, capacity: i32) -> Vec<i32> {
    let idx: i32 = lru_find_key(keys, key);
    if idx < (keys.len() as i32 as i32) {
        return lru_touch(keys, idx);
    }
    let mut out: Vec<i32> = vec![];
    let mut start: i32 = 0;
    if (keys.len() as i32 as i32) >= capacity {
        start = (((keys.len() as i32 as i32) - capacity) + 1);
    }
    let mut i: i32 = start;
    while i < (keys.len() as i32 as i32) {
        out.push(keys[i as usize]);
        i += 1;
    }
    out.push(key);
    return out;
}

pub fn lru_next_hits(cur_hits: i32, found: bool) -> i32 {
    if found {
        return (cur_hits + 1);
    }
    return cur_hits;
}

pub fn lru_next_misses(cur_misses: i32, found: bool) -> i32 {
    if found {
        return cur_misses;
    }
    return (cur_misses + 1);
}

pub fn reduce_sum_i64(items: &Vec<i32>, init: i32) -> i32 {
    let step = |acc, x| (acc + x);
    let mut acc: i32 = init;
    let mut i: i32 = 0;
    while i < (items.len() as i32 as i32) {
        acc = step(acc, items[i as usize]);
        i += 1;
    }
    return acc;
}

pub fn reduce_prod_i64(items: &Vec<i32>, init: i32) -> i32 {
    let step = |acc, x| (acc * x);
    let mut acc: i32 = init;
    let mut i: i32 = 0;
    while i < (items.len() as i32 as i32) {
        acc = step(acc, items[i as usize]);
        i += 1;
    }
    return acc;
}

pub fn reduce_max_i64(items: &Vec<i32>, init: i32) -> i32 {
    let mut acc: i32 = init;
    let mut i: i32 = 0;
    while i < (items.len() as i32 as i32) {
        if items[i as usize] > acc {
            acc = items[i as usize];
        }
        i += 1;
    }
    return acc;
}

pub fn check_lru_eviction_order() -> bool {
    let c0: Vec<i32> = vec![];
    let c1: Vec<i32> = lru_insert(&c0, 1, 2);
    let c2: Vec<i32> = lru_insert(&c1, 2, 2);
    let ev_hit: bool = lru_will_evict(&c2, 1, 2);
    let c3: Vec<i32> = lru_insert(&c2, 1, 2);
    let ev_miss: bool = lru_will_evict(&c3, 3, 2);
    let c4: Vec<i32> = lru_insert(&c3, 3, 2);
    return !(ev_hit)
        && ev_miss
        && c4.len() as i32 == 2
        && c4[0 as usize] == 1
        && c4[1 as usize] == 3;
}

pub fn check_reduce_ops() -> bool {
    let xs: Vec<i32> = vec![1, 2, 3, 4];
    return reduce_sum_i64(&xs, 0) == 10
        && reduce_prod_i64(&xs, 1) == 24
        && reduce_max_i64(&xs, 0) == 4;
}

pub fn lemma_lru_eviction_order() -> bool {
    return check_lru_eviction_order();
}

pub fn lemma_lru_hit_miss_counters() -> bool {
    return lru_next_hits(3, true) == 4
        && lru_next_hits(3, false) == 3
        && lru_next_misses(2, false) == 3
        && lru_next_misses(2, true) == 2;
}

pub fn lemma_reduce_ops() -> bool {
    return check_reduce_ops();
}
