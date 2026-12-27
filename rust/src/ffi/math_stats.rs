use crate::gen::{math_ext_mod, stats_mod};

// ── Extended Math FFI (py_math_*) ────────────────────────────────────────────

/// Returns gcd(a, b) >= 0, or -1 if either argument is i64::MIN (overflow guard).
#[no_mangle]
pub extern "C" fn py_math_gcd(a: i64, b: i64) -> i64 {
    if a == i64::MIN || b == i64::MIN {
        return -1;
    }
    math_ext_mod::gcd_nat(a, b)
}

/// Returns lcm(a, b) >= 0, or -1 on overflow / i64::MIN.
#[no_mangle]
pub extern "C" fn py_math_lcm(a: i64, b: i64) -> i64 {
    if a == 0 || b == 0 {
        return 0;
    }
    if a == i64::MIN || b == i64::MIN {
        return -1;
    }
    let ax = a.abs();
    let bx = b.abs();
    let g = math_ext_mod::gcd_nat(ax, bx);
    let q = ax / g;
    match q.checked_mul(bx) {
        Some(_) => math_ext_mod::lcm_nat(a, b),
        None => -1,
    }
}

/// Returns n! for 0 <= n <= 20, or -1 if n < 0 or result overflows i64.
#[no_mangle]
pub extern "C" fn py_math_factorial(n: i64) -> i64 {
    if !(0..=20).contains(&n) {
        return -1;
    }
    math_ext_mod::factorial_nat(n)
}

/// Returns C(n, k) >= 0 if it fits in i64 without intermediate overflow, else -1.
#[no_mangle]
pub extern "C" fn py_math_comb(n: i64, k: i64) -> i64 {
    if n < 0 || k < 0 {
        return -1;
    }
    if k > n {
        return 0;
    }
    let kk = k.min(n - k);
    if kk == 0 {
        return 1;
    }
    // Pre-check using checked arithmetic so verified comb_nat never overflows.
    let mut res: i64 = 1;
    let mut i: i64 = 1;
    while i <= kk {
        let num = match (n - kk).checked_add(i) {
            Some(v) => v,
            None => return -1,
        };
        let g1 = math_ext_mod::gcd_nat(res, i);
        let res_s = res / g1;
        let i_s = i / g1;
        let num_s = num / i_s;
        res = match res_s.checked_mul(num_s) {
            Some(v) => v,
            None => return -1,
        };
        i += 1;
    }
    math_ext_mod::comb_nat(n, k)
}

/// Returns P(n, k) >= 0 if it fits in i64 without overflow, else -1.
#[no_mangle]
pub extern "C" fn py_math_perm(n: i64, k: i64) -> i64 {
    if n < 0 || k < 0 {
        return -1;
    }
    if k > n {
        return 0;
    }
    let mut res: i64 = 1;
    let mut i: i64 = 0;
    while i < k {
        let factor = n - i;
        res = match res.checked_mul(factor) {
            Some(v) => v,
            None => return -1,
        };
        i += 1;
    }
    math_ext_mod::perm_nat(n, k)
}

#[no_mangle]
pub extern "C" fn py_math_log(x: f64) -> f64 {
    x.ln()
}

#[no_mangle]
pub extern "C" fn py_math_log2(x: f64) -> f64 {
    x.log2()
}

#[no_mangle]
pub extern "C" fn py_math_log10(x: f64) -> f64 {
    x.log10()
}

#[no_mangle]
pub extern "C" fn py_math_exp(x: f64) -> f64 {
    x.exp()
}

#[no_mangle]
pub extern "C" fn py_math_isnan(x: f64) -> i32 {
    if x.is_nan() {
        1
    } else {
        0
    }
}

#[no_mangle]
pub extern "C" fn py_math_isinf(x: f64) -> i32 {
    if x.is_infinite() {
        1
    } else {
        0
    }
}

// ── Exact Rational (Fraction) FFI (py_frac_*) ────────────────────────────────

#[no_mangle]
pub extern "C" fn py_frac_reduce(
    num: i64,
    den: i64,
    out_num: *mut i64,
    out_den: *mut i64,
) -> i32 {
    if out_num.is_null() || out_den.is_null() || den == 0 {
        return -1;
    }
    if num == i64::MIN || den == i64::MIN {
        return -1;
    }
    let rn = math_ext_mod::frac_reduce_num(num, den);
    let rd = math_ext_mod::frac_reduce_den(num, den);
    unsafe {
        *out_num = rn;
        *out_den = rd;
    }
    0
}

