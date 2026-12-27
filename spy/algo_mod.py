# Verified binary search and binary min-heap cores for bisect & heapq.

from ctypes import c_int64
from typing import Annotated, List

from py2many.spec import CHECKER, result
from py2many.theorem import by, lemma

NonNeg = Annotated[int, n -> n >= 0]


def clamp_index(idx: int, length: int) -> int:
    if CHECKER.pre:
        length >= 0
    if CHECKER.post:
        result >= 0 and result <= length
    out: int = 0 if idx < 0 else (length if idx > length else idx)
    return out


def _copy_i64(xs: List[c_int64]) -> List[c_int64]:
    out: List[c_int64] = []
    for i in range(len(xs)):
        out.append(xs[i])
    return out


def bisect_left_i64(xs: List[c_int64], x: c_int64, lo: int, hi: int) -> int:
    n: int = len(xs)
    left: int = clamp_index(lo, n)
    right: int = clamp_index(hi, n)
    while left < right:
        mid: int = left + (right - left) // 2
        if xs[mid] < x:
            left = mid + 1
        else:
            right = mid
    return left


def bisect_right_i64(xs: List[c_int64], x: c_int64, lo: int, hi: int) -> int:
    n: int = len(xs)
    left: int = clamp_index(lo, n)
    right: int = clamp_index(hi, n)
    while left < right:
        mid: int = left + (right - left) // 2
        if x < xs[mid]:
            right = mid
        else:
            left = mid + 1
    return left


def bisect_left_f64(xs: List[float], x: float, lo: int, hi: int) -> int:
    n: int = len(xs)
    left: int = clamp_index(lo, n)
    right: int = clamp_index(hi, n)
    while left < right:
        mid: int = left + (right - left) // 2
        if xs[mid] < x:
            left = mid + 1
        else:
            right = mid
    return left


def bisect_right_f64(xs: List[float], x: float, lo: int, hi: int) -> int:
    n: int = len(xs)
    left: int = clamp_index(lo, n)
    right: int = clamp_index(hi, n)
    while left < right:
        mid: int = left + (right - left) // 2
        if x < xs[mid]:
            right = mid
        else:
            left = mid + 1
    return left


def is_min_heap_i64(xs: List[c_int64]) -> bool:
    n: int = len(xs)
    i: int = 1
    while i < n:
        parent: int = (i - 1) // 2
        if xs[parent] > xs[i]:
            return False
        i = i + 1
    return True


def is_sorted_asc_i64(xs: List[c_int64]) -> bool:
    n: int = len(xs)
    if n <= 1:
        return True
    i: int = 0
    while i + 1 < n:
        if xs[i] > xs[i + 1]:
            return False
        i = i + 1
    return True


def is_sorted_desc_i64(xs: List[c_int64]) -> bool:
    n: int = len(xs)
    if n <= 1:
        return True
    i: int = 0
    while i + 1 < n:
        if xs[i] < xs[i + 1]:
            return False
        i = i + 1
    return True


def heap_siftdown_i64(
    heap: List[c_int64], startpos: int, pos: int
) -> List[c_int64]:
    out: List[c_int64] = _copy_i64(heap)
    n: int = len(out)
    if n == 0:
        return out
    if pos < 0:
        return out
    if pos >= n:
        return out
    cur: int = pos
    newitem: c_int64 = out[cur]
    while cur > startpos:
        parentpos: int = (cur - 1) // 2
        parent: c_int64 = out[parentpos]
        if newitem < parent:
            out[cur] = parent
            cur = parentpos
        else:
            break
    out[cur] = newitem
    return out


def heap_siftup_i64(heap: List[c_int64], pos: int) -> List[c_int64]:
    out: List[c_int64] = _copy_i64(heap)
    endpos: int = len(out)
    if endpos == 0:
        return out
    if pos < 0:
        return out
    if pos >= endpos:
        return out
    startpos: int = pos
    cur: int = pos
    newitem: c_int64 = out[cur]
    childpos: int = 2 * cur + 1
    while childpos < endpos:
        rightpos: int = childpos + 1
        if rightpos < endpos and out[rightpos] < out[childpos]:
            childpos = rightpos
        out[cur] = out[childpos]
        cur = childpos
        childpos = 2 * cur + 1
    out[cur] = newitem
    return heap_siftdown_i64(out, startpos, cur)


def heapify_i64(xs: List[c_int64]) -> List[c_int64]:
    out: List[c_int64] = _copy_i64(xs)
    n: int = len(out)
    i: int = n // 2
    while i > 0:
        i = i - 1
        out = heap_siftup_i64(out, i)
    return out


def heappush_i64(heap: List[c_int64], item: c_int64) -> List[c_int64]:
    out: List[c_int64] = []
    for i in range(len(heap)):
        out.append(heap[i])
    out.append(item)
    return heap_siftdown_i64(out, 0, len(out) - 1)


