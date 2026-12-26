from typing import Annotated, List

from py2many.spec import CHECKER, result
from py2many.theorem import by, lemma

PosStep = Annotated[int, s -> s > 0]
NonNeg = Annotated[int, n -> n >= 0]


def chain_i64(a: List[int], b: List[int]) -> List[int]:
    out: List[int] = []
    i: int = 0
    while i < len(a):
        out.append(a[i])
        i = i + 1
    j: int = 0
    while j < len(b):
        out.append(b[j])
        j = j + 1
    return out


def islice_len(n: int, start: int, stop: int, step: int) -> int:
    if CHECKER.pre:
        step > 0 and n >= 0 and start >= 0 and stop >= 0
    if CHECKER.post:
        result >= 0
    end: int = stop
    if end > n:
        end = n
    if start >= end:
        return 0
    span: int = end - start
    return (span + step - 1) // step


def islice_i64(items: List[int], start: int, stop: int, step: int) -> List[int]:
    out: List[int] = []
    if step <= 0:
        return out
    end: int = stop
    if end > len(items):
        end = len(items)
    idx: int = start
    while idx < end:
        out.append(items[idx])
        idx = idx + step
    return out


def product_count(sizes: List[int]) -> int:
    if len(sizes) == 0:
        return 1
    total: int = 1
    i: int = 0
    while i < len(sizes):
        sz: int = sizes[i]
        total = total * sz
        i = i + 1
    return total


def product_coords_i64(sizes: List[int], idx: int) -> List[int]:
    k: int = len(sizes)
    rev: List[int] = []
    rem: int = idx
    i: int = k
    while i > 0:
        i = i - 1
        sz: int = sizes[i]
        digit: int = match sz:
            0: 0
            _: rem % sz
        rem = match sz:
            0: rem
            _: rem // sz
        rev.append(digit)
    out: List[int] = []
    j: int = len(rev)
    while j > 0:
        j = j - 1
        out.append(rev[j])
    return out


def permutations_count(n: int, r: int) -> int:
    if r > n:
        return 0
    total: int = 1
    i: int = 0
    while i < r:
        total = total * (n - i)
        i = i + 1
    return total


def combinations_count(n: int, r: int) -> int:
    if r > n:
        return 0
    if r == 0 or r == n:
        return 1
    num: int = 1
    den: int = 1
    i: int = 0
    while i < r:
        num = num * (n - i)
        den = den * (i + 1)
        i = i + 1
    return num // den


def list_has_i64(items: List[int], target: int) -> bool:
    i: int = 0
    while i < len(items):
        if items[i] == target:
            return True
        i = i + 1
    return False


def replace_at_i64(items: List[int], idx: int, val: int) -> List[int]:
    out: List[int] = []
    i: int = 0
    while i < len(items):
        if i == idx:
            out.append(val)
        else:
            out.append(items[i])
        i = i + 1
    return out


def combinations_next_i64(indices: List[int], n: int, r: int) -> List[int]:
    if r == 0 or r > n or len(indices) != r:
        return []
    pos: int = r
    found: bool = False
    while pos > 0 and not found:
        pos = pos - 1
        if indices[pos] != pos + n - r:
            found = True
    if not found:
        return []
    val_at_pos: int = indices[pos]
    base: int = val_at_pos + 1
    out: List[int] = []
    i: int = 0
    while i < pos:
        out.append(indices[i])
        i = i + 1
    j: int = pos
    while j < r:
        out.append(base + (j - pos))
        j = j + 1
    return out


def combinations_i64(n: int, r: int) -> List[int]:
    out: List[int] = []
    if r > n or r == 0:
        return out
    cur: List[int] = []
    i: int = 0
    while i < r:
        cur.append(i)
        i = i + 1
    total: int = combinations_count(n, r)
    step: int = 0
    while step < total:
        j: int = 0
        while j < r:
            out.append(cur[j])
            j = j + 1
        cur = combinations_next_i64(cur, n, r)
        step = step + 1
    return out


