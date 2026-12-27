# Verified statistics cores for mean, variance, sorting, median, and mode.

from ctypes import c_int64
from typing import Annotated, List

from py2many.theorem import by, lemma

NonNeg = Annotated[int, n -> n >= 0]
SampleCount = Annotated[int, n -> n >= 1]


def sum_i64(xs: List[c_int64]) -> c_int64:
    total: c_int64 = 0
    for v in xs:
        total = total + v
    return total


def mean_i64_floor(xs: List[c_int64]) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    n: c_int64 = zero
    s: c_int64 = zero
    for v in xs:
        s = s + v
        n = n + one
    if n == zero:
        return zero
    q: c_int64 = s // n
    r: c_int64 = s - q * n
    if r < zero:
        return q - one
    return q


def _take_i64(xs: List[c_int64], n: int) -> List[c_int64]:
    out: List[c_int64] = []
    i: int = 0
    while i < n and i < len(xs):
        out.append(xs[i])
        i = i + 1
    return out


def _drop_i64(xs: List[c_int64], n: int) -> List[c_int64]:
    out: List[c_int64] = []
    i: int = n
    while i < len(xs):
        out.append(xs[i])
        i = i + 1
    return out


def _merge_i64(left: List[c_int64], right: List[c_int64]) -> List[c_int64]:
    out: List[c_int64] = []
    i: int = 0
    j: int = 0
    while i < len(left) and j < len(right):
        lv: c_int64 = left[i]
        rv: c_int64 = right[j]
        if lv <= rv:
            out.append(lv)
            i = i + 1
        else:
            out.append(rv)
            j = j + 1
    while i < len(left):
        out.append(left[i])
        i = i + 1
    while j < len(right):
        out.append(right[j])
        j = j + 1
    return out


def sorted_i64(xs: List[c_int64]) -> List[c_int64]:
    if len(xs) <= 1:
        return xs
    mid: int = len(xs) // 2
    left: List[c_int64] = sorted_i64(_take_i64(xs, mid))
    right: List[c_int64] = sorted_i64(_drop_i64(xs, mid))
    return _merge_i64(left, right)


def is_sorted_i64(xs: List[c_int64]) -> bool:
    if len(xs) <= 1:
        return True
    i: int = 0
    while i + 1 < len(xs):
        a: c_int64 = xs[i]
        b: c_int64 = xs[i + 1]
        if a > b:
            return False
        i = i + 1
    return True


def median_i64_x2(xs: List[c_int64]) -> c_int64:
    zero: c_int64 = 0
    n: int = len(xs)
    if n == 0:
        return zero
    s: List[c_int64] = sorted_i64(xs)
    mid: int = n // 2
    if n % 2 == 1:
        v: c_int64 = s[mid]
        return v + v
    lo: c_int64 = s[mid - 1]
    hi: c_int64 = s[mid]
    return lo + hi


def mode_index_i64(xs: List[c_int64]) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    n: int = len(xs)
    if n == 0:
        return zero - one
    best_idx: c_int64 = zero
    cur_idx: c_int64 = zero
    best_count: int = 0
    i: int = 0
    while i < n:
        val: c_int64 = xs[i]
        first_seen: bool = True
        p: int = 0
        while p < i:
            if xs[p] == val:
                first_seen = False
            p = p + 1
        if first_seen:
            cnt: int = 0
            j: int = i
            while j < n:
                if xs[j] == val:
                    cnt = cnt + 1
                j = j + 1
            if cnt > best_count:
                best_count = cnt
                best_idx = cur_idx
        i = i + 1
        cur_idx = cur_idx + one
    return best_idx


def mean_f64(xs: List[float]) -> float:
    n: int = len(xs)
    if n == 0:
        return 0.0
    total: float = 0.0
    i: int = 0
    while i < n:
        v: float = xs[i]
        total = total + v
        i = i + 1
    return total / float(n)


def variance_f64(xs: List[float], ddof: int) -> float:
    n: int = len(xs)
    denom: int = n - ddof
    if denom <= 0:
        return 0.0
    m: float = mean_f64(xs)
    acc: float = 0.0
    i: int = 0
    while i < n:
        v: float = xs[i]
        d: float = v - m
        acc = acc + d * d
        i = i + 1
    return acc / float(denom)


