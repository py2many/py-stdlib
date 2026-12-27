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
pub fn clamp_index(idx: i32, length: i32) -> i32 {
    let out: i32 = if idx < 0 {
        0
    } else {
        if idx > length {
            length
        } else {
            idx
        }
    };
    return out;
}

pub fn _copy_i64(xs: &Vec<i64>) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    for i in (0..xs.len() as i32) {
        out.push(xs[i as usize]);
    }
    return out;
}

pub fn bisect_left_i64(xs: &Vec<i64>, x: i64, lo: i32, hi: i32) -> i32 {
    let n: i32 = xs.len() as i32;
    let mut left: i32 = clamp_index(lo, n);
    let mut right: i32 = clamp_index(hi, n);
    while left < right {
        let mid: i32 = (left + ((right - left) / 2));
        if xs[mid as usize] < x {
            left = (mid + 1);
        } else {
            right = mid;
        }
    }
    return left;
}

pub fn bisect_right_i64(xs: &Vec<i64>, x: i64, lo: i32, hi: i32) -> i32 {
    let n: i32 = xs.len() as i32;
    let mut left: i32 = clamp_index(lo, n);
    let mut right: i32 = clamp_index(hi, n);
    while left < right {
        let mid: i32 = (left + ((right - left) / 2));
        if x < xs[mid as usize] {
            right = mid;
        } else {
            left = (mid + 1);
        }
    }
    return left;
}

pub fn bisect_left_f64(xs: &Vec<f64>, x: f64, lo: i32, hi: i32) -> i32 {
    let n: i32 = xs.len() as i32;
    let mut left: i32 = clamp_index(lo, n);
    let mut right: i32 = clamp_index(hi, n);
    while left < right {
        let mid: i32 = (left + ((right - left) / 2));
        if xs[mid as usize] < x {
            left = (mid + 1);
        } else {
            right = mid;
        }
    }
    return left;
}

pub fn bisect_right_f64(xs: &Vec<f64>, x: f64, lo: i32, hi: i32) -> i32 {
    let n: i32 = xs.len() as i32;
    let mut left: i32 = clamp_index(lo, n);
    let mut right: i32 = clamp_index(hi, n);
    while left < right {
        let mid: i32 = (left + ((right - left) / 2));
        if x < xs[mid as usize] {
            right = mid;
        } else {
            left = (mid + 1);
        }
    }
    return left;
}

pub fn is_min_heap_i64(xs: &Vec<i64>) -> bool {
    let n: i32 = xs.len() as i32;
    let mut i: i32 = 1;
    while i < n {
        let parent: i32 = ((i - 1) / 2);
        if xs[parent as usize] > xs[i as usize] {
            return false;
        }
        i += 1;
    }
    return true;
}

pub fn is_sorted_asc_i64(xs: &Vec<i64>) -> bool {
    let n: i32 = xs.len() as i32;
    if n <= 1 {
        return true;
    }
    let mut i: i32 = 0;
    while (i + 1) < n {
        if xs[i as usize] > xs[(i + 1) as usize] {
            return false;
        }
        i += 1;
    }
    return true;
}

pub fn is_sorted_desc_i64(xs: &Vec<i64>) -> bool {
    let n: i32 = xs.len() as i32;
    if n <= 1 {
        return true;
    }
    let mut i: i32 = 0;
    while (i + 1) < n {
        if xs[i as usize] < xs[(i + 1) as usize] {
            return false;
        }
        i += 1;
    }
    return true;
}

pub fn heap_siftdown_i64(heap: &Vec<i64>, startpos: i32, pos: i32) -> Vec<i64> {
    let mut out: Vec<i64> = _copy_i64(heap);
    let n: i32 = out.len() as i32;
    if n == 0 {
        return out;
    }
    if pos < 0 {
        return out;
    }
    if pos >= n {
        return out;
    }
    let mut cur: i32 = pos;
    let newitem: i64 = out[cur as usize];
    while cur > startpos {
        let parentpos: i32 = ((cur - 1) / 2);
        let parent: i64 = out[parentpos as usize];
        if newitem < parent {
            out[cur as usize] = parent;
            cur = parentpos;
        } else {
            break;
        }
    }
    out[cur as usize] = newitem;
    return out;
}

