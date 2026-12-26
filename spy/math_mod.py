from typing import Annotated

from py2many.spec import CHECKER, result
from py2many.theorem import by, lemma

NonNeg = Annotated[int, n -> n >= 0]
PosInt = Annotated[int, n -> n > 0]


def clamp_nonneg(n: int) -> int:
    out: int = n
    if n < 0:
        out = 0
    if CHECKER.post:
        result >= 0
    return out


def isqrt_nat(n: int) -> int:
    if CHECKER.pre:
        n >= 0
    i: int = 0
    while (i + 1) * (i + 1) <= n:
        i += 1
    return i


def abs_f64(x: float) -> float:
    if x < 0.0:
        return -x
    return x


def max_f64(a: float, b: float) -> float:
    if a >= b:
        return a
    return b


def isclose_f64(a: float, b: float, rel_tol: float, abs_tol: float) -> bool:
    if a == b:
        return True
    diff: float = abs_f64(a - b)
    scale: float = max_f64(abs_f64(a), abs_f64(b))
    tol: float = max_f64(rel_tol * scale, abs_tol)
    return diff <= tol


@lemma
@by("native_decide")
def isqrt_of_0() -> bool:
    return isqrt_nat(0) == 0


@lemma
@by("native_decide")
def isqrt_of_1() -> bool:
    return isqrt_nat(1) == 1


@lemma
@by("native_decide")
def isqrt_of_9() -> bool:
    return isqrt_nat(9) == 3


@lemma
@by("native_decide")
def isqrt_of_15() -> bool:
    return isqrt_nat(15) == 3


@lemma
@by("native_decide")
def isqrt_of_16() -> bool:
    return isqrt_nat(16) == 4


@lemma
@by("omega")
def clamp_nonneg_neg(n: int) -> bool:
    return clamp_nonneg(n) >= 0