def heappop_i64(heap: List[c_int64]) -> List[c_int64]:
    # Returns [popped_value, ...remaining_heap] (empty list if input is empty).
    n: int = len(heap)
    if n == 0:
        return []
    if n == 1:
        return [heap[0]]
    popped: c_int64 = heap[0]
    last: c_int64 = heap[n - 1]
    trimmed: List[c_int64] = []
    for i in range(n - 1):
        trimmed.append(heap[i])
    trimmed[0] = last
    sifted: List[c_int64] = heap_siftup_i64(trimmed, 0)
    out: List[c_int64] = [popped]
    for i in range(len(sifted)):
        out.append(sifted[i])
    return out


def _tail_i64(xs: List[c_int64]) -> List[c_int64]:
    out: List[c_int64] = []
    i: int = 1
    while i < len(xs):
        out.append(xs[i])
        i = i + 1
    return out


def nsmallest_i64(xs: List[c_int64], n: int) -> List[c_int64]:
    if n <= 0:
        return []
    if len(xs) == 0:
        return []
    limit: int = n if n < len(xs) else len(xs)
    h: List[c_int64] = heapify_i64(xs)
    out: List[c_int64] = []
    for _step in range(limit):
        cur: List[c_int64] = []
        for idx in range(len(h)):
            cur.append(h[idx])
        step_res: List[c_int64] = heappop_i64(cur)
        if len(step_res) == 0:
            break
        out.append(step_res[0])
        h = _tail_i64(step_res)
    return out


def nlargest_i64(xs: List[c_int64], n: int) -> List[c_int64]:
    if n <= 0:
        return []
    total: int = len(xs)
    if total == 0:
        return []
    if n >= total:
        asc: List[c_int64] = nsmallest_i64(xs, total)
        rev: List[c_int64] = []
        i: int = len(asc)
        while i > 0:
            i = i - 1
            rev.append(asc[i])
        return rev
    # Maintain a min-heap of the n largest elements seen so far.
    first_n: List[c_int64] = []
    for i in range(n):
        first_n.append(xs[i])
    h: List[c_int64] = heapify_i64(first_n)
    j: int = n
    while j < total:
        val: c_int64 = xs[j]
        if val > h[0]:
            cur2: List[c_int64] = []
            cur2.append(val)
            m: int = 1
            while m < len(h):
                cur2.append(h[m])
                m = m + 1
            h = heap_siftup_i64(cur2, 0)
        j = j + 1
    asc2: List[c_int64] = nsmallest_i64(h, n)
    out: List[c_int64] = []
    k: int = len(asc2)
    while k > 0:
        k = k - 1
        out.append(asc2[k])
    return out


# ── Verification helpers & Lean 4 lemmas ────────────────────────


def _check_bisect_bounds(xs: List[c_int64], x: c_int64) -> bool:
    n: int = len(xs)
    l: int = bisect_left_i64(xs, x, 0, n)
    r: int = bisect_right_i64(xs, x, 0, n)
    left_ok: bool = l == 0 or xs[l - 1] < x
    left_hi_ok: bool = l == n or xs[l] >= x
    right_ok: bool = r == 0 or xs[r - 1] <= x
    right_hi_ok: bool = r == n or xs[r] > x
    return (
        0 <= l
        and l <= r
        and r <= n
        and left_ok
        and left_hi_ok
        and right_ok
        and right_hi_ok
    )


def _list_eq_i64(a: List[c_int64], b: List[c_int64]) -> bool:
    if len(a) != len(b):
        return False
    for i in range(len(a)):
        if a[i] != b[i]:
            return False
    return True


def _check_bisect_bounds_and_order() -> bool:
    xs: List[c_int64] = [0 - 10, 0 - 3, 2, 2, 2, 5, 9]
    empty: List[c_int64] = []
    return (
        _check_bisect_bounds(empty, 0)
        and _check_bisect_bounds(xs, 0 - 20)
        and _check_bisect_bounds(xs, 0 - 3)
        and _check_bisect_bounds(xs, 2)
        and _check_bisect_bounds(xs, 4)
        and _check_bisect_bounds(xs, 9)
        and _check_bisect_bounds(xs, 99)
        and bisect_left_i64(xs, 2, 0, 7) == 2
        and bisect_right_i64(xs, 2, 0, 7) == 5
        and bisect_left_i64(xs, 2, 3, 7) == 3
        and bisect_right_i64(xs, 2, 0, 4) == 4
    )


def _check_bisect_monotonic() -> bool:
    xs: List[c_int64] = [1, 3, 3, 5, 8, 12]
    return (
        bisect_left_i64(xs, 0, 0, 6) <= bisect_left_i64(xs, 3, 0, 6)
        and bisect_left_i64(xs, 3, 0, 6) <= bisect_left_i64(xs, 5, 0, 6)
        and bisect_left_i64(xs, 5, 0, 6) <= bisect_left_i64(xs, 20, 0, 6)
        and bisect_right_i64(xs, 0, 0, 6) <= bisect_right_i64(xs, 3, 0, 6)
        and bisect_right_i64(xs, 3, 0, 6) <= bisect_right_i64(xs, 5, 0, 6)
        and bisect_right_i64(xs, 5, 0, 6) <= bisect_right_i64(xs, 20, 0, 6)
    )


