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

pub type PosInt = i32;
pub type NonEmptyLen = i32;
pub fn lcg_step_pm(state: i32) -> i32 {
    let m: i32 = 2147483647;
    let a: i32 = 48271;
    let q: i32 = 44488;
    let r: i32 = 3399;
    let mut s: i32 = (state % m);
    if s <= 0 {
        s = 1;
    }
    let hi: i32 = (s / q);
    let lo: i32 = (s % q);
    let p: i32 = (a * lo);
    let t: i32 = (r * hi);
    if p > t {
        return (p - t);
    }
    return ((m - t) + p);
}

pub fn bounded_rand(raw: i32, span: i32) -> i32 {
    let rem: i32 = (raw % span);
    let out: i32 = if rem >= span { 0 } else { rem };
    return out;
}

pub fn randint_from_raw(lo: i32, hi: i32, raw: i32) -> i32 {
    let span: i32 = ((hi - lo) + 1);
    let rem: i32 = (raw % span);
    let offset: i32 = if rem >= span { 0 } else { rem };
    let out: i32 = (lo + offset);
    return out;
}

pub fn is_in_range(val: i32, lo: i32, hi: i32) -> bool {
    return lo <= val && val <= hi;
}

pub fn lcg_step_1_val() -> bool {
    return lcg_step_pm(1) == 48271;
}

pub fn lcg_step_zero_recovers() -> bool {
    return lcg_step_pm(0) == 48271;
}

pub fn bounded_rand_example() -> bool {
    return bounded_rand(17, 5) == 2;
}

pub fn randint_from_raw_example() -> bool {
    return randint_from_raw(10, 15, 7) == 11;
}

pub fn randint_example_in_bounds() -> bool {
    return is_in_range(randint_from_raw(1, 6, 13), 1, 6) == true;
}
