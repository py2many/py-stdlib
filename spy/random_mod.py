from typing import Annotated

from py2many.spec import CHECKER, result
from py2many.theorem import by, lemma

PosInt = Annotated[int, n -> n > 0]
NonEmptyLen = Annotated[int, n -> n > 0]


def lcg_step_pm(state: int) -> int:
    """Park-Miller MLCG step using Schrage's overflow-free 32-bit method."""
    m: int = 2147483647
    a: int = 48271
    q: int = 44488
    r: int = 3399
    s: int = state % m
    if s <= 0:
        s = 1
    hi: int = s // q
    lo: int = s % q
    p: int = a * lo
    t: int = r * hi
    if p > t:
        return p - t
    return (m - t) + p


def bounded_rand(raw: int, span: int) -> int:
    if CHECKER.pre:
        raw >= 0 and span > 0
    rem: int = raw % span
    out: int = 0 if rem >= span else rem
    if CHECKER.post:
        0 <= result and result < span
    return out


def randint_from_raw(lo: int, hi: int, raw: int) -> int:
    if CHECKER.pre:
        lo <= hi and raw >= 0
    span: int = hi - lo + 1
    rem: int = raw % span
    offset: int = 0 if rem >= span else rem
    out: int = lo + offset
    if CHECKER.post:
        lo <= result and result <= hi
    return out


def is_in_range(val: int, lo: int, hi: int) -> bool:
    return lo <= val and val <= hi


@lemma
@by("native_decide")
def lcg_step_1_val() -> bool:
    return lcg_step_pm(1) == 48271


@lemma
@by("native_decide")
def lcg_step_zero_recovers() -> bool:
    return lcg_step_pm(0) == 48271


@lemma
@by("native_decide")
def bounded_rand_example() -> bool:
    return bounded_rand(17, 5) == 2


@lemma
@by("native_decide")
def randint_from_raw_example() -> bool:
    return randint_from_raw(10, 15, 7) == 11


@lemma
@by("native_decide")
def randint_example_in_bounds() -> bool:
    return is_in_range(randint_from_raw(1, 6, 13), 1, 6) == True