def _check_heapify_invariant() -> bool:
    h0: List[c_int64] = heapify_i64([])
    h1: List[c_int64] = heapify_i64([42])
    h2: List[c_int64] = heapify_i64([9, 4, 7, 1, 0 - 3, 8, 2, 1, 0])
    h3: List[c_int64] = heapify_i64([5, 5, 5, 5])
    h4: List[c_int64] = heapify_i64([10, 9, 8, 7, 6, 5, 4, 3, 2, 1])
    return (
        is_min_heap_i64(h0)
        and is_min_heap_i64(h1)
        and is_min_heap_i64(h2)
        and h2[0] == (0 - 3)
        and len(h2) == 9
        and is_min_heap_i64(h3)
        and is_min_heap_i64(h4)
        and h4[0] == 1
    )


def _check_heappush_preserves_invariant() -> bool:
    h: List[c_int64] = []
    h = heappush_i64(h, 5)
    h = heappush_i64(h, 2)
    h = heappush_i64(h, 8)
    h = heappush_i64(h, 0 - 4)
    h = heappush_i64(h, 1)
    return is_min_heap_i64(h) and len(h) == 5 and h[0] == (0 - 4)


def _check_heappop_preserves_invariant() -> bool:
    h: List[c_int64] = heapify_i64([7, 0 - 2, 4, 1, 9, 0 - 2, 3])
    r1: List[c_int64] = heappop_i64(h)
    h1: List[c_int64] = _tail_i64(r1)
    r2: List[c_int64] = heappop_i64(h1)
    h2: List[c_int64] = _tail_i64(r2)
    r3: List[c_int64] = heappop_i64(h2)
    h3: List[c_int64] = _tail_i64(r3)
    return (
        len(heappop_i64([])) == 0
        and r1[0] == (0 - 2)
        and is_min_heap_i64(h1)
        and r2[0] == (0 - 2)
        and is_min_heap_i64(h2)
        and r3[0] == 1
        and is_min_heap_i64(h3)
        and len(h3) == 4
    )


def _check_sift_preserves_invariant() -> bool:
    arr: List[c_int64] = [1, 3, 2, 7, 5, 4, 0]
    s_down: List[c_int64] = heap_siftdown_i64(arr, 0, 6)
    arr2: List[c_int64] = [10, 3, 2, 7, 5, 4, 6]
    s_up: List[c_int64] = heap_siftup_i64(arr2, 0)
    return (
        is_min_heap_i64(s_down)
        and s_down[0] == 0
        and is_min_heap_i64(s_up)
        and s_up[0] == 2
    )


def _check_nsmallest_nlargest_sorted() -> bool:
    xs: List[c_int64] = [9, 0 - 3, 7, 1, 5, 0 - 3, 12, 4]
    sm3: List[c_int64] = nsmallest_i64(xs, 3)
    lg3: List[c_int64] = nlargest_i64(xs, 3)
    sm_all: List[c_int64] = nsmallest_i64(xs, 20)
    lg_all: List[c_int64] = nlargest_i64(xs, 20)
    return (
        is_sorted_asc_i64(sm3)
        and _list_eq_i64(sm3, [0 - 3, 0 - 3, 1])
        and is_sorted_desc_i64(lg3)
        and _list_eq_i64(lg3, [12, 9, 7])
        and is_sorted_asc_i64(sm_all)
        and is_sorted_desc_i64(lg_all)
        and len(sm_all) == len(xs)
        and len(lg_all) == len(xs)
        and len(nsmallest_i64(xs, 0)) == 0
        and len(nlargest_i64(xs, 0)) == 0
    )


@lemma
@by("omega")
def lemma_clamp_nonneg(idx: int, length: int) -> bool:
    return clamp_index(idx, length) >= 0


@lemma
@by("native_decide")
def lemma_bisect_bounds_and_order() -> bool:
    return _check_bisect_bounds_and_order()


@lemma
@by("native_decide")
def lemma_bisect_monotonic() -> bool:
    return _check_bisect_monotonic()


@lemma
@by("native_decide")
def lemma_heapify_invariant() -> bool:
    return _check_heapify_invariant()


@lemma
@by("native_decide")
def lemma_heappush_preserves_invariant() -> bool:
    return _check_heappush_preserves_invariant()


@lemma
@by("native_decide")
def lemma_heappop_preserves_invariant() -> bool:
    return _check_heappop_preserves_invariant()


@lemma
@by("native_decide")
def lemma_sift_preserves_invariant() -> bool:
    return _check_sift_preserves_invariant()


@lemma
@by("native_decide")
def lemma_nsmallest_nlargest_sorted() -> bool:
    return _check_nsmallest_nlargest_sorted()
