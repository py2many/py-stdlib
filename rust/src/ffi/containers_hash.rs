use std::os::raw::c_int;
use std::ptr;

use crate::ffi::common::ByteBuf;
use crate::gen::{collections_mod, functools_mod, hashlib_mod, itertools_mod};

// ──────────────────────────────────────────────────────────────────────────
// SHA-256 (FIPS 180-4) backed by transpiled Static Python `hashlib_mod`
// ──────────────────────────────────────────────────────────────────────────

#[derive(Clone)]
pub struct PySha256 {
    state: Vec<u64>,
    buf: Vec<u8>,
    total_len: u64,
}

impl PySha256 {
    fn new() -> Self {
        Self {
            state: hashlib_mod::sha256_init(),
            buf: Vec::with_capacity(64),
            total_len: 0,
        }
    }

    fn compress_block(state: &mut Vec<u64>, block: &[u8]) {
        let block_u64: Vec<u64> = block.iter().map(|&b| b as u64).collect();
        *state = hashlib_mod::sha256_compress(state, &block_u64);
    }

    fn update(&mut self, data: &[u8]) {
        if data.is_empty() {
            return;
        }
        self.total_len = self.total_len.wrapping_add(data.len() as u64);
        let mut offset = 0usize;
        if !self.buf.is_empty() {
            let need = 64 - self.buf.len();
            let take = need.min(data.len());
            self.buf.extend_from_slice(&data[..take]);
            offset += take;
            if self.buf.len() == 64 {
                Self::compress_block(&mut self.state, &self.buf);
                self.buf.clear();
            }
        }
        while offset + 64 <= data.len() {
            Self::compress_block(&mut self.state, &data[offset..offset + 64]);
            offset += 64;
        }
        if offset < data.len() {
            self.buf.extend_from_slice(&data[offset..]);
        }
    }

    fn finalize_bytes(&self) -> [u8; 32] {
        let mut state = self.state.clone();
        let mut tail = self.buf.clone();
        tail.push(0x80);
        while (tail.len() % 64) != 56 {
            tail.push(0);
        }
        let bit_len: u64 = self.total_len.wrapping_mul(8);
        tail.extend_from_slice(&bit_len.to_be_bytes());
        for chunk in tail.chunks_exact(64) {
            Self::compress_block(&mut state, chunk);
        }
        let bytes_u64 = hashlib_mod::sha256_state_to_bytes(&state);
        let mut out = [0u8; 32];
        for i in 0..32 {
            out[i] = (bytes_u64[i] & 0xFF) as u8;
        }
        out
    }
}

fn hex_encode(bytes: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut s = Vec::with_capacity(bytes.len() * 2);
    for &b in bytes {
        s.push(HEX[(b >> 4) as usize]);
        s.push(HEX[(b & 0x0F) as usize]);
    }
    unsafe { String::from_utf8_unchecked(s) }
}

#[no_mangle]
pub extern "C" fn py_sha256_new() -> *mut PySha256 {
    Box::into_raw(Box::new(PySha256::new()))
}

#[no_mangle]
pub extern "C" fn py_sha256_free(ctx: *mut PySha256) {
    if !ctx.is_null() {
        unsafe {
            let _ = Box::from_raw(ctx);
        }
    }
}

#[no_mangle]
pub extern "C" fn py_sha256_copy(ctx: *const PySha256) -> *mut PySha256 {
    if ctx.is_null() {
        return ptr::null_mut();
    }
    let cloned = unsafe { (*ctx).clone() };
    Box::into_raw(Box::new(cloned))
}

#[no_mangle]
pub extern "C" fn py_sha256_update(ctx: *mut PySha256, data: *const u8, len: usize) {
    if ctx.is_null() || data.is_null() || len == 0 {
        return;
    }
    unsafe {
        let slice = std::slice::from_raw_parts(data, len);
        (*ctx).update(slice);
    }
}

#[no_mangle]
pub extern "C" fn py_sha256_digest(ctx: *const PySha256, out: *mut u8) -> c_int {
    if ctx.is_null() || out.is_null() {
        return -1;
    }
    let digest = unsafe { (*ctx).finalize_bytes() };
    unsafe {
        ptr::copy_nonoverlapping(digest.as_ptr(), out, 32);
    }
    0
}

