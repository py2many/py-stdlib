# Verified pure math cores for Python core built-ins.
# Provides abs, min, max, sum, pow, pow_mod, Python floor divmod,
# and exact rational round-half-to-even (banker's rounding).

from ctypes import c_int64
from typing import Annotated, List

from py2many.spec import CHECKER
from py2many.theorem import by, lemma

PosInt = Annotated[int, x -> x > 0]
NonNeg = Annotated[int, x -> x >= 0]
NonZero = Annotated[int, x -> x != 0]


def require_pos(x: PosInt) -> int:
    if CHECKER.pre:
        x > 0
    return x


def abs_i64(x: c_int64) -> c_int64:
    if x >= 0:
        return x
    else:
        return -x


def min_i64(a: c_int64, b: c_int64) -> c_int64:
    if a <= b:
        return a
    else:
        return b


def max_i64(a: c_int64, b: c_int64) -> c_int64:
    if a >= b:
        return a
    else:
        return b


def sum_i64(xs: List[c_int64]) -> c_int64:
    total: c_int64 = 0
    i: int = 0
    while i < len(xs):
        v: c_int64 = xs[i]
        total = total + v
        i = i + 1
    return total


def divmod_q(a: c_int64, b: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    if b == zero:
        return zero
    q: c_int64 = a // b
    r: c_int64 = a - q * b
    adj: c_int64 = 0
    if r != zero:
        r_pos: c_int64 = 1 if r > zero else 0
        b_pos: c_int64 = 1 if b > zero else 0
        adj = match r_pos:
            0: match b_pos:
                1: one
                _: zero
            _: match b_pos:
                0: one
                _: zero
    return q - adj


def divmod_r(a: c_int64, b: c_int64) -> c_int64:
    zero: c_int64 = 0
    if b == zero:
        return zero
    q: c_int64 = divmod_q(a, b)
    r: c_int64 = a - q * b
    return r


def pow_i64(base: c_int64, exp: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    two: c_int64 = 2
    res: c_int64 = one
    cur: c_int64 = base
    e: c_int64 = exp
    while e > zero:
        if e % two == one:
            res = res * cur
        cur = cur * cur
        e = e // two
    return res


def pow_mod_i64(base: c_int64, exp: c_int64, modulus: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    two: c_int64 = 2
    if modulus <= zero:
        return zero
    if modulus == one:
        return zero
    res: c_int64 = one
    cur: c_int64 = divmod_r(base, modulus)
    e: c_int64 = exp
    while e > zero:
        if e % two == one:
            prod: c_int64 = res * cur
            res = divmod_r(prod, modulus)
        sq: c_int64 = cur * cur
        cur = divmod_r(sq, modulus)
        e = e // two
    return res


def round_half_even_i64(num: c_int64, den: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    two: c_int64 = 2
    if den <= zero:
        return zero
    q: c_int64 = divmod_q(num, den)
    r: c_int64 = num - q * den
    twice_r: c_int64 = two * r
    cmp_tag: c_int64 = 0
    if twice_r < den:
        cmp_tag = 1
    else:
        if twice_r > den:
            cmp_tag = 2
    parity: c_int64 = divmod_r(q, two)
    return match cmp_tag:
        1: q
        2: q + one
        _: match parity:
            0: q
            _: q + one


# ── Lean 4 verification lemmas ──────────────────────────────────


@lemma
@by("native_decide")
def abs_nonneg_cases() -> bool:
    return (
        abs_i64(0 - 7) == 7
        and abs_i64(7) == 7
        and abs_i64(0) == 0
        and abs_i64(0 - 100) >= 0
    )


@lemma
@by("native_decide")
def min_max_ordering() -> bool:
    return (
        min_i64(0 - 5, 3) == (0 - 5)
        and max_i64(0 - 5, 3) == 3
        and min_i64(4, 4) == 4
        and max_i64(4, 4) == 4
    )


@lemma
@by("native_decide")
def sum_i64_basic() -> bool:
    return sum_i64([]) == 0 and sum_i64([1, 0 - 2, 3, 4]) == 6


@lemma
@by("native_decide")
def divmod_identity_cases() -> bool:
    return (
        divmod_q(7, 3) == 2
        and divmod_r(7, 3) == 1
        and divmod_q(7, 3) * 3 + divmod_r(7, 3) == 7
        and divmod_q(0 - 7, 3) == (0 - 3)
        and divmod_r(0 - 7, 3) == 2
        and divmod_q(0 - 7, 3) * 3 + divmod_r(0 - 7, 3) == (0 - 7)
        and divmod_q(7, 0 - 3) == (0 - 3)
        and divmod_r(7, 0 - 3) == (0 - 2)
        and divmod_q(7, 0 - 3) * (0 - 3) + divmod_r(7, 0 - 3) == 7
        and divmod_q(0 - 7, 0 - 3) == 2
        and divmod_r(0 - 7, 0 - 3) == (0 - 1)
        and divmod_q(0 - 7, 0 - 3) * (0 - 3) + divmod_r(0 - 7, 0 - 3) == (0 - 7)
    )


@lemma
@by("native_decide")
def pow_i64_basic() -> bool:
    return (
        pow_i64(2, 0) == 1
        and pow_i64(2, 10) == 1024
        and pow_i64(0 - 3, 3) == (0 - 27)
        and pow_i64(0 - 3, 2) == 9
    )


@lemma
@by("native_decide")
def pow_mod_i64_basic() -> bool:
    return (
        pow_mod_i64(2, 10, 1000) == 24
        and pow_mod_i64(3, 5, 7) == 5
        and pow_mod_i64(5, 0, 1) == 0
    )


@lemma
@by("native_decide")
def round_half_even_ties() -> bool:
    return (
        round_half_even_i64(5, 2) == 2
        and round_half_even_i64(7, 2) == 4
        and round_half_even_i64(0 - 5, 2) == (0 - 2)
        and round_half_even_i64(0 - 7, 2) == (0 - 4)
        and round_half_even_i64(1, 2) == 0
        and round_half_even_i64(3, 2) == 2
    )
