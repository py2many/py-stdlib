# Verified path manipulation and glob matching cores for stdlib.pathlib / stdlib.os.

from ctypes import c_int64
from typing import Annotated, List

from py2many.spec import CHECKER, result
from py2many.theorem import by, lemma

ByteVal = Annotated[int, b -> 0 <= b <= 255]
NonNeg = Annotated[int, n -> n >= 0]


def _is_slash(b: c_int64) -> bool:
    return match b:
        '/': True
        _: False


def _is_dot(b: c_int64) -> bool:
    return match b:
        '.': True
        _: False


def _is_dot_seg(bs: List[c_int64], start: int, end_idx: int) -> bool:
    seg_len: int = end_idx - start
    return match seg_len:
        1: _is_dot(bs[start])
        _: False


def _is_dotdot_seg(bs: List[c_int64], start: int, end_idx: int) -> bool:
    seg_len: int = end_idx - start
    return match seg_len:
        2: _is_dot(bs[start]) and _is_dot(bs[start + 1])
        _: False


def path_sep_cost(has_trailing_slash: bool, b_len: int) -> int:
    if CHECKER.pre:
        b_len >= 0
    if CHECKER.post:
        result >= 0 and result <= 1
    if b_len == 0:
        return 0
    if has_trailing_slash:
        return 0
    return 1


def path_normalize(bs: List[c_int64]) -> List[c_int64]:
    if CHECKER.pre:
        len(bs) >= 0
    n: int = len(bs)
    if n == 0:
        return [46]
    is_abs: bool = _is_slash(bs[0])
    raw_starts: List[int] = []
    raw_ends: List[int] = []
    i: int = 0
    while i < n:
        while i < n and _is_slash(bs[i]):
            i = i + 1
        if i >= n:
            break
        start: int = i
        while i < n and not _is_slash(bs[i]):
            i = i + 1
        seg_end: int = i
        if not _is_dot_seg(bs, start, seg_end):
            raw_starts.append(start)
            raw_ends.append(seg_end)
    kept_rev: List[int] = []
    skip: int = 0
    idx: int = len(raw_starts)
    while idx > 0:
        idx = idx - 1
        rs: int = raw_starts[idx]
        re: int = raw_ends[idx]
        if _is_dotdot_seg(bs, rs, re):
            skip = skip + 1
        else:
            if skip > 0:
                skip = skip - 1
            else:
                kept_rev.append(idx)
    out: List[c_int64] = []
    wrote_any: bool = False
    if is_abs:
        out.append(47)
    else:
        dd: int = 0
        while dd < skip:
            if wrote_any:
                out.append(47)
            out.append(46)
            out.append(46)
            wrote_any = True
            dd = dd + 1
    kr: int = len(kept_rev)
    while kr > 0:
        kr = kr - 1
        if wrote_any:
            out.append(47)
        sel: int = kept_rev[kr]
        k: int = raw_starts[sel]
        ke: int = raw_ends[sel]
        while k < ke:
            out.append(bs[k])
            k = k + 1
        wrote_any = True
    if len(out) == 0:
        return [46]
    return out


def path_join(a: List[c_int64], b: List[c_int64]) -> List[c_int64]:
    if CHECKER.pre:
        len(a) >= 0 and len(b) >= 0
    na: int = len(a)
    nb: int = len(b)
    out: List[c_int64] = []
    if nb > 0:
        if _is_slash(b[0]):
            j: int = 0
            while j < nb:
                out.append(b[j])
                j = j + 1
            return out
    if na == 0:
        j2: int = 0
        while j2 < nb:
            out.append(b[j2])
            j2 = j2 + 1
        return out
    if nb == 0:
        i0: int = 0
        while i0 < na:
            out.append(a[i0])
            i0 = i0 + 1
        return out
    end_a: int = na
    while end_a > 1 and _is_slash(a[end_a - 1]):
        end_a = end_a - 1
    i: int = 0
    while i < end_a:
        out.append(a[i])
        i = i + 1
    if not _is_slash(out[len(out) - 1]):
        out.append(47)
    j3: int = 0
    while j3 < nb:
        out.append(b[j3])
        j3 = j3 + 1
    return out


def path_parent(bs: List[c_int64]) -> List[c_int64]:
    if CHECKER.pre:
        len(bs) >= 0
    n: int = len(bs)
    if n == 0:
        return [46]
    end_idx: int = n
    while end_idx > 1 and _is_slash(bs[end_idx - 1]):
        end_idx = end_idx - 1
    if end_idx == 1:
        if _is_slash(bs[0]):
            return [47]
        return [46]
    found_slash: bool = False
    last_slash: int = 0
    i: int = 0
    while i < end_idx:
        if _is_slash(bs[i]):
            found_slash = True
            last_slash = i
        i = i + 1
    if not found_slash:
        return [46]
    p_end: int = last_slash
    while p_end > 1 and _is_slash(bs[p_end - 1]):
        p_end = p_end - 1
    if p_end == 0:
        return [47]
    out: List[c_int64] = []
    k: int = 0
    while k < p_end:
        out.append(bs[k])
        k = k + 1
    return out