#[no_mangle]
pub extern "C" fn py_sha256_hexdigest(ctx: *const PySha256) -> ByteBuf {
    if ctx.is_null() {
        return ByteBuf::error(-1, "null sha256 context");
    }
    let digest = unsafe { (*ctx).finalize_bytes() };
    ByteBuf::from_string(hex_encode(&digest))
}

#[no_mangle]
pub extern "C" fn py_sha256_oneshot_digest(data: *const u8, len: usize, out: *mut u8) -> c_int {
    if out.is_null() {
        return -1;
    }
    let mut h = PySha256::new();
    if !data.is_null() && len > 0 {
        let slice = unsafe { std::slice::from_raw_parts(data, len) };
        h.update(slice);
    }
    let digest = h.finalize_bytes();
    unsafe {
        ptr::copy_nonoverlapping(digest.as_ptr(), out, 32);
    }
    0
}

#[no_mangle]
pub extern "C" fn py_sha256_oneshot_hexdigest(data: *const u8, len: usize) -> ByteBuf {
    let mut h = PySha256::new();
    if !data.is_null() && len > 0 {
        let slice = unsafe { std::slice::from_raw_parts(data, len) };
        h.update(slice);
    }
    let digest = h.finalize_bytes();
    ByteBuf::from_string(hex_encode(&digest))
}

// ──────────────────────────────────────────────────────────────────────────
// Collections helpers backed by transpiled Static Python `collections_mod`
// ──────────────────────────────────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_col_ring_next(idx: i32, cap: i32) -> i32 {
    if cap <= 0 {
        return 0;
    }
    collections_mod::ring_next(idx, cap)
}

#[no_mangle]
pub extern "C" fn py_col_ring_prev(idx: i32, cap: i32) -> i32 {
    if cap <= 0 {
        return 0;
    }
    collections_mod::ring_prev(idx, cap)
}

#[no_mangle]
pub extern "C" fn py_col_ring_add(idx: i32, delta: i32, cap: i32) -> i32 {
    if cap <= 0 {
        return 0;
    }
    let d = delta.rem_euclid(cap);
    let i = idx.rem_euclid(cap);
    collections_mod::ring_add(i, d, cap)
}

#[no_mangle]
pub extern "C" fn py_col_deque_push_len(cur_len: i32, maxlen: i32) -> i32 {
    if maxlen <= 0 {
        return 0;
    }
    collections_mod::deque_push_len(cur_len.max(0).min(maxlen), maxlen)
}

#[no_mangle]
pub extern "C" fn py_col_deque_pop_len(cur_len: i32) -> i32 {
    collections_mod::deque_pop_len(cur_len.max(0))
}

#[no_mangle]
pub extern "C" fn py_col_count_occurrences_i32(items: *const i32, len: usize, target: i32) -> i32 {
    if items.is_null() || len == 0 {
        return 0;
    }
    let v = unsafe { std::slice::from_raw_parts(items, len) }.to_vec();
    collections_mod::count_occurrences_i64(&v, target)
}

#[no_mangle]
pub extern "C" fn py_col_most_common_indices(
    counts: *const i32,
    len: usize,
    k: i32,
    out: *mut i32,
) -> usize {
    if counts.is_null() || out.is_null() || len == 0 || k <= 0 {
        return 0;
    }
    let v = unsafe { std::slice::from_raw_parts(counts, len) }.to_vec();
    let idxs = collections_mod::most_common_indices(&v, k);
    let n = idxs.len().min(len);
    unsafe {
        ptr::copy_nonoverlapping(idxs.as_ptr(), out, n);
    }
    n
}

// ──────────────────────────────────────────────────────────────────────────
// Itertools helpers backed by transpiled Static Python `itertools_mod`
// ──────────────────────────────────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_iter_islice_len(n: i32, start: i32, stop: i32, step: i32) -> i32 {
    if step <= 0 || n < 0 || start < 0 || stop < 0 {
        return 0;
    }
    itertools_mod::islice_len(n, start, stop, step)
}