pub fn heap_siftup_i64(heap: &Vec<i64>, pos: i32) -> Vec<i64> {
    let mut out: Vec<i64> = _copy_i64(heap);
    let endpos: i32 = out.len() as i32;
    if endpos == 0 {
        return out;
    }
    if pos < 0 {
        return out;
    }
    if pos >= endpos {
        return out;
    }
    let startpos: i32 = pos;
    let mut cur: i32 = pos;
    let newitem: i64 = out[cur as usize];
    let mut childpos: i32 = ((2 * cur) + 1);
    while childpos < endpos {
        let rightpos: i32 = (childpos + 1);
        if rightpos < endpos && out[rightpos as usize] < out[childpos as usize] {
            childpos = rightpos;
        }
        out[cur as usize] = out[childpos as usize];
        cur = childpos;
        childpos = ((2 * cur) + 1);
    }
    out[cur as usize] = newitem;
    return heap_siftdown_i64(&out, startpos, cur);
}

pub fn heapify_i64(xs: &Vec<i64>) -> Vec<i64> {
    let mut out: Vec<i64> = _copy_i64(xs);
    let n: i32 = out.len() as i32;
    let mut i: i32 = (n / 2);
    while i > 0 {
        i -= 1;
        out = heap_siftup_i64(&out, i);
    }
    return out;
}

pub fn heappush_i64(heap: &Vec<i64>, item: i64) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    for i in (0..heap.len() as i32) {
        out.push(heap[i as usize]);
    }
    out.push(item);
    return heap_siftdown_i64(&out, 0, ((out.len() as i32 as i32) - 1));
}

pub fn heappop_i64(heap: &Vec<i64>) -> Vec<i64> {
    let n: i32 = heap.len() as i32;
    if n == 0 {
        return vec![] as Vec<i64>;
    }
    if n == 1 {
        return vec![heap[0 as usize]];
    }
    let popped: i64 = heap[0 as usize];
    let last: i64 = heap[(n - 1) as usize];
    let mut trimmed: Vec<i64> = vec![];
    for i in (0..(n - 1)) {
        trimmed.push(heap[i as usize]);
    }
    trimmed[0 as usize] = last;
    let sifted: Vec<i64> = heap_siftup_i64(&trimmed, 0);
    let mut out: Vec<i64> = vec![popped];
    for i in (0..sifted.len() as i32) {
        out.push(sifted[i as usize]);
    }
    return out;
}

pub fn _tail_i64(xs: &Vec<i64>) -> Vec<i64> {
    let mut out: Vec<i64> = vec![];
    let mut i: i32 = 1;
    while i < (xs.len() as i32 as i32) {
        out.push(xs[i as usize]);
        i += 1;
    }
    return out;
}

pub fn nsmallest_i64(xs: &Vec<i64>, n: i32) -> Vec<i64> {
    if n <= 0 {
        return vec![] as Vec<i64>;
    }
    if (xs.len() as i32 as i32) == 0 {
        return vec![] as Vec<i64>;
    }
    let limit: i32 = if n < (xs.len() as i32 as i32) {
        n
    } else {
        xs.len() as i32
    };
    let mut h: Vec<i64> = heapify_i64(xs);
    let mut out: Vec<i64> = vec![];
    for _step in (0..limit) {
        let mut cur: Vec<i64> = vec![];
        for idx in (0..h.len() as i32) {
            cur.push(h[idx as usize]);
        }
        let step_res: Vec<i64> = heappop_i64(&cur);
        if (step_res.len() as i32 as i32) == 0 {
            break;
        }
        out.push(step_res[0 as usize]);
        h = _tail_i64(&step_res);
    }
    return out;
}