#[no_mangle]
pub extern "C" fn py_frac_add(
    n1: i64,
    d1: i64,
    n2: i64,
    d2: i64,
    out_num: *mut i64,
    out_den: *mut i64,
) -> i32 {
    if out_num.is_null() || out_den.is_null() || d1 == 0 || d2 == 0 {
        return -1;
    }
    if n1 == i64::MIN || d1 == i64::MIN || n2 == i64::MIN || d2 == i64::MIN {
        return -1;
    }
    let g = math_ext_mod::gcd_nat(d1, d2);
    let p1 = match n1.checked_mul(d2 / g) {
        Some(v) => v,
        None => return -1,
    };
    let p2 = match n2.checked_mul(d1 / g) {
        Some(v) => v,
        None => return -1,
    };
    let num = match p1.checked_add(p2) {
        Some(v) => v,
        None => return -1,
    };
    let den = match (d1 / g).checked_mul(d2) {
        Some(v) => v,
        None => return -1,
    };
    if num == i64::MIN || den == i64::MIN {
        return -1;
    }
    let rn = math_ext_mod::frac_add_num(n1, d1, n2, d2);
    let rd = math_ext_mod::frac_add_den(n1, d1, n2, d2);
    unsafe {
        *out_num = rn;
        *out_den = rd;
    }
    0
}

#[no_mangle]
pub extern "C" fn py_frac_mul(
    n1: i64,
    d1: i64,
    n2: i64,
    d2: i64,
    out_num: *mut i64,
    out_den: *mut i64,
) -> i32 {
    if out_num.is_null() || out_den.is_null() || d1 == 0 || d2 == 0 {
        return -1;
    }
    if n1 == i64::MIN || d1 == i64::MIN || n2 == i64::MIN || d2 == i64::MIN {
        return -1;
    }
    let g1 = math_ext_mod::gcd_nat(n1, d2);
    let g2 = math_ext_mod::gcd_nat(n2, d1);
    let num = match (n1 / g1).checked_mul(n2 / g2) {
        Some(v) => v,
        None => return -1,
    };
    let den = match (d1 / g2).checked_mul(d2 / g1) {
        Some(v) => v,
        None => return -1,
    };
    if num == i64::MIN || den == i64::MIN {
        return -1;
    }
    let rn = math_ext_mod::frac_mul_num(n1, d1, n2, d2);
    let rd = math_ext_mod::frac_mul_den(n1, d1, n2, d2);
    unsafe {
        *out_num = rn;
        *out_den = rd;
    }
    0
}

// ── Decimal Fixed-Point FFI (py_dec_*) ───────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_dec_pow10(exp: i64) -> i64 {
    if !(0..=18).contains(&exp) {
        return -1;
    }
    math_ext_mod::dec_pow10_u64(exp)
}

#[no_mangle]
pub extern "C" fn py_dec_round_half_even(num: i64, den: i64) -> i64 {
    if den <= 0 || num == i64::MIN || den > (i64::MAX / 2) {
        return 0;
    }
    math_ext_mod::dec_round_half_even(num, den)
}

#[no_mangle]
pub extern "C" fn py_dec_round_half_up(num: i64, den: i64) -> i64 {
    if den <= 0 || num == i64::MIN || den > (i64::MAX / 2) {
        return 0;
    }
    math_ext_mod::dec_round_half_up(num, den)
}

// ── Statistics FFI (py_stats_*) ──────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_stats_mean(ptr: *const f64, len: usize, out: *mut f64) -> i32 {
    if ptr.is_null() || out.is_null() || len == 0 {
        return -1;
    }
    let xs = unsafe { std::slice::from_raw_parts(ptr, len) }.to_vec();
    let val = stats_mod::mean_f64(&xs);
    unsafe {
        *out = val;
    }
    0
}

#[no_mangle]
pub extern "C" fn py_stats_variance(
    ptr: *const f64,
    len: usize,
    ddof: i32,
    out: *mut f64,
) -> i32 {
    if ptr.is_null() || out.is_null() || ddof < 0 || (len as i64) <= (ddof as i64) {
        return -1;
    }
    let xs = unsafe { std::slice::from_raw_parts(ptr, len) }.to_vec();
    let val = stats_mod::variance_f64(&xs, ddof);
    unsafe {
        *out = val;
    }
    0
}

#[no_mangle]
pub extern "C" fn py_stats_stdev(
    ptr: *const f64,
    len: usize,
    ddof: i32,
    out: *mut f64,
) -> i32 {
    if ptr.is_null() || out.is_null() || ddof < 0 || (len as i64) <= (ddof as i64) {
        return -1;
    }
    let xs = unsafe { std::slice::from_raw_parts(ptr, len) }.to_vec();
    let val = stats_mod::variance_f64(&xs, ddof).sqrt();
    unsafe {
        *out = val;
    }
    0
}

#[no_mangle]
pub extern "C" fn py_stats_median(ptr: *const f64, len: usize, out: *mut f64) -> i32 {
    if ptr.is_null() || out.is_null() || len == 0 {
        return -1;
    }
    let xs = unsafe { std::slice::from_raw_parts(ptr, len) }.to_vec();
    let val = stats_mod::median_f64(&xs);
    unsafe {
        *out = val;
    }
    0
}

#[no_mangle]
pub extern "C" fn py_stats_mode_index_i64(ptr: *const i64, len: usize, out: *mut i64) -> i32 {
    if ptr.is_null() || out.is_null() || len == 0 {
        return -1;
    }
    let xs = unsafe { std::slice::from_raw_parts(ptr, len) }.to_vec();
    let idx = stats_mod::mode_index_i64(&xs);
    if idx < 0 {
        return -1;
    }
    unsafe {
        *out = idx;
    }
    0
}
