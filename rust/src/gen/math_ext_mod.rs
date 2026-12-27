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
pub fn abs_i64(x: i64) -> i64 {
    let zero: i64 = 0;
    return if x >= zero { x } else { (zero - x) };
}

pub fn _cmp_tag(a: i64, b: i64) -> i32 {
    if a < b {
        return 1;
    }
    if a > b {
        return 2;
    }
    return 0;
}

pub fn _floor_div_q(a: i64, b: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    if b == zero {
        return zero;
    }
    let q: i64 = (a / b);
    let r: i64 = (a - (q * b));
    let mut adj: i64 = zero;
    if r != zero {
        let r_pos: i64 = if r > zero { one } else { zero };
        let b_pos: i64 = if b > zero { one } else { zero };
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

pub fn _floor_div_r(a: i64, b: i64) -> i64 {
    let zero: i64 = 0;
    if b == zero {
        return zero;
    }
    let q: i64 = _floor_div_q(a, b);
    return (a - (q * b));
}

pub fn gcd_nat(a: i64, b: i64) -> i64 {
    let zero: i64 = 0;
    let mut x: i64 = abs_i64(a);
    let mut y: i64 = abs_i64(b);
    while y != zero {
        let r: i64 = (x % y);
        x = y;
        y = r;
    }
    return x;
}

pub fn lcm_nat(a: i64, b: i64) -> i64 {
    let zero: i64 = 0;
    if a == zero {
        return zero;
    }
    if b == zero {
        return zero;
    }
    let ax: i64 = abs_i64(a);
    let bx: i64 = abs_i64(b);
    let g: i64 = gcd_nat(ax, bx);
    return ((ax / g) * bx);
}

pub fn factorial_nat(n: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    if n < zero {
        return zero;
    }
    let mut res: i64 = one;
    let mut i: i64 = 2;
    while i <= n {
        res *= i;
        i += one;
    }
    return res;
}

pub fn comb_nat(n: i64, k: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    if n < zero {
        return zero;
    }
    if k < zero {
        return zero;
    }
    if k > n {
        return zero;
    }
    let mut kk: i64 = k;
    if kk > (n - kk) {
        kk = (n - kk);
    }
    if kk == zero {
        return one;
    }
    let mut res: i64 = one;
    let mut i: i64 = one;
    while i <= kk {
        let num: i64 = ((n - kk) + i);
        let g1: i64 = gcd_nat(res, i);
        let res_s: i64 = (res / g1);
        let i_s: i64 = (i / g1);
        let num_s: i64 = (num / i_s);
        res = (res_s * num_s);
        i += one;
    }
    return res;
}

pub fn perm_nat(n: i64, k: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    if n < zero {
        return zero;
    }
    if k < zero {
        return zero;
    }
    if k > n {
        return zero;
    }
    let mut res: i64 = one;
    let mut i: i64 = zero;
    while i < k {
        res *= (n - i);
        i += one;
    }
    return res;
}

pub fn frac_reduce_num(num: i64, den: i64) -> i64 {
    let zero: i64 = 0;
    if den == zero {
        return zero;
    }
    if num == zero {
        return zero;
    }
    let g: i64 = gcd_nat(num, den);
    let mut n: i64 = (num / g);
    if den < zero {
        n = (zero - n);
    }
    return n;
}

pub fn frac_reduce_den(num: i64, den: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    if den == zero {
        return zero;
    }
    if num == zero {
        return one;
    }
    let g: i64 = gcd_nat(num, den);
    let mut d: i64 = (den / g);
    if d < zero {
        d = (zero - d);
    }
    return d;
}

pub fn frac_add_num(n1: i64, d1: i64, n2: i64, d2: i64) -> i64 {
    let zero: i64 = 0;
    if d1 == zero {
        return zero;
    }
    if d2 == zero {
        return zero;
    }
    let g: i64 = gcd_nat(d1, d2);
    let num: i64 = ((n1 * (d2 / g)) + (n2 * (d1 / g)));
    let den: i64 = ((d1 / g) * d2);
    return frac_reduce_num(num, den);
}

pub fn frac_add_den(n1: i64, d1: i64, n2: i64, d2: i64) -> i64 {
    let zero: i64 = 0;
    if d1 == zero {
        return zero;
    }
    if d2 == zero {
        return zero;
    }
    let g: i64 = gcd_nat(d1, d2);
    let num: i64 = ((n1 * (d2 / g)) + (n2 * (d1 / g)));
    let den: i64 = ((d1 / g) * d2);
    return frac_reduce_den(num, den);
}

pub fn frac_mul_num(n1: i64, d1: i64, n2: i64, d2: i64) -> i64 {
    let zero: i64 = 0;
    if d1 == zero {
        return zero;
    }
    if d2 == zero {
        return zero;
    }
    let g1: i64 = gcd_nat(n1, d2);
    let g2: i64 = gcd_nat(n2, d1);
    let num: i64 = ((n1 / g1) * (n2 / g2));
    let den: i64 = ((d1 / g2) * (d2 / g1));
    return frac_reduce_num(num, den);
}

pub fn frac_mul_den(n1: i64, d1: i64, n2: i64, d2: i64) -> i64 {
    let zero: i64 = 0;
    if d1 == zero {
        return zero;
    }
    if d2 == zero {
        return zero;
    }
    let g1: i64 = gcd_nat(n1, d2);
    let g2: i64 = gcd_nat(n2, d1);
    let num: i64 = ((n1 / g1) * (n2 / g2));
    let den: i64 = ((d1 / g2) * (d2 / g1));
    return frac_reduce_den(num, den);
}

pub fn dec_pow10_u64(exp: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    let ten: i64 = 10;
    if exp < zero {
        return zero;
    }
    let mut res: i64 = one;
    let mut i: i64 = zero;
    while i < exp {
        res *= ten;
        i += one;
    }
    return res;
}

pub fn dec_round_half_even(num: i64, den: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    let two: i64 = 2;
    if den <= zero {
        return zero;
    }
    let q: i64 = _floor_div_q(num, den);
    let r: i64 = (num - (q * den));
    let parity: i64 = _floor_div_r(q, two);
    return match _cmp_tag((two * r), den) {
        1 => q,
        2 => (q + one),
        _ => match parity {
            0 => q,
            _ => (q + one),
        },
    };
}

pub fn dec_round_half_up(num: i64, den: i64) -> i64 {
    let zero: i64 = 0;
    let one: i64 = 1;
    let two: i64 = 2;
    if den <= zero {
        return zero;
    }
    let neg: bool = num < zero;
    let anum: i64 = if neg { (zero - num) } else { num };
    let q: i64 = (anum / den);
    let r: i64 = (anum - (q * den));
    let rounded: i64 = if (two * r) >= den { (q + one) } else { q };
    return if neg { (zero - rounded) } else { rounded };
}

pub fn abs_i64_nonneg_cases() -> bool {
    return abs_i64((0 - 7)) == 7 && abs_i64(7) == 7 && abs_i64(0) == 0 && abs_i64((0 - 100)) >= 0;
}

pub fn gcd_symmetry_and_values() -> bool {
    return gcd_nat(0, 0) == 0
        && gcd_nat(0, 7) == 7
        && gcd_nat(7, 0) == 7
        && gcd_nat(48, 18) == 6
        && gcd_nat(18, 48) == 6
        && gcd_nat((0 - 48), 18) == 6
        && gcd_nat(48, (0 - 18)) == 6
        && gcd_nat((0 - 48), (0 - 18)) == 6
        && gcd_nat(17, 13) == 1;
}

pub fn gcd_divisibility() -> bool {
    return gcd_nat(48, 18) > 0
        && (48 % gcd_nat(48, 18)) == 0
        && (18 % gcd_nat(48, 18)) == 0
        && gcd_nat(105, 45) > 0
        && (105 % gcd_nat(105, 45)) == 0
        && (45 % gcd_nat(105, 45)) == 0;
}

pub fn lcm_identity() -> bool {
    return lcm_nat(0, 5) == 0
        && lcm_nat(5, 0) == 0
        && lcm_nat(4, 6) == 12
        && lcm_nat(6, 4) == 12
        && (lcm_nat(4, 6) * gcd_nat(4, 6)) == 24
        && lcm_nat((0 - 12), 18) == 36
        && (lcm_nat(12, 18) * gcd_nat(12, 18)) == 216;
}

pub fn factorial_values() -> bool {
    return factorial_nat(0) == 1
        && factorial_nat(1) == 1
        && factorial_nat(5) == 120
        && factorial_nat(6) == 720
        && factorial_nat(10) == 3628800;
}

pub fn comb_pascal_and_bounds() -> bool {
    return comb_nat(5, 0) == 1
        && comb_nat(5, 5) == 1
        && comb_nat(5, 6) == 0
        && comb_nat(5, (0 - 1)) == 0
        && comb_nat(6, 2) == comb_nat(6, 4)
        && comb_nat(6, 3) == (comb_nat(5, 2) + comb_nat(5, 3))
        && comb_nat(7, 3) == (comb_nat(6, 2) + comb_nat(6, 3))
        && comb_nat(10, 3) == 120;
}

pub fn perm_values_and_identity() -> bool {
    return perm_nat(5, 0) == 1
        && perm_nat(5, 5) == factorial_nat(5)
        && perm_nat(5, 6) == 0
        && perm_nat(6, 3) == (comb_nat(6, 3) * factorial_nat(3))
        && perm_nat(10, 3) == 720;
}

pub fn frac_canonical_form() -> bool {
    return frac_reduce_num(6, (0 - 8)) == (0 - 3)
        && frac_reduce_den(6, (0 - 8)) == 4
        && frac_reduce_num((0 - 6), (0 - 8)) == 3
        && frac_reduce_den((0 - 6), (0 - 8)) == 4
        && frac_reduce_num(0, (0 - 5)) == 0
        && frac_reduce_den(0, (0 - 5)) == 1
        && gcd_nat(frac_reduce_num(12, 18), frac_reduce_den(12, 18)) == 1
        && frac_add_num(1, 2, 1, 3) == 5
        && frac_add_den(1, 2, 1, 3) == 6
        && frac_add_num(1, 6, 1, 3) == 1
        && frac_add_den(1, 6, 1, 3) == 2
        && frac_mul_num(2, 3, 3, 4) == 1
        && frac_mul_den(2, 3, 3, 4) == 2
        && frac_mul_num((0 - 2), 3, 3, 5) == (0 - 2)
        && frac_mul_den((0 - 2), 3, 3, 5) == 5;
}

pub fn dec_pow10_values() -> bool {
    return dec_pow10_u64(0) == 1
        && dec_pow10_u64(1) == 10
        && dec_pow10_u64(3) == 1000
        && dec_pow10_u64(6) == 1000000;
}

pub fn dec_round_half_even_ties() -> bool {
    return dec_round_half_even(5, 2) == 2
        && dec_round_half_even(7, 2) == 4
        && dec_round_half_even((0 - 5), 2) == (0 - 2)
        && dec_round_half_even((0 - 7), 2) == (0 - 4)
        && dec_round_half_even(1, 2) == 0
        && dec_round_half_even(3, 2) == 2
        && dec_round_half_even(25, 10) == 2
        && dec_round_half_even(35, 10) == 4
        && dec_round_half_even(26, 10) == 3
        && dec_round_half_even(24, 10) == 2;
}

pub fn dec_round_half_up_ties() -> bool {
    return dec_round_half_up(5, 2) == 3
        && dec_round_half_up(7, 2) == 4
        && dec_round_half_up((0 - 5), 2) == (0 - 3)
        && dec_round_half_up((0 - 7), 2) == (0 - 4)
        && dec_round_half_up(24, 10) == 2
        && dec_round_half_up(25, 10) == 3
        && dec_round_half_up((0 - 25), 10) == (0 - 3)
        && dec_round_half_up((0 - 24), 10) == (0 - 2);
}
