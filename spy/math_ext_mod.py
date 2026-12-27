# Verified extended math, exact rational (Fraction), and decimal rounding cores.

from ctypes import c_int64
from typing import Annotated

from py2many.spec import CHECKER
from py2many.theorem import by, lemma

NonNeg = Annotated[int, n -> n >= 0]
PosInt = Annotated[int, n -> n > 0]


def abs_i64(x: c_int64) -> c_int64:
    zero: c_int64 = 0
    return x if x >= zero else zero - x


def _cmp_tag(a: c_int64, b: c_int64) -> int:
    if a < b:
        return 1
    if a > b:
        return 2
    return 0


def _floor_div_q(a: c_int64, b: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    if b == zero:
        return zero
    q: c_int64 = a // b
    r: c_int64 = a - q * b
    adj: c_int64 = zero
    if r != zero:
        r_pos: c_int64 = one if r > zero else zero
        b_pos: c_int64 = one if b > zero else zero
        adj = match r_pos:
            0: match b_pos:
                1: one
                _: zero
            _: match b_pos:
                0: one
                _: zero
    return q - adj


def _floor_div_r(a: c_int64, b: c_int64) -> c_int64:
    zero: c_int64 = 0
    if b == zero:
        return zero
    q: c_int64 = _floor_div_q(a, b)
    return a - q * b


def gcd_nat(a: c_int64, b: c_int64) -> c_int64:
    zero: c_int64 = 0
    x: c_int64 = abs_i64(a)
    y: c_int64 = abs_i64(b)
    while y != zero:
        r: c_int64 = x % y
        x = y
        y = r
    return x


def lcm_nat(a: c_int64, b: c_int64) -> c_int64:
    zero: c_int64 = 0
    if a == zero:
        return zero
    if b == zero:
        return zero
    ax: c_int64 = abs_i64(a)
    bx: c_int64 = abs_i64(b)
    g: c_int64 = gcd_nat(ax, bx)
    return (ax // g) * bx


def factorial_nat(n: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    if n < zero:
        return zero
    res: c_int64 = one
    i: c_int64 = 2
    while i <= n:
        res = res * i
        i = i + one
    return res


def comb_nat(n: c_int64, k: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    if n < zero:
        return zero
    if k < zero:
        return zero
    if k > n:
        return zero
    kk: c_int64 = k
    if kk > n - kk:
        kk = n - kk
    if kk == zero:
        return one
    res: c_int64 = one
    i: c_int64 = one
    while i <= kk:
        num: c_int64 = n - kk + i
        g1: c_int64 = gcd_nat(res, i)
        res_s: c_int64 = res // g1
        i_s: c_int64 = i // g1
        num_s: c_int64 = num // i_s
        res = res_s * num_s
        i = i + one
    return res


def perm_nat(n: c_int64, k: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    if n < zero:
        return zero
    if k < zero:
        return zero
    if k > n:
        return zero
    res: c_int64 = one
    i: c_int64 = zero
    while i < k:
        res = res * (n - i)
        i = i + one
    return res


def frac_reduce_num(num: c_int64, den: c_int64) -> c_int64:
    zero: c_int64 = 0
    if den == zero:
        return zero
    if num == zero:
        return zero
    g: c_int64 = gcd_nat(num, den)
    n: c_int64 = num // g
    if den < zero:
        n = zero - n
    return n


def frac_reduce_den(num: c_int64, den: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    if den == zero:
        return zero
    if num == zero:
        return one
    g: c_int64 = gcd_nat(num, den)
    d: c_int64 = den // g
    if d < zero:
        d = zero - d
    return d


def frac_add_num(n1: c_int64, d1: c_int64, n2: c_int64, d2: c_int64) -> c_int64:
    zero: c_int64 = 0
    if d1 == zero:
        return zero
    if d2 == zero:
        return zero
    g: c_int64 = gcd_nat(d1, d2)
    num: c_int64 = n1 * (d2 // g) + n2 * (d1 // g)
    den: c_int64 = (d1 // g) * d2
    return frac_reduce_num(num, den)


def frac_add_den(n1: c_int64, d1: c_int64, n2: c_int64, d2: c_int64) -> c_int64:
    zero: c_int64 = 0
    if d1 == zero:
        return zero
    if d2 == zero:
        return zero
    g: c_int64 = gcd_nat(d1, d2)
    num: c_int64 = n1 * (d2 // g) + n2 * (d1 // g)
    den: c_int64 = (d1 // g) * d2
    return frac_reduce_den(num, den)


def frac_mul_num(n1: c_int64, d1: c_int64, n2: c_int64, d2: c_int64) -> c_int64:
    zero: c_int64 = 0
    if d1 == zero:
        return zero
    if d2 == zero:
        return zero
    g1: c_int64 = gcd_nat(n1, d2)
    g2: c_int64 = gcd_nat(n2, d1)
    num: c_int64 = (n1 // g1) * (n2 // g2)
    den: c_int64 = (d1 // g2) * (d2 // g1)
    return frac_reduce_num(num, den)


def frac_mul_den(n1: c_int64, d1: c_int64, n2: c_int64, d2: c_int64) -> c_int64:
    zero: c_int64 = 0
    if d1 == zero:
        return zero
    if d2 == zero:
        return zero
    g1: c_int64 = gcd_nat(n1, d2)
    g2: c_int64 = gcd_nat(n2, d1)
    num: c_int64 = (n1 // g1) * (n2 // g2)
    den: c_int64 = (d1 // g2) * (d2 // g1)
    return frac_reduce_den(num, den)


def dec_pow10_u64(exp: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    ten: c_int64 = 10
    if exp < zero:
        return zero
    res: c_int64 = one
    i: c_int64 = zero
    while i < exp:
        res = res * ten
        i = i + one
    return res


def dec_round_half_even(num: c_int64, den: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    two: c_int64 = 2
    if den <= zero:
        return zero
    q: c_int64 = _floor_div_q(num, den)
    r: c_int64 = num - q * den
    parity: c_int64 = _floor_div_r(q, two)
    return match _cmp_tag(two * r, den):
        1: q
        2: q + one
        _: match parity:
            0: q
            _: q + one


def dec_round_half_up(num: c_int64, den: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    two: c_int64 = 2
    if den <= zero:
        return zero
    neg: bool = num < zero
    anum: c_int64 = zero - num if neg else num
    q: c_int64 = anum // den
    r: c_int64 = anum - q * den
    rounded: c_int64 = q + one if two * r >= den else q
    return zero - rounded if neg else rounded


# ── Lean 4 verification lemmas ──────────────────────────────────


@lemma
@by("native_decide")
def abs_i64_nonneg_cases() -> bool:
    return (
        abs_i64(0 - 7) == 7
        and abs_i64(7) == 7
        and abs_i64(0) == 0
        and abs_i64(0 - 100) >= 0
    )


@lemma
@by("native_decide")
def gcd_symmetry_and_values() -> bool:
    return (
        gcd_nat(0, 0) == 0
        and gcd_nat(0, 7) == 7
        and gcd_nat(7, 0) == 7
        and gcd_nat(48, 18) == 6
        and gcd_nat(18, 48) == 6
        and gcd_nat(0 - 48, 18) == 6
        and gcd_nat(48, 0 - 18) == 6
        and gcd_nat(0 - 48, 0 - 18) == 6
        and gcd_nat(17, 13) == 1
    )


@lemma
@by("native_decide")
def gcd_divisibility() -> bool:
    return (
        gcd_nat(48, 18) > 0
        and 48 % gcd_nat(48, 18) == 0
        and 18 % gcd_nat(48, 18) == 0
        and gcd_nat(105, 45) > 0
        and 105 % gcd_nat(105, 45) == 0
        and 45 % gcd_nat(105, 45) == 0
    )


@lemma
@by("native_decide")
def lcm_identity() -> bool:
    return (
        lcm_nat(0, 5) == 0
        and lcm_nat(5, 0) == 0
        and lcm_nat(4, 6) == 12
        and lcm_nat(6, 4) == 12
        and lcm_nat(4, 6) * gcd_nat(4, 6) == 24
        and lcm_nat(0 - 12, 18) == 36
        and lcm_nat(12, 18) * gcd_nat(12, 18) == 216
    )


@lemma
@by("native_decide")
def factorial_values() -> bool:
    return (
        factorial_nat(0) == 1
        and factorial_nat(1) == 1
        and factorial_nat(5) == 120
        and factorial_nat(6) == 720
        and factorial_nat(10) == 3628800
    )


@lemma
@by("native_decide")
def comb_pascal_and_bounds() -> bool:
    return (
        comb_nat(5, 0) == 1
        and comb_nat(5, 5) == 1
        and comb_nat(5, 6) == 0
        and comb_nat(5, 0 - 1) == 0
        and comb_nat(6, 2) == comb_nat(6, 4)
        and comb_nat(6, 3) == comb_nat(5, 2) + comb_nat(5, 3)
        and comb_nat(7, 3) == comb_nat(6, 2) + comb_nat(6, 3)
        and comb_nat(10, 3) == 120
    )


@lemma
@by("native_decide")
def perm_values_and_identity() -> bool:
    return (
        perm_nat(5, 0) == 1
        and perm_nat(5, 5) == factorial_nat(5)
        and perm_nat(5, 6) == 0
        and perm_nat(6, 3) == comb_nat(6, 3) * factorial_nat(3)
        and perm_nat(10, 3) == 720
    )


@lemma
@by("native_decide")
def frac_canonical_form() -> bool:
    return (
        frac_reduce_num(6, 0 - 8) == (0 - 3)
        and frac_reduce_den(6, 0 - 8) == 4
        and frac_reduce_num(0 - 6, 0 - 8) == 3
        and frac_reduce_den(0 - 6, 0 - 8) == 4
        and frac_reduce_num(0, 0 - 5) == 0
        and frac_reduce_den(0, 0 - 5) == 1
        and gcd_nat(frac_reduce_num(12, 18), frac_reduce_den(12, 18)) == 1
        and frac_add_num(1, 2, 1, 3) == 5
        and frac_add_den(1, 2, 1, 3) == 6
        and frac_add_num(1, 6, 1, 3) == 1
        and frac_add_den(1, 6, 1, 3) == 2
        and frac_mul_num(2, 3, 3, 4) == 1
        and frac_mul_den(2, 3, 3, 4) == 2
        and frac_mul_num(0 - 2, 3, 3, 5) == (0 - 2)
        and frac_mul_den(0 - 2, 3, 3, 5) == 5
    )


@lemma
@by("native_decide")
def dec_pow10_values() -> bool:
    return (
        dec_pow10_u64(0) == 1
        and dec_pow10_u64(1) == 10
        and dec_pow10_u64(3) == 1000
        and dec_pow10_u64(6) == 1000000
    )


@lemma
@by("native_decide")
def dec_round_half_even_ties() -> bool:
    return (
        dec_round_half_even(5, 2) == 2
        and dec_round_half_even(7, 2) == 4
        and dec_round_half_even(0 - 5, 2) == (0 - 2)
        and dec_round_half_even(0 - 7, 2) == (0 - 4)
        and dec_round_half_even(1, 2) == 0
        and dec_round_half_even(3, 2) == 2
        and dec_round_half_even(25, 10) == 2
        and dec_round_half_even(35, 10) == 4
        and dec_round_half_even(26, 10) == 3
        and dec_round_half_even(24, 10) == 2
    )


@lemma
@by("native_decide")
def dec_round_half_up_ties() -> bool:
    return (
        dec_round_half_up(5, 2) == 3
        and dec_round_half_up(7, 2) == 4
        and dec_round_half_up(0 - 5, 2) == (0 - 3)
        and dec_round_half_up(0 - 7, 2) == (0 - 4)
        and dec_round_half_up(24, 10) == 2
        and dec_round_half_up(25, 10) == 3
        and dec_round_half_up(0 - 25, 10) == (0 - 3)
        and dec_round_half_up(0 - 24, 10) == (0 - 2)
    )