def permutations_next_i64(indices: List[int], n: int, r: int) -> List[int]:
    if r == 0 or r > n or len(indices) != r:
        return []
    pos: int = r
    found_pos: bool = False
    next_val: int = 0
    while pos > 0 and not found_pos:
        pos = pos - 1
        used_prefix: List[int] = []
        p: int = 0
        while p < pos:
            used_prefix.append(indices[p])
            p = p + 1
        prev_at_pos: int = indices[pos]
        cand: int = prev_at_pos + 1
        while cand < n and not found_pos:
            if not list_has_i64(used_prefix, cand):
                next_val = cand
                found_pos = True
            cand = cand + 1
    if not found_pos:
        return []
    out: List[int] = []
    i: int = 0
    while i < pos:
        out.append(indices[i])
        i = i + 1
    out.append(next_val)
    while len(out) < r:
        c: int = 0
        picked: bool = False
        while c < n and not picked:
            if not list_has_i64(out, c):
                out.append(c)
                picked = True
            c = c + 1
    return out


def permutations_i64(n: int, r: int) -> List[int]:
    out: List[int] = []
    if r > n or r == 0:
        return out
    cur: List[int] = []
    i: int = 0
    while i < r:
        cur.append(i)
        i = i + 1
    total: int = permutations_count(n, r)
    step: int = 0
    while step < total:
        j: int = 0
        while j < r:
            out.append(cur[j])
            j = j + 1
        cur = permutations_next_i64(cur, n, r)
        step = step + 1
    return out


def groupby_runs_i64(keys: List[int]) -> List[int]:
    # Returns flat triples: [key, start, end, key, start, end, ...]
    out: List[int] = []
    n: int = len(keys)
    if n == 0:
        return out
    start: int = 0
    cur_key: int = keys[0]
    i: int = 1
    while i < n:
        if keys[i] != cur_key:
            out.append(cur_key)
            out.append(start)
            out.append(i)
            start = i
            cur_key = keys[i]
        i = i + 1
    out.append(cur_key)
    out.append(start)
    out.append(n)
    return out


def check_chain_len() -> bool:
    a: List[int] = [1, 2, 3]
    b: List[int] = [4, 5]
    c: List[int] = chain_i64(a, b)
    return len(c) == len(a) + len(b) and c[0] == 1 and c[4] == 5


def check_islice_bounds() -> bool:
    xs: List[int] = [0, 1, 2, 3, 4, 5, 6, 7]
    s: List[int] = islice_i64(xs, 1, 7, 2)
    return len(s) == islice_len(len(xs), 1, 7, 2) and len(s) == 3 and s[0] == 1 and s[1] == 3 and s[2] == 5


def check_combos_and_perms() -> bool:
    c: List[int] = combinations_i64(4, 2)
    p: List[int] = permutations_i64(3, 2)
    return len(c) == 12 and len(p) == 12 and c[0] == 0 and c[1] == 1 and c[10] == 2 and c[11] == 3


def check_groupby_runs() -> bool:
    runs: List[int] = groupby_runs_i64([1, 1, 2, 2, 2, 1])
    return len(runs) == 9 and runs[0] == 1 and runs[1] == 0 and runs[2] == 2 and runs[3] == 2 and runs[4] == 2 and runs[5] == 5 and runs[6] == 1 and runs[7] == 5 and runs[8] == 6


@lemma
@by("native_decide")
def lemma_combinations_4_2() -> bool:
    return combinations_count(4, 2) == 6


@lemma
@by("native_decide")
def lemma_permutations_3_2() -> bool:
    return permutations_count(3, 2) == 6


@lemma
@by("native_decide")
def lemma_product_count() -> bool:
    return product_count([2, 3, 4]) == 24 and product_count([]) == 1


@lemma
@by("native_decide")
def lemma_chain_len() -> bool:
    return check_chain_len()


@lemma
@by("native_decide")
def lemma_islice_bounds() -> bool:
    return check_islice_bounds()


@lemma
@by("native_decide")
def lemma_combos_and_perms() -> bool:
    return check_combos_and_perms()


@lemma
@by("native_decide")
def lemma_groupby_runs() -> bool:
    return check_groupby_runs()