def path_basename(bs: List[c_int64]) -> List[c_int64]:
    if CHECKER.pre:
        len(bs) >= 0
    n: int = len(bs)
    end_idx: int = n
    while end_idx > 0 and _is_slash(bs[end_idx - 1]):
        end_idx = end_idx - 1
    out: List[c_int64] = []
    if end_idx == 0:
        return out
    found_slash: bool = False
    last_slash: int = 0
    i: int = 0
    while i < end_idx:
        if _is_slash(bs[i]):
            found_slash = True
            last_slash = i
        i = i + 1
    start: int = 0
    if found_slash:
        start = last_slash + 1
    k: int = start
    while k < end_idx:
        out.append(bs[k])
        k = k + 1
    return out


def _find_class_end_plus1(pattern: List[c_int64], start: int) -> int:
    """Return closing ']' index + 1, or 0 if no valid closing ']' exists."""
    plen: int = len(pattern)
    j: int = start + 1
    if j >= plen:
        return 0
    p_bang: c_int64 = pattern[j]
    skip_bang: int = match p_bang:
        '!': 1
        _: 0
    j = j + skip_bang
    if j < plen:
        p_close: c_int64 = pattern[j]
        skip_close: int = match p_close:
            ']': 1
            _: 0
        j = j + skip_close
    while j < plen:
        p_cur: c_int64 = pattern[j]
        match p_cur:
            ']':
                return j + 1
            _:
                j = j + 1
    return 0


def _match_char_class(
    pattern: List[c_int64], start: int, close_idx: int, ch: c_int64
) -> bool:
    negated: bool = False
    j: int = start + 1
    if j < close_idx:
        p_neg: c_int64 = pattern[j]
        negated = match p_neg:
            '!': True
            _: False
        if negated:
            j = j + 1
    matched: bool = False
    while j < close_idx:
        c1: c_int64 = pattern[j]
        if j + 2 < close_idx:
            p_dash: c_int64 = pattern[j + 1]
            is_range: bool = match p_dash:
                '-': True
                _: False
            if is_range:
                c2: c_int64 = pattern[j + 2]
                if ch >= c1 and ch <= c2:
                    matched = True
                j = j + 3
            else:
                if ch == c1:
                    matched = True
                j = j + 1
        else:
            if ch == c1:
                matched = True
            j = j + 1
    if negated:
        return not matched
    return matched


def glob_match(pattern: List[c_int64], text: List[c_int64]) -> bool:
    if CHECKER.pre:
        len(pattern) >= 0 and len(text) >= 0
    plen: int = len(pattern)
    tlen: int = len(text)
    eq_b = (a, b) -> a == b
    prev: List[bool] = [True]
    ti: int = 0
    while ti < tlen:
        prev.append(False)
        ti = ti + 1
    pi: int = 0
    while pi < plen:
        pb: c_int64 = pattern[pi]
        curr: List[bool] = []
        pb_kind: int = match pb:
            '*': 1
            '?': 2
            '[': 3
            _: 0
        match pb_kind:
            1:
                p0: bool = prev[0]
                curr.append(p0)
                tj: int = 1
                while tj <= tlen:
                    pv: bool = prev[tj]
                    cv: bool = curr[tj - 1]
                    if pv:
                        curr.append(True)
                    else:
                        curr.append(cv)
                    tj = tj + 1
                pi = pi + 1
            2:
                curr.append(False)
                tj2: int = 1
                while tj2 <= tlen:
                    pv2: bool = prev[tj2 - 1]
                    curr.append(pv2)
                    tj2 = tj2 + 1
                pi = pi + 1
            _:
                close_p1: int = match pb_kind:
                    3: _find_class_end_plus1(pattern, pi)
                    _: 0
                if close_p1 > 0:
                    close_idx: int = close_p1 - 1
                    curr.append(False)
                    tj3: int = 1
                    while tj3 <= tlen:
                        pv3: bool = prev[tj3 - 1]
                        if pv3:
                            curr.append(
                                _match_char_class(pattern, pi, close_idx, text[tj3 - 1])
                            )
                        else:
                            curr.append(False)
                        tj3 = tj3 + 1
                    pi = close_p1
                else:
                    curr.append(False)
                    tj4: int = 1
                    while tj4 <= tlen:
                        pv4: bool = prev[tj4 - 1]
                        if pv4:
                            curr.append(eq_b(text[tj4 - 1], pb))
                        else:
                            curr.append(False)
                        tj4 = tj4 + 1
                    pi = pi + 1
        prev = curr
    return prev[tlen]


# ── Verification helpers & Lean 4 lemmas ────────────────────────


def _bytes_eq(a: List[c_int64], b: List[c_int64]) -> bool:
    if len(a) != len(b):
        return False
    i: int = 0
    n: int = len(a)
    while i < n:
        if a[i] != b[i]:
            return False
        i = i + 1
    return True