pub fn nlargest_i64(xs: &Vec<i64>, n: i32) -> Vec<i64> {
    if n <= 0 {
        return vec![] as Vec<i64>;
    }
    let total: i32 = xs.len() as i32;
    if total == 0 {
        return vec![] as Vec<i64>;
    }
    if n >= total {
        let asc: Vec<i64> = nsmallest_i64(xs, total);
        let mut rev: Vec<i64> = vec![];
        let mut i: i32 = asc.len() as i32;
        while i > 0 {
            i -= 1;
            rev.push(asc[i as usize]);
        }
        return rev;
    }
    let mut first_n: Vec<i64> = vec![];
    for i in (0..n) {
        first_n.push(xs[i as usize]);
    }
    let mut h: Vec<i64> = heapify_i64(&first_n);
    let mut j: i32 = n;
    while j < total {
        let val: i64 = xs[j as usize];
        if val > h[0 as usize] {
            let mut cur2: Vec<i64> = vec![];
            cur2.push(val);
            let mut m: i32 = 1;
            while m < (h.len() as i32 as i32) {
                cur2.push(h[m as usize]);
                m += 1;
            }
            h = heap_siftup_i64(&cur2, 0);
        }
        j += 1;
    }
    let asc2: Vec<i64> = nsmallest_i64(&h, n);
    let mut out: Vec<i64> = vec![];
    let mut k: i32 = asc2.len() as i32;
    while k > 0 {
        k -= 1;
        out.push(asc2[k as usize]);
    }
    return out;
}

pub fn _check_bisect_bounds(xs: &Vec<i64>, x: i64) -> bool {
    let n: i32 = xs.len() as i32;
    let l: i32 = bisect_left_i64(xs, x, 0, n);
    let r: i32 = bisect_right_i64(xs, x, 0, n);
    let left_ok: bool = l == 0 || xs[(l - 1) as usize] < x;
    let left_hi_ok: bool = l == n || xs[l as usize] >= x;
    let right_ok: bool = r == 0 || xs[(r - 1) as usize] <= x;
    let right_hi_ok: bool = r == n || xs[r as usize] > x;
    return 0 <= l && l <= r && r <= n && left_ok && left_hi_ok && right_ok && right_hi_ok;
}

pub fn _list_eq_i64(a: &Vec<i64>, b: &Vec<i64>) -> bool {
    if a.len() as i32 != b.len() as i32 {
        return false;
    }
    for i in (0..a.len() as i32) {
        if a[i as usize] != b[i as usize] {
            return false;
        }
    }
    return true;
}

pub fn _check_bisect_bounds_and_order() -> bool {
    let xs: Vec<i64> = vec![(0 - 10), (0 - 3), 2, 2, 2, 5, 9];
    let empty: Vec<i64> = vec![];
    return _check_bisect_bounds(&empty, 0)
        && _check_bisect_bounds(&xs, (0 - 20))
        && _check_bisect_bounds(&xs, (0 - 3))
        && _check_bisect_bounds(&xs, 2)
        && _check_bisect_bounds(&xs, 4)
        && _check_bisect_bounds(&xs, 9)
        && _check_bisect_bounds(&xs, 99)
        && bisect_left_i64(&xs, 2, 0, 7) == 2
        && bisect_right_i64(&xs, 2, 0, 7) == 5
        && bisect_left_i64(&xs, 2, 3, 7) == 3
        && bisect_right_i64(&xs, 2, 0, 4) == 4;
}

pub fn _check_bisect_monotonic() -> bool {
    let xs: Vec<i64> = vec![1, 3, 3, 5, 8, 12];
    return bisect_left_i64(&xs, 0, 0, 6) <= bisect_left_i64(&xs, 3, 0, 6)
        && bisect_left_i64(&xs, 3, 0, 6) <= bisect_left_i64(&xs, 5, 0, 6)
        && bisect_left_i64(&xs, 5, 0, 6) <= bisect_left_i64(&xs, 20, 0, 6)
        && bisect_right_i64(&xs, 0, 0, 6) <= bisect_right_i64(&xs, 3, 0, 6)
        && bisect_right_i64(&xs, 3, 0, 6) <= bisect_right_i64(&xs, 5, 0, 6)
        && bisect_right_i64(&xs, 5, 0, 6) <= bisect_right_i64(&xs, 20, 0, 6);
}

pub fn _check_heapify_invariant() -> bool {
    let h0: Vec<i64> = heapify_i64(&vec![]);
    let h1: Vec<i64> = heapify_i64(&vec![42]);
    let h2: Vec<i64> = heapify_i64(&vec![9, 4, 7, 1, (0 - 3), 8, 2, 1, 0]);
    let h3: Vec<i64> = heapify_i64(&vec![5, 5, 5, 5]);
    let h4: Vec<i64> = heapify_i64(&vec![10, 9, 8, 7, 6, 5, 4, 3, 2, 1]);
    return is_min_heap_i64(&h0)
        && is_min_heap_i64(&h1)
        && is_min_heap_i64(&h2)
        && h2[0 as usize] == (0 - 3)
        && h2.len() as i32 == 9
        && is_min_heap_i64(&h3)
        && is_min_heap_i64(&h4)
        && h4[0 as usize] == 1;
}

