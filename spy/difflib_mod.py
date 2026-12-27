# Verified sequence diffing & edit distance cores for stdlib.difflib.

from ctypes import c_int64
from typing import Annotated, List

from py2many.spec import CHECKER, result
from py2many.theorem import by, lemma

NonNeg = Annotated[int, n -> n >= 0]


def _clamp_i(idx: int, lo: int, hi: int) -> int:
    if idx < lo:
        return lo
    if idx > hi:
        return hi
    return idx


def find_longest_match_i64(
    a: List[c_int64],
    b: List[c_int64],
    alo: int,
    ahi: int,
    blo: int,
    bhi: int,
) -> List[int]:
    """Find longest contiguous matching slice in a[alo:ahi] and b[blo:bhi].

    Returns [best_i, best_j, best_size] with earliest i, then earliest j on ties,
    matching CPython SequenceMatcher.find_longest_match.
    """
    na: int = len(a)
    nb: int = len(b)
    la: int = _clamp_i(alo, 0, na)
    ra: int = _clamp_i(ahi, 0, na)
    lb: int = _clamp_i(blo, 0, nb)
    rb: int = _clamp_i(bhi, 0, nb)
    best_i: int = la
    best_j: int = lb
    best_size: int = 0
    if la >= ra:
        return [best_i, best_j, best_size]
    if lb >= rb:
        return [best_i, best_j, best_size]
    i: int = la
    while i < ra:
        if ra - i <= best_size:
            break
        ai: c_int64 = a[i]
        j: int = lb
        while j < rb:
            if rb - j <= best_size:
                break
            if b[j] == ai:
                k: int = 1
                while i + k < ra and j + k < rb and a[i + k] == b[j + k]:
                    k = k + 1
                if k > best_size:
                    best_i = i
                    best_j = j
                    best_size = k
            j = j + 1
        i = i + 1
    return [best_i, best_j, best_size]


def lcs_match_count_i64(a: List[c_int64], b: List[c_int64]) -> int:
    """Total matched elements via Ratcliff-Obershelp recursive block splitting."""
    if CHECKER.pre:
        len(a) >= 0 and len(b) >= 0
    na: int = len(a)
    nb: int = len(b)
    if na == 0:
        return 0
    if nb == 0:
        return 0
    st_alo: List[int] = [0]
    st_ahi: List[int] = [na]
    st_blo: List[int] = [0]
    st_bhi: List[int] = [nb]
    head: int = 0
    total: int = 0
    while head < len(st_alo):
        alo: int = st_alo[head]
        ahi: int = st_ahi[head]
        blo: int = st_blo[head]
        bhi: int = st_bhi[head]
        head = head + 1
        blk: List[int] = find_longest_match_i64(a, b, alo, ahi, blo, bhi)
        mi: int = blk[0]
        mj: int = blk[1]
        mk: int = blk[2]
        if mk > 0:
            total = total + mk
            if alo < mi and blo < mj:
                st_alo.append(alo)
                st_ahi.append(mi)
                st_blo.append(blo)
                st_bhi.append(mj)
            if mi + mk < ahi and mj + mk < bhi:
                st_alo.append(mi + mk)
                st_ahi.append(ahi)
                st_blo.append(mj + mk)
                st_bhi.append(bhi)
    return total


def similarity_ratio_num_i64(match_cnt: int, len_a: int, len_b: int) -> int:
    """Return numerator (2 * match_cnt) for Ratcliff-Obershelp similarity ratio."""
    if CHECKER.pre:
        match_cnt >= 0 and len_a >= 0 and len_b >= 0
    if CHECKER.post:
        result >= 0
    if match_cnt < 0:
        return 0
    return 2 * match_cnt