def check_path_normalize_cases() -> bool:
    # "a//b/./c/../d" -> "a/b/d"
    c1: bool = _bytes_eq(
        path_normalize([97, 47, 47, 98, 47, 46, 47, 99, 47, 46, 46, 47, 100]),
        [97, 47, 98, 47, 100],
    )
    # "/a//b/../c" -> "/a/c"
    c2: bool = _bytes_eq(
        path_normalize([47, 97, 47, 47, 98, 47, 46, 46, 47, 99]),
        [47, 97, 47, 99],
    )
    # "/.." -> "/"
    c3: bool = _bytes_eq(path_normalize([47, 46, 46]), [47])
    # "a/.." -> "."
    c4: bool = _bytes_eq(path_normalize([97, 47, 46, 46]), [46])
    # "a/../../b" -> "../b"
    c5: bool = _bytes_eq(
        path_normalize([97, 47, 46, 46, 47, 46, 46, 47, 98]),
        [46, 46, 47, 98],
    )
    # "" -> "."
    c6: bool = _bytes_eq(path_normalize([]), [46])
    if not c1 or not c2 or not c3:
        return False
    if not c4 or not c5 or not c6:
        return False
    return True


def check_path_join_cases() -> bool:
    # "a" + "b" -> "a/b"
    c1: bool = _bytes_eq(path_join([97], [98]), [97, 47, 98])
    # "a/" + "b" -> "a/b"
    c2: bool = _bytes_eq(path_join([97, 47], [98]), [97, 47, 98])
    # "/a" + "/b" -> "/b"
    c3: bool = _bytes_eq(path_join([47, 97], [47, 98]), [47, 98])
    # "/" + "a" -> "/a"
    c4: bool = _bytes_eq(path_join([47], [97]), [47, 97])
    # "" + "b" -> "b"
    c5: bool = _bytes_eq(path_join([], [98]), [98])
    if not c1 or not c2 or not c3:
        return False
    if not c4 or not c5:
        return False
    return True


def check_path_parent_basename_cases() -> bool:
    # parent("/a/b") -> "/a"
    c1: bool = _bytes_eq(path_parent([47, 97, 47, 98]), [47, 97])
    # parent("/a") -> "/"
    c2: bool = _bytes_eq(path_parent([47, 97]), [47])
    # parent("a/b") -> "a"
    c3: bool = _bytes_eq(path_parent([97, 47, 98]), [97])
    # parent("a") -> "."
    c4: bool = _bytes_eq(path_parent([97]), [46])
    # basename("/a/b/") -> "b"
    c5: bool = _bytes_eq(path_basename([47, 97, 47, 98, 47]), [98])
    # basename("/") -> ""
    c6: bool = _bytes_eq(path_basename([47]), [])
    # basename("a") -> "a"
    c7: bool = _bytes_eq(path_basename([97]), [97])
    if not c1 or not c2 or not c3 or not c4:
        return False
    if not c5 or not c6 or not c7:
        return False
    return True


def check_glob_match_cases() -> bool:
    # "*.py" matches "foo.py"
    c1: bool = glob_match([42, 46, 112, 121], [102, 111, 111, 46, 112, 121])
    # "*.py" does not match "foo.rs"
    c2: bool = not glob_match([42, 46, 112, 121], [102, 111, 111, 46, 114, 115])
    # "test_?.py" matches "test_1.py"
    c3: bool = glob_match(
        [116, 101, 115, 116, 95, 63, 46, 112, 121],
        [116, 101, 115, 116, 95, 49, 46, 112, 121],
    )
    # "test_?.py" does not match "test_12.py"
    c4: bool = not glob_match(
        [116, 101, 115, 116, 95, 63, 46, 112, 121],
        [116, 101, 115, 116, 95, 49, 50, 46, 112, 121],
    )
    # "[a-c]*.txt" matches "bar.txt"
    c5: bool = glob_match(
        [91, 97, 45, 99, 93, 42, 46, 116, 120, 116],
        [98, 97, 114, 46, 116, 120, 116],
    )
    # "[a-c]*.txt" does not match "dog.txt"
    c6: bool = not glob_match(
        [91, 97, 45, 99, 93, 42, 46, 116, 120, 116],
        [100, 111, 103, 46, 116, 120, 116],
    )
    # "[!a]b" matches "cb", not "ab"
    c7: bool = glob_match([91, 33, 97, 93, 98], [99, 98])
    c8: bool = not glob_match([91, 33, 97, 93, 98], [97, 98])
    if not c1 or not c2 or not c3 or not c4:
        return False
    if not c5 or not c6 or not c7 or not c8:
        return False
    return True


@lemma
@by("native_decide")
def lemma_path_normalize() -> bool:
    return check_path_normalize_cases()


@lemma
@by("native_decide")
def lemma_path_join() -> bool:
    return check_path_join_cases()


@lemma
@by("native_decide")
def lemma_path_parent_basename() -> bool:
    return check_path_parent_basename_cases()


@lemma
@by("native_decide")
def lemma_glob_match() -> bool:
    return check_glob_match_cases()