pub fn _check_heappush_preserves_invariant() -> bool {
    let mut h: Vec<i64> = vec![];
    h = heappush_i64(&h, 5);
    h = heappush_i64(&h, 2);
    h = heappush_i64(&h, 8);
    h = heappush_i64(&h, (0 - 4));
    h = heappush_i64(&h, 1);
    return is_min_heap_i64(&h) && h.len() as i32 == 5 && h[0 as usize] == (0 - 4);
}

pub fn _check_heappop_preserves_invariant() -> bool {
    let h: Vec<i64> = heapify_i64(&vec![7, (0 - 2), 4, 1, 9, (0 - 2), 3]);
    let r1: Vec<i64> = heappop_i64(&h);
    let h1: Vec<i64> = _tail_i64(&r1);
    let r2: Vec<i64> = heappop_i64(&h1);
    let h2: Vec<i64> = _tail_i64(&r2);
    let r3: Vec<i64> = heappop_i64(&h2);
    let h3: Vec<i64> = _tail_i64(&r3);
    return heappop_i64(&vec![]).len() as i32 == 0
        && r1[0 as usize] == (0 - 2)
        && is_min_heap_i64(&h1)
        && r2[0 as usize] == (0 - 2)
        && is_min_heap_i64(&h2)
        && r3[0 as usize] == 1
        && is_min_heap_i64(&h3)
        && h3.len() as i32 == 4;
}

pub fn _check_sift_preserves_invariant() -> bool {
    let arr: Vec<i64> = vec![1, 3, 2, 7, 5, 4, 0];
    let s_down: Vec<i64> = heap_siftdown_i64(&arr, 0, 6);
    let arr2: Vec<i64> = vec![10, 3, 2, 7, 5, 4, 6];
    let s_up: Vec<i64> = heap_siftup_i64(&arr2, 0);
    return is_min_heap_i64(&s_down)
        && s_down[0 as usize] == 0
        && is_min_heap_i64(&s_up)
        && s_up[0 as usize] == 2;
}

pub fn _check_nsmallest_nlargest_sorted() -> bool {
    let xs: Vec<i64> = vec![9, (0 - 3), 7, 1, 5, (0 - 3), 12, 4];
    let sm3: Vec<i64> = nsmallest_i64(&xs, 3);
    let lg3: Vec<i64> = nlargest_i64(&xs, 3);
    let sm_all: Vec<i64> = nsmallest_i64(&xs, 20);
    let lg_all: Vec<i64> = nlargest_i64(&xs, 20);
    return is_sorted_asc_i64(&sm3)
        && _list_eq_i64(&sm3, &vec![(0 - 3), (0 - 3), 1])
        && is_sorted_desc_i64(&lg3)
        && _list_eq_i64(&lg3, &vec![12, 9, 7])
        && is_sorted_asc_i64(&sm_all)
        && is_sorted_desc_i64(&lg_all)
        && sm_all.len() as i32 == xs.len() as i32
        && lg_all.len() as i32 == xs.len() as i32
        && nsmallest_i64(&xs, 0).len() as i32 == 0
        && nlargest_i64(&xs, 0).len() as i32 == 0;
}

pub fn lemma_clamp_nonneg(idx: i32, length: i32) -> bool {
    return clamp_index(idx, length) >= 0;
}

pub fn lemma_bisect_bounds_and_order() -> bool {
    return _check_bisect_bounds_and_order();
}

pub fn lemma_bisect_monotonic() -> bool {
    return _check_bisect_monotonic();
}

pub fn lemma_heapify_invariant() -> bool {
    return _check_heapify_invariant();
}

pub fn lemma_heappush_preserves_invariant() -> bool {
    return _check_heappush_preserves_invariant();
}

pub fn lemma_heappop_preserves_invariant() -> bool {
    return _check_heappop_preserves_invariant();
}

pub fn lemma_sift_preserves_invariant() -> bool {
    return _check_sift_preserves_invariant();
}

pub fn lemma_nsmallest_nlargest_sorted() -> bool {
    return _check_nsmallest_nlargest_sorted();
}