def _take_f64(xs: List[float], n: int) -> List[float]:
    out: List[float] = []
    i: int = 0
    while i < n and i < len(xs):
        out.append(xs[i])
        i = i + 1
    return out


def _drop_f64(xs: List[float], n: int) -> List[float]:
    out: List[float] = []
    i: int = n
    while i < len(xs):
        out.append(xs[i])
        i = i + 1
    return out


def _merge_f64(left: List[float], right: List[float]) -> List[float]:
    out: List[float] = []
    i: int = 0
    j: int = 0
    while i < len(left) and j < len(right):
        lv: float = left[i]
        rv: float = right[j]
        if lv <= rv:
            out.append(lv)
            i = i + 1
        else:
            out.append(rv)
            j = j + 1
    while i < len(left):
        out.append(left[i])
        i = i + 1
    while j < len(right):
        out.append(right[j])
        j = j + 1
    return out


def sorted_f64(xs: List[float]) -> List[float]:
    if len(xs) <= 1:
        return xs
    mid: int = len(xs) // 2
    left: List[float] = sorted_f64(_take_f64(xs, mid))
    right: List[float] = sorted_f64(_drop_f64(xs, mid))
    return _merge_f64(left, right)


def median_f64(xs: List[float]) -> float:
    n: int = len(xs)
    if n == 0:
        return 0.0
    s: List[float] = sorted_f64(xs)
    mid: int = n // 2
    if n % 2 == 1:
        v: float = s[mid]
        return v
    a: float = s[mid - 1]
    b: float = s[mid]
    two: float = 2.0
    return (a + b) / two


# ── Lean 4 verification lemmas ──────────────────────────────────


@lemma
@by("native_decide")
def sum_and_mean_bounds() -> bool:
    return (
        sum_i64([]) == 0
        and sum_i64([2, 4, 6, 8]) == 20
        and mean_i64_floor([2, 4, 6, 8]) == 5
        and mean_i64_floor([2, 4, 6, 8]) * 4 <= sum_i64([2, 4, 6, 8])
        and sum_i64([2, 4, 6, 8]) <= (mean_i64_floor([2, 4, 6, 8]) + 1) * 4
        and mean_i64_floor([1, 2, 4]) == 2
        and mean_i64_floor([1, 2, 4]) * 3 <= sum_i64([1, 2, 4])
        and sum_i64([1, 2, 4]) <= (mean_i64_floor([1, 2, 4]) + 1) * 3
        and mean_i64_floor([0 - 5, 0 - 2, 1]) == (0 - 2)
        and mean_i64_floor([0 - 5, 0 - 2, 1]) * 3 <= sum_i64([0 - 5, 0 - 2, 1])
        and sum_i64([0 - 5, 0 - 2, 1]) <= (mean_i64_floor([0 - 5, 0 - 2, 1]) + 1) * 3
    )


@lemma
@by("native_decide")
def sorted_i64_verified() -> bool:
    return sorted_i64([9, 0 - 3, 4, 4, 1, 0, 0 - 7]) == [
        0 - 7,
        0 - 3,
        0,
        1,
        4,
        4,
        9,
    ] and is_sorted_i64(sorted_i64([9, 0 - 3, 4, 4, 1, 0, 0 - 7]))


@lemma
@by("native_decide")
def median_i64_x2_cases() -> bool:
    return (
        median_i64_x2([7]) == 14
        and median_i64_x2([9, 1, 5]) == 10
        and median_i64_x2([1, 2, 3, 4]) == 5
        and median_i64_x2([10, 0 - 2, 4, 0]) == 4
        and median_i64_x2([0 - 5, 0 - 1, 0 - 3]) == (0 - 6)
    )


@lemma
@by("native_decide")
def mode_index_cases() -> bool:
    return (
        mode_index_i64([]) == (0 - 1)
        and mode_index_i64([42]) == 0
        and mode_index_i64([1, 2, 2, 3, 3, 3]) == 3
        and mode_index_i64([5, 1, 1, 5, 2]) == 0
        and mode_index_i64([3, 1, 2, 2, 1]) == 1
        and mode_index_i64([0 - 1, 2, 0 - 1, 3]) == 0
    )
