# Verified sequence, range, slice, sort, and higher-order helper cores.

from ctypes import c_int64
from typing import Annotated, List

from py2many.theorem import by, lemma

NonNeg = Annotated[int, x -> x >= 0]
PosStep = Annotated[int, s -> s > 0]


def range_len(start: c_int64, stop: c_int64, step: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    if step == zero:
        return zero
    if step > zero:
        if start >= stop:
            return zero
        else:
            rp: c_int64 = (stop - start - one) // step + one
            return rp
    else:
        if start <= stop:
            return zero
        else:
            rn: c_int64 = (start - stop - one) // (-step) + one
            return rn


def range_at(start: c_int64, step: c_int64, idx: c_int64) -> c_int64:
    r: c_int64 = start + idx * step
    return r


def slice_clamp_start(length: c_int64, start: c_int64, step: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    neg1: c_int64 = zero - one
    if step >= zero:
        sp: c_int64 = start
        if sp < zero:
            sp = sp + length
        if sp < zero:
            return zero
        else:
            if sp > length:
                return length
            else:
                return sp
    else:
        sn: c_int64 = start
        if sn < zero:
            sn = sn + length
        if sn < neg1:
            return neg1
        else:
            if sn >= length:
                hi: c_int64 = length - one
                return hi
            else:
                return sn


def slice_clamp_stop(length: c_int64, stop: c_int64, step: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    neg1: c_int64 = zero - one
    if step >= zero:
        ep: c_int64 = stop
        if ep < zero:
            ep = ep + length
        if ep < zero:
            return zero
        else:
            if ep > length:
                return length
            else:
                return ep
    else:
        en: c_int64 = stop
        if en < zero:
            en = en + length
        if en < neg1:
            return neg1
        else:
            if en >= length:
                hi: c_int64 = length - one
                return hi
            else:
                return en


def slice_len(length: c_int64, start: c_int64, stop: c_int64, step: c_int64) -> c_int64:
    zero: c_int64 = 0
    if step == zero:
        return zero
    cs: c_int64 = slice_clamp_start(length, start, step)
    ce: c_int64 = slice_clamp_stop(length, stop, step)
    r: c_int64 = range_len(cs, ce, step)
    return r


def merge_i64(left: List[c_int64], right: List[c_int64]) -> List[c_int64]:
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


def take_i64(xs: List[c_int64], n: int) -> List[c_int64]:
    out: List[c_int64] = []
    i: int = 0
    while i < n and i < len(xs):
        out.append(xs[i])
        i = i + 1
    return out


def drop_i64(xs: List[c_int64], n: int) -> List[c_int64]:
    out: List[c_int64] = []
    i: int = n
    while i < len(xs):
        out.append(xs[i])
        i = i + 1
    return out


def mergesort_i64(xs: List[c_int64]) -> List[c_int64]:
    if len(xs) <= 1:
        return xs
    mid: int = len(xs) // 2
    left: List[c_int64] = mergesort_i64(take_i64(xs, mid))
    right: List[c_int64] = mergesort_i64(drop_i64(xs, mid))
    return merge_i64(left, right)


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


def reverse_i64(xs: List[c_int64]) -> List[c_int64]:
    out: List[c_int64] = []
    i: int = len(xs)
    while i > 0:
        i = i - 1
        out.append(xs[i])
    return out


def all_bool(xs: List[bool]) -> bool:
    i: int = 0
    while i < len(xs):
        flag: bool = xs[i]
        if not flag:
            return False
        i = i + 1
    return True


def any_bool(xs: List[bool]) -> bool:
    i: int = 0
    while i < len(xs):
        flag: bool = xs[i]
        if flag:
            return True
        i = i + 1
    return False


def map_add_i64(xs: List[c_int64], delta: c_int64) -> List[c_int64]:
    add_fn = (v, d) -> v + d
    out: List[c_int64] = []
    i: int = 0
    while i < len(xs):
        v: c_int64 = xs[i]
        out.append(add_fn(v, delta))
        i = i + 1
    return out


def filter_gt_i64(xs: List[c_int64], threshold: c_int64) -> List[c_int64]:
    pred = (v, t) -> v > t
    out: List[c_int64] = []
    i: int = 0
    while i < len(xs):
        v: c_int64 = xs[i]
        if pred(v, threshold):
            out.append(v)
        i = i + 1
    return out


# ── Lean 4 verification lemmas ──────────────────────────────────


@lemma
@by("native_decide")
def range_len_cases() -> bool:
    return (
        range_len(0, 10, 2) == 5
        and range_len(0, 10, 3) == 4
        and range_len(10, 0, 0 - 3) == 4
        and range_len(10, 0, 1) == 0
        and range_len(0, 10, 0 - 1) == 0
        and range_at(2, 3, 4) == 14
    )


@lemma
@by("native_decide")
def slice_clamp_bounds() -> bool:
    return (
        slice_clamp_start(10, 0 - 3, 1) == 7
        and slice_clamp_stop(10, 20, 1) == 10
        and slice_clamp_start(10, 0 - 20, 1) == 0
        and slice_clamp_start(10, 20, 0 - 1) == 9
        and slice_clamp_stop(10, 0 - 20, 0 - 1) == (0 - 1)
        and slice_len(10, 1, 8, 2) == 4
    )


@lemma
@by("native_decide")
def mergesort_verified() -> bool:
    return (
        mergesort_i64([5, 0 - 2, 9, 1, 5, 0, 0 - 7, 3])
        == [0 - 7, 0 - 2, 0, 1, 3, 5, 5, 9]
        and is_sorted_i64(mergesort_i64([5, 0 - 2, 9, 1, 5, 0, 0 - 7, 3]))
    )


@lemma
@by("native_decide")
def reverse_involution() -> bool:
    return (
        reverse_i64(reverse_i64([1, 2, 3, 4, 5])) == [1, 2, 3, 4, 5]
        and reverse_i64([1, 2, 3]) == [3, 2, 1]
    )


@lemma
@by("native_decide")
def all_any_laws() -> bool:
    return (
        all_bool([])
        and not any_bool([])
        and all_bool([True, True])
        and not all_bool([True, False])
        and any_bool([False, True])
        and not any_bool([False, False])
    )


@lemma
@by("native_decide")
def map_filter_laws() -> bool:
    return (
        map_add_i64([1, 2, 3], 10) == [11, 12, 13]
        and filter_gt_i64([1, 5, 2, 8, 3], 3) == [5, 8]
    )