#[no_mangle]
pub extern "C" fn py_iter_chain_i32(
    a: *const i32,
    alen: usize,
    b: *const i32,
    blen: usize,
    out: *mut i32,
) -> usize {
    if out.is_null() {
        return 0;
    }
    let va = if a.is_null() || alen == 0 {
        vec![]
    } else {
        unsafe { std::slice::from_raw_parts(a, alen) }.to_vec()
    };
    let vb = if b.is_null() || blen == 0 {
        vec![]
    } else {
        unsafe { std::slice::from_raw_parts(b, blen) }.to_vec()
    };
    let res = itertools_mod::chain_i64(&va, &vb);
    unsafe {
        ptr::copy_nonoverlapping(res.as_ptr(), out, res.len());
    }
    res.len()
}

#[no_mangle]
pub extern "C" fn py_iter_product_count(sizes: *const i32, len: usize) -> i64 {
    if len == 0 {
        return 1;
    }
    if sizes.is_null() {
        return 0;
    }
    let slice = unsafe { std::slice::from_raw_parts(sizes, len) };
    let mut total: i64 = 1;
    for &s in slice {
        total = total.saturating_mul(s as i64);
    }
    total
}

#[no_mangle]
pub extern "C" fn py_iter_product_coords(
    sizes: *const i32,
    len: usize,
    idx: i64,
    out: *mut i32,
) -> c_int {
    if len == 0 {
        return 0;
    }
    if sizes.is_null() || out.is_null() || idx < 0 {
        return -1;
    }
    let slice = unsafe { std::slice::from_raw_parts(sizes, len) };
    if idx <= i32::MAX as i64 {
        let sv = slice.to_vec();
        let coords = itertools_mod::product_coords_i64(&sv, idx as i32);
        unsafe {
            ptr::copy_nonoverlapping(coords.as_ptr(), out, len);
        }
        return 0;
    }
    let mut rem = idx;
    let out_slice = unsafe { std::slice::from_raw_parts_mut(out, len) };
    for i in (0..len).rev() {
        let sz = slice[i] as i64;
        if sz == 0 {
            out_slice[i] = 0;
        } else {
            out_slice[i] = (rem % sz) as i32;
            rem /= sz;
        }
    }
    0
}

#[no_mangle]
pub extern "C" fn py_iter_combinations_count(n: i32, r: i32) -> i64 {
    if n < 0 || r < 0 || r > n {
        return 0;
    }
    if r == 0 || r == n {
        return 1;
    }
    itertools_mod::combinations_count(n, r) as i64
}

#[no_mangle]
pub extern "C" fn py_iter_combinations_next(indices: *mut i32, n: i32, r: i32) -> c_int {
    if indices.is_null() || r <= 0 || r > n {
        return 0;
    }
    let slice = unsafe { std::slice::from_raw_parts_mut(indices, r as usize) };
    let v = slice.to_vec();
    let nxt = itertools_mod::combinations_next_i64(&v, n, r);
    if nxt.is_empty() {
        return 0;
    }
    slice.copy_from_slice(&nxt);
    1
}

#[no_mangle]
pub extern "C" fn py_iter_permutations_count(n: i32, r: i32) -> i64 {
    if n < 0 || r < 0 || r > n {
        return 0;
    }
    itertools_mod::permutations_count(n, r) as i64
}

#[no_mangle]
pub extern "C" fn py_iter_permutations_next(indices: *mut i32, n: i32, r: i32) -> c_int {
    if indices.is_null() || r <= 0 || r > n {
        return 0;
    }
    let slice = unsafe { std::slice::from_raw_parts_mut(indices, r as usize) };
    let v = slice.to_vec();
    let nxt = itertools_mod::permutations_next_i64(&v, n, r);
    if nxt.is_empty() {
        return 0;
    }
    slice.copy_from_slice(&nxt);
    1
}

#[no_mangle]
pub extern "C" fn py_iter_groupby_runs(keys: *const i32, len: usize) -> ByteBuf {
    if keys.is_null() || len == 0 {
        return ByteBuf::empty();
    }
    let v = unsafe { std::slice::from_raw_parts(keys, len) }.to_vec();
    let triples = itertools_mod::groupby_runs_i64(&v);
    let mut bytes = Vec::with_capacity(triples.len() * 4);
    for t in triples {
        bytes.extend_from_slice(&t.to_le_bytes());
    }
    ByteBuf::from_vec(bytes)
}