def edit_distance_i64(a: List[c_int64], b: List[c_int64]) -> int:
    """Compute Levenshtein edit distance between integer sequences a and b."""
    if CHECKER.pre:
        len(a) >= 0 and len(b) >= 0
    na: int = len(a)
    nb: int = len(b)
    res: int = 0
    if na == 0:
        res = nb
    elif nb == 0:
        res = na
    else:
        prev: List[int] = []
        j0: int = 0
        while j0 <= nb:
            prev.append(j0)
            j0 = j0 + 1
        i: int = 1
        while i <= na:
            curr: List[int] = [i]
            ai: c_int64 = a[i - 1]
            j: int = 1
            while j <= nb:
                del_v: int = prev[j]
                ins_v: int = curr[j - 1]
                sub_v: int = prev[j - 1]
                best: int = del_v + 1
                ins_c: int = ins_v + 1
                sub_c: int = sub_v
                if ai != b[j - 1]:
                    sub_c = sub_v + 1
                if ins_c < best:
                    best = ins_c
                if sub_c < best:
                    best = sub_c
                curr.append(best)
                j = j + 1
            prev = curr
            i = i + 1
        res = prev[nb]
    return res


# ── Verification helpers & Lean 4 lemmas ────────────────────────


def _triple_eq(t: List[int], i: int, j: int, k: int) -> bool:
    if len(t) != 3:
        return False
    return t[0] == i and t[1] == j and t[2] == k


def _ratio_bounded(m: int, la: int, lb: int) -> bool:
    num: int = similarity_ratio_num_i64(m, la, lb)
    if num < 0:
        return False
    return num <= la + lb


def check_find_longest_match_cases() -> bool:
    # "abcd" vs "bcde" -> [1, 0, 3]
    c1: bool = _triple_eq(
        find_longest_match_i64([97, 98, 99, 100], [98, 99, 100, 101], 0, 4, 0, 4),
        1,
        0,
        3,
    )
    # tie breaking: "abab" vs "baba" -> earliest i=0, earliest j=1, size=3
    c2: bool = _triple_eq(
        find_longest_match_i64([97, 98, 97, 98], [98, 97, 98, 97], 0, 4, 0, 4),
        0,
        1,
        3,
    )
    # empty sequence
    c3: bool = _triple_eq(find_longest_match_i64([], [1, 2, 3], 0, 0, 0, 3), 0, 0, 0)
    # disjoint sequences
    c4: bool = _triple_eq(find_longest_match_i64([1, 2], [3, 4], 0, 2, 0, 2), 0, 0, 0)
    # subrange
    c5: bool = _triple_eq(
        find_longest_match_i64([1, 2, 3, 4, 5], [9, 3, 4, 8], 1, 4, 1, 4),
        2,
        1,
        2,
    )
    return c1 and c2 and c3 and c4 and c5


def check_lcs_and_ratio_cases() -> bool:
    a: List[c_int64] = [1, 2, 3, 4]
    b: List[c_int64] = [2, 3, 5, 4]
    m_ab: int = lcs_match_count_i64(a, b)
    m_aa: int = lcs_match_count_i64(a, a)
    m_empty: int = lcs_match_count_i64(a, [])
    c1: bool = m_ab == 3
    c2: bool = m_aa == 4
    c3: bool = m_empty == 0
    c4: bool = _ratio_bounded(m_ab, len(a), len(b))
    c5: bool = _ratio_bounded(m_aa, len(a), len(a))
    return c1 and c2 and c3 and c4 and c5


def check_edit_distance_identity_empty_symmetry() -> bool:
    a: List[c_int64] = [1, 2, 3, 4]
    b: List[c_int64] = [1, 9, 3, 5, 4]
    c1: bool = edit_distance_i64(a, a) == 0
    c2: bool = edit_distance_i64([], []) == 0
    c3: bool = edit_distance_i64(a, []) == len(a)
    c4: bool = edit_distance_i64([], b) == len(b)
    c5: bool = edit_distance_i64(a, b) == edit_distance_i64(b, a)
    c6: bool = edit_distance_i64(a, b) == 2
    return c1 and c2 and c3 and c4 and c5 and c6


@lemma
@by("native_decide")
def lemma_find_longest_match_exact() -> bool:
    return check_find_longest_match_cases()


@lemma
@by("native_decide")
def lemma_lcs_and_ratio_cases() -> bool:
    return check_lcs_and_ratio_cases()


@lemma
@by("omega")
def lemma_similarity_ratio_bounds(m: int, la: int, lb: int) -> bool:
    if CHECKER.pre:
        m <= la and m <= lb
    return 2 * m <= la + lb


@lemma
@by("native_decide")
def lemma_edit_distance_identity_empty_symmetry() -> bool:
    return check_edit_distance_identity_empty_symmetry()
