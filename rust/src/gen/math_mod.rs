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

pub type NonNeg = i32;
pub type PosInt = i32;
pub fn clamp_nonneg(n: i32) -> i32 {
    let mut out: i32 = n;
    if n < 0 {
        out = 0;
    }
    return out;
}

pub fn isqrt_nat(n: i32) -> i32 {
    let mut i: i32 = 0;
    while ((i + 1) * (i + 1)) <= n {
        i += 1;
    }
    return i;
}

pub fn abs_f64(x: f64) -> f64 {
    if x < 0.0 {
        return -(x);
    }
    return x;
}

pub fn max_f64(a: f64, b: f64) -> f64 {
    if a >= b {
        return a;
    }
    return b;
}

pub fn isclose_f64(a: f64, b: f64, rel_tol: f64, abs_tol: f64) -> bool {
    if a == b {
        return true;
    }
    let diff: f64 = abs_f64((a - b));
    let scale: f64 = max_f64(abs_f64(a), abs_f64(b));
    let tol: f64 = max_f64((rel_tol * scale), abs_tol);
    return diff <= tol;
}

pub fn isqrt_of_0() -> bool {
    return isqrt_nat(0) == 0;
}

pub fn isqrt_of_1() -> bool {
    return isqrt_nat(1) == 1;
}

pub fn isqrt_of_9() -> bool {
    return isqrt_nat(9) == 3;
}

pub fn isqrt_of_15() -> bool {
    return isqrt_nat(15) == 3;
}

pub fn isqrt_of_16() -> bool {
    return isqrt_nat(16) == 4;
}

pub fn clamp_nonneg_neg(n: i32) -> bool {
    return clamp_nonneg(n) >= 0;
}