// ──────────────────────────────────────────────────────────────────────────
// Functools helpers backed by transpiled Static Python `functools_mod`
// ──────────────────────────────────────────────────────────────────────────

pub struct PyLruTracker {
    order: Vec<i32>,
    maxsize: i32,
    hits: u64,
    misses: u64,
}

#[no_mangle]
pub extern "C" fn py_func_lru_new(maxsize: i32) -> *mut PyLruTracker {
    let cap = maxsize.max(0);
    Box::into_raw(Box::new(PyLruTracker {
        order: Vec::with_capacity(cap.min(1024) as usize),
        maxsize: cap,
        hits: 0,
        misses: 0,
    }))
}

#[no_mangle]
pub extern "C" fn py_func_lru_free(ptr: *mut PyLruTracker) {
    if !ptr.is_null() {
        unsafe {
            let _ = Box::from_raw(ptr);
        }
    }
}

#[no_mangle]
pub extern "C" fn py_func_lru_clear(ptr: *mut PyLruTracker) {
    if ptr.is_null() {
        return;
    }
    unsafe {
        (*ptr).order.clear();
        (*ptr).hits = 0;
        (*ptr).misses = 0;
    }
}

/// Access `key_id` in the LRU tracker.
/// Returns:
///   0 = HIT (moved to MRU)
///   1 = MISS without eviction (inserted at MRU)
///   2 = MISS with eviction (evicted LRU id written to `*evicted_out`)
#[no_mangle]
pub extern "C" fn py_func_lru_access(
    ptr: *mut PyLruTracker,
    key_id: i32,
    evicted_out: *mut i32,
) -> c_int {
    if ptr.is_null() {
        return 1;
    }
    let tr = unsafe { &mut *ptr };
    if tr.maxsize == 0 {
        tr.misses += 1;
        return 1;
    }
    let idx = functools_mod::lru_find_key(&tr.order, key_id);
    let found = (idx as usize) < tr.order.len();
    if found {
        tr.hits += 1;
        tr.order = functools_mod::lru_touch(&tr.order, idx);
        return 0;
    }
    tr.misses += 1;
    let will_evict = functools_mod::lru_will_evict(&tr.order, key_id, tr.maxsize);
    let evicted = if will_evict && !tr.order.is_empty() {
        tr.order[0]
    } else {
        -1
    };
    tr.order = functools_mod::lru_insert(&tr.order, key_id, tr.maxsize);
    if will_evict {
        if !evicted_out.is_null() {
            unsafe {
                *evicted_out = evicted;
            }
        }
        return 2;
    }
    1
}

#[no_mangle]
pub extern "C" fn py_func_lru_hits(ptr: *const PyLruTracker) -> u64 {
    if ptr.is_null() {
        return 0;
    }
    unsafe { (*ptr).hits }
}

#[no_mangle]
pub extern "C" fn py_func_lru_misses(ptr: *const PyLruTracker) -> u64 {
    if ptr.is_null() {
        return 0;
    }
    unsafe { (*ptr).misses }
}

#[no_mangle]
pub extern "C" fn py_func_lru_size(ptr: *const PyLruTracker) -> usize {
    if ptr.is_null() {
        return 0;
    }
    unsafe { (*ptr).order.len() }
}

#[no_mangle]
pub extern "C" fn py_func_reduce_sum_i32(items: *const i32, len: usize, init: i32) -> i32 {
    if items.is_null() || len == 0 {
        return init;
    }
    let v = unsafe { std::slice::from_raw_parts(items, len) }.to_vec();
    functools_mod::reduce_sum_i64(&v, init)
}

#[no_mangle]
pub extern "C" fn py_func_reduce_prod_i32(items: *const i32, len: usize, init: i32) -> i32 {
    if items.is_null() || len == 0 {
        return init;
    }
    let v = unsafe { std::slice::from_raw_parts(items, len) }.to_vec();
    functools_mod::reduce_prod_i64(&v, init)
}

#[no_mangle]
pub extern "C" fn py_func_reduce_max_i32(items: *const i32, len: usize, init: i32) -> i32 {
    if items.is_null() || len == 0 {
        return init;
    }
    let v = unsafe { std::slice::from_raw_parts(items, len) }.to_vec();
    functools_mod::reduce_max_i64(&v, init)
}
