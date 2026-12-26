from typing import Annotated, List

from py2many.spec import CHECKER, result
from py2many.theorem import by, lemma

Capacity = Annotated[int, c -> c > 0]


def lru_find_key(keys: List[int], key: int) -> int:
    # Returns index in [0, len(keys)) if found, or len(keys) if absent.
    i: int = 0
    n: int = len(keys)
    while i < n:
        if keys[i] == key:
            return i
        i = i + 1
    return n


def lru_touch(keys: List[int], idx: int) -> List[int]:
    n: int = len(keys)
    if idx >= n:
        return keys
    out: List[int] = []
    i: int = 0
    while i < n:
        if i != idx:
            out.append(keys[i])
        i = i + 1
    out.append(keys[idx])
    return out


def lru_will_evict(keys: List[int], key: int, capacity: int) -> bool:
    if capacity == 0:
        return False
    idx: int = lru_find_key(keys, key)
    if idx < len(keys):
        return False
    return len(keys) >= capacity


def lru_insert(keys: List[int], key: int, capacity: int) -> List[int]:
    if CHECKER.pre:
        capacity > 0
    idx: int = lru_find_key(keys, key)
    if idx < len(keys):
        return lru_touch(keys, idx)
    out: List[int] = []
    start: int = 0
    if len(keys) >= capacity:
        start = len(keys) - capacity + 1
    i: int = start
    while i < len(keys):
        out.append(keys[i])
        i = i + 1
    out.append(key)
    return out


def lru_next_hits(cur_hits: int, found: bool) -> int:
    if found:
        return cur_hits + 1
    return cur_hits


def lru_next_misses(cur_misses: int, found: bool) -> int:
    if found:
        return cur_misses
    return cur_misses + 1


def reduce_sum_i64(items: List[int], init: int) -> int:
    step = (acc, x) -> acc + x
    acc: int = init
    i: int = 0
    while i < len(items):
        acc = step(acc, items[i])
        i = i + 1
    return acc


def reduce_prod_i64(items: List[int], init: int) -> int:
    step = (acc, x) -> acc * x
    acc: int = init
    i: int = 0
    while i < len(items):
        acc = step(acc, items[i])
        i = i + 1
    return acc


def reduce_max_i64(items: List[int], init: int) -> int:
    acc: int = init
    i: int = 0
    while i < len(items):
        if items[i] > acc:
            acc = items[i]
        i = i + 1
    return acc


def check_lru_eviction_order() -> bool:
    c0: List[int] = []
    c1: List[int] = lru_insert(c0, 1, 2)
    c2: List[int] = lru_insert(c1, 2, 2)
    # Access 1 -> makes 2 the LRU entry
    ev_hit: bool = lru_will_evict(c2, 1, 2)
    c3: List[int] = lru_insert(c2, 1, 2)
    # Insert 3 -> must evict 2, keeping [1, 3]
    ev_miss: bool = lru_will_evict(c3, 3, 2)
    c4: List[int] = lru_insert(c3, 3, 2)
    return (
        not ev_hit
        and ev_miss
        and len(c4) == 2
        and c4[0] == 1
        and c4[1] == 3
    )


def check_reduce_ops() -> bool:
    xs: List[int] = [1, 2, 3, 4]
    return reduce_sum_i64(xs, 0) == 10 and reduce_prod_i64(xs, 1) == 24 and reduce_max_i64(xs, 0) == 4


@lemma
@by("native_decide")
def lemma_lru_eviction_order() -> bool:
    return check_lru_eviction_order()


@lemma
@by("native_decide")
def lemma_lru_hit_miss_counters() -> bool:
    return lru_next_hits(3, True) == 4 and lru_next_hits(3, False) == 3 and lru_next_misses(2, False) == 3 and lru_next_misses(2, True) == 2


@lemma
@by("native_decide")
def lemma_reduce_ops() -> bool:
    return check_reduce_ops()
