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

pub type PosInt = i32;
pub type NonNeg = i32;
pub type NonZero = i32;
pub fn require_pos(x: PosInt) -> i32 {
    return x as i32;
}

pub fn abs_i64(x: i64) -> i64 {
    if x >= (0 as i64) {
        return x;
    } else {
        return -(x);
    }
}

pub fn min_i64(a: i64, b: i64) -> i64 {
    if a <= b {
        return a;
    } else {
        return b;
    }
}

pub fn max_i64(a: i64, b: i64) -> i64 {
    if a >= b {
        return a;
    } else {
        return b;
    }
}

pub fn sum_i64(xs: &Vec<i64>) -> i64 {
    let mut total: i64 = 0;
    let mut i: i32 = 0;
    while i < (xs.len() as i32 as i32) {
        let v: i64 = xs[i as usize];
        total += v;
        i += 1;
    }
    return total;
}

pub fn divmod_q(a: i64, b: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    if b == zero {
        return zero;
    }
    let q: i64 = (a / b);
    let r: i64 = (a - (q * b));
    let mut adj: i64 = 0;
    if r != zero {
        let r_pos: i64 = if r > zero { 1 } else { 0 };
        let b_pos: i64 = if b > zero { 1 } else { 0 };
        adj = match r_pos {
            0 => match b_pos {
                1 => one,
                _ => zero,
            },
            _ => match b_pos {
                0 => one,
                _ => zero,
            },
        };
    }
    return (q - adj);
}

pub fn divmod_r(a: i64, b: i64) -> i64 {
    let zero: i64 = 0;
    if b == zero {
        return zero;
    }
    let q: i64 = divmod_q(a, b);
    let r: i64 = (a - (q * b));
    return r;
}

pub fn pow_i64(base: i64, exp: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    let two: i64 = 2;
    let mut res: i64 = one;
    let mut cur: i64 = base;
    let mut e: i64 = exp;
    while e > zero {
        if (e % two) == one {
            res *= cur;
        }
        cur *= cur;
        e /= two;
    }
    return res;
}

pub fn pow_mod_i64(base: i64, exp: i64, modulus: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    let two: i64 = 2;
    if modulus <= zero {
        return zero;
    }
    if modulus == one {
        return zero;
    }
    let mut res: i64 = one;
    let mut cur: i64 = divmod_r(base, modulus);
    let mut e: i64 = exp;
    while e > zero {
        if (e % two) == one {
            let prod: i64 = (res * cur);
            res = divmod_r(prod, modulus);
        }
        let sq: i64 = (cur * cur);
        cur = divmod_r(sq, modulus);
        e /= two;
    }
    return res;
}

pub fn round_half_even_i64(num: i64, den: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    let two: i64 = 2;
    if den <= zero {
        return zero;
    }
    let q: i64 = divmod_q(num, den);
    let r: i64 = (num - (q * den));
    let twice_r: i64 = (two * r);
    let mut cmp_tag: i64 = 0;
    if twice_r < den {
        cmp_tag = 1;
    } else {
        if twice_r > den {
            cmp_tag = 2;
        }
    }
    let parity: i64 = divmod_r(q, two);
    return match cmp_tag {
        1 => q,
        2 => (q + one),
        _ => match parity {
            0 => q,
            _ => (q + one),
        },
    };
}

pub fn abs_nonneg_cases() -> bool {
    return abs_i64((0 - 7)) == 7 && abs_i64(7) == 7 && abs_i64(0) == 0 && abs_i64((0 - 100)) >= 0;
}

pub fn min_max_ordering() -> bool {
    return min_i64((0 - 5), 3) == (0 - 5)
        && max_i64((0 - 5), 3) == 3
        && min_i64(4, 4) == 4
        && max_i64(4, 4) == 4;
}

pub fn sum_i64_basic() -> bool {
    return sum_i64(&vec![]) == 0 && sum_i64(&vec![1, (0 - 2), 3, 4]) == 6;
}

pub fn divmod_identity_cases() -> bool {
    return divmod_q(7, 3) == 2
        && divmod_r(7, 3) == 1
        && ((divmod_q(7, 3) * 3) + divmod_r(7, 3)) == 7
        && divmod_q((0 - 7), 3) == (0 - 3)
        && divmod_r((0 - 7), 3) == 2
        && ((divmod_q((0 - 7), 3) * 3) + divmod_r((0 - 7), 3)) == (0 - 7)
        && divmod_q(7, (0 - 3)) == (0 - 3)
        && divmod_r(7, (0 - 3)) == (0 - 2)
        && ((divmod_q(7, (0 - 3)) * (0 - 3)) + divmod_r(7, (0 - 3))) == 7
        && divmod_q((0 - 7), (0 - 3)) == 2
        && divmod_r((0 - 7), (0 - 3)) == (0 - 1)
        && ((divmod_q((0 - 7), (0 - 3)) * (0 - 3)) + divmod_r((0 - 7), (0 - 3))) == (0 - 7);
}

pub fn pow_i64_basic() -> bool {
    return pow_i64(2, 0) == 1
        && pow_i64(2, 10) == 1024
        && pow_i64((0 - 3), 3) == (0 - 27)
        && pow_i64((0 - 3), 2) == 9;
}

pub fn pow_mod_i64_basic() -> bool {
    return pow_mod_i64(2, 10, 1000) == 24
        && pow_mod_i64(3, 5, 7) == 5
        && pow_mod_i64(5, 0, 1) == 0;
}

pub fn round_half_even_ties() -> bool {
    return round_half_even_i64(5, 2) == 2
        && round_half_even_i64(7, 2) == 4
        && round_half_even_i64((0 - 5), 2) == (0 - 2)
        && round_half_even_i64((0 - 7), 2) == (0 - 4)
        && round_half_even_i64(1, 2) == 0
        && round_half_even_i64(3, 2) == 2;
}
