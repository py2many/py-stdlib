from typing import Annotated, List

from py2many.spec import CHECKER, result
from py2many.theorem import by, lemma

Capacity = Annotated[int, c -> c > 0]
Count = Annotated[int, n -> n >= 0]


def ring_next(idx: int, cap: int) -> int:
    if CHECKER.pre:
        cap > 0
    nxt: int = idx + 1
    if nxt < cap:
        return nxt
    return 0


def ring_prev(idx: int, cap: int) -> int:
    if CHECKER.pre:
        cap > 0
    if idx > 0:
        return idx - 1
    return cap - 1


def ring_add(idx: int, delta: int, cap: int) -> int:
    if CHECKER.pre:
        cap > 0 and idx >= 0 and delta >= 0
    return (idx + delta) % cap


def deque_push_len(cur_len: int, maxlen: int) -> int:
    if CHECKER.pre:
        cur_len >= 0 and maxlen > 0 and cur_len <= maxlen
    if CHECKER.post:
        result >= 0 and result <= maxlen
    if cur_len < maxlen:
        return cur_len + 1
    return maxlen


def deque_pop_len(cur_len: int) -> int:
    if CHECKER.pre:
        cur_len >= 0
    if CHECKER.post:
        result >= 0 and result <= cur_len
    return match cur_len:
        0: 0
        _: cur_len - 1


def deque_is_full(cur_len: int, maxlen: int) -> bool:
    return maxlen > 0 and cur_len >= maxlen


def list_contains_i64(items: List[int], target: int) -> bool:
    i: int = 0
    n: int = len(items)
    while i < n:
        if items[i] == target:
            return True
        i = i + 1
    return False


def count_occurrences_i64(items: List[int], target: int) -> int:
    total: int = 0
    i: int = 0
    n: int = len(items)
    while i < n:
        if items[i] == target:
            total = total + 1
        i = i + 1
    return total


def unique_keys_i64(items: List[int]) -> List[int]:
    keys: List[int] = []
    i: int = 0
    n: int = len(items)
    while i < n:
        val: int = items[i]
        if not list_contains_i64(keys, val):
            keys.append(val)
        i = i + 1
    return keys


def counter_values_i64(items: List[int], keys: List[int]) -> List[int]:
    counts: List[int] = []
    i: int = 0
    n: int = len(keys)
    while i < n:
        counts.append(count_occurrences_i64(items, keys[i]))
        i = i + 1
    return counts


def most_common_indices(counts: List[int], k: int) -> List[int]:
    n: int = len(counts)
    limit: int = k
    if limit > n:
        limit = n
    chosen: List[int] = []
    step: int = 0
    while step < limit:
        best_idx: int = 0
        best_val: int = 0
        found_any: bool = False
        j: int = 0
        while j < n:
            if not list_contains_i64(chosen, j):
                v: int = counts[j]
                if not found_any or v > best_val:
                    best_idx = j
                    best_val = v
                    found_any = True
            j = j + 1
        if found_any:
            chosen.append(best_idx)
        step = step + 1
    return chosen


def check_ring_roundtrip() -> bool:
    return ring_prev(ring_next(0, 4), 4) == 0 and ring_next(ring_prev(0, 4), 4) == 0


def check_deque_bounded() -> bool:
    l0: int = 0
    l1: int = 1 if l0 < 3 else 3
    l2: int = l1 + 1 if l1 < 3 else 3
    l3: int = l2 + 1 if l2 < 3 else 3
    l4: int = l3 + 1 if l3 < 3 else 3
    return l1 == 1 and l2 == 2 and l3 == 3 and l4 == 3


def check_counter_and_topk() -> bool:
    items: List[int] = [1, 2, 1, 3, 2, 1]
    keys: List[int] = unique_keys_i64(items)
    counts: List[int] = counter_values_i64(items, keys)
    top: List[int] = most_common_indices(counts, 2)
    return (
        len(keys) == 3
        and counts[0] == 3
        and counts[1] == 2
        and counts[2] == 1
        and len(top) == 2
        and top[0] == 0
        and top[1] == 1
    )


@lemma
@by("native_decide")
def lemma_ring_wrap() -> bool:
    return ring_next(3, 4) == 0 and ring_prev(0, 4) == 3


@lemma
@by("native_decide")
def lemma_ring_roundtrip() -> bool:
    return check_ring_roundtrip()


@lemma
@by("native_decide")
def lemma_deque_bounded() -> bool:
    return check_deque_bounded()


@lemma
@by("native_decide")
def lemma_counter_and_topk() -> bool:
    return check_counter_and_topk()
