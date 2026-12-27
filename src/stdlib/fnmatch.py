"""Filename matching with shell patterns, backed by Rust FFI + Lean 4 verified core."""

from __future__ import annotations

import os
import posixpath
from typing import Iterable, List, TypeVar

from ._cffi_util import load_rust_ffi

__all__ = ["filter", "fnmatch", "fnmatchcase"]

_CDEF = """
    int32_t py_fnmatch_case(
        const uint8_t* pat, size_t pat_len,
        const uint8_t* name, size_t name_len
    );
"""

_ffi, _lib = load_rust_ffi(_CDEF)

AnyStr = TypeVar("AnyStr", str, bytes)


def _find_class_end(pat: str, start: int) -> int:
    plen = len(pat)
    j = start + 1
    if j >= plen:
        return 0
    if pat[j] == "!":
        j += 1
    if j < plen and pat[j] == "]":
        j += 1
    while j < plen:
        if pat[j] == "]":
            return j + 1
        j += 1
    return 0


def _match_char_class_str(pat: str, start: int, close_idx: int, ch: str) -> bool:
    negated = False
    j = start + 1
    if j < close_idx and pat[j] == "!":
        negated = True
        j += 1
    matched = False
    while j < close_idx:
        c1 = pat[j]
        if j + 2 < close_idx and pat[j + 1] == "-":
            c2 = pat[j + 2]
            if c1 <= ch <= c2:
                matched = True
            j += 3
            continue
        if ch == c1:
            matched = True
        j += 1
    return not matched if negated else matched


def _fnmatch_unicode_dp(name: str, pat: str) -> bool:
    """Codepoint-level DP glob matcher matching fnmatch_bytes for non-ASCII str."""
    plen = len(pat)
    tlen = len(name)
    prev = [False] * (tlen + 1)
    prev[0] = True
    pi = 0
    while pi < plen:
        pb = pat[pi]
        if pb == "*":
            curr = [prev[0]]
            for tj in range(1, tlen + 1):
                curr.append(prev[tj] or curr[tj - 1])
            prev = curr
            pi += 1
        elif pb == "?":
            curr = [False]
            for tj in range(1, tlen + 1):
                curr.append(prev[tj - 1])
            prev = curr
            pi += 1
        elif pb == "[":
            close_p1 = _find_class_end(pat, pi)
            if close_p1 == 0:
                curr = [False]
                for tj in range(1, tlen + 1):
                    curr.append(prev[tj - 1] and name[tj - 1] == "[")
                prev = curr
                pi += 1
            else:
                close_idx = close_p1 - 1
                curr = [False]
                for tj in range(1, tlen + 1):
                    hit = prev[tj - 1] and _match_char_class_str(
                        pat, pi, close_idx, name[tj - 1]
                    )
                    curr.append(hit)
                prev = curr
                pi = close_p1
        else:
            curr = [False]
            for tj in range(1, tlen + 1):
                curr.append(prev[tj - 1] and name[tj - 1] == pb)
            prev = curr
            pi += 1
    return prev[tlen]


def fnmatchcase(name: AnyStr, pat: AnyStr) -> bool:
    """Test whether FILENAME matches PATTERN, including case."""
    if isinstance(name, bytes) and isinstance(pat, bytes):
        return bool(_lib.py_fnmatch_case(pat, len(pat), name, len(name)))
    if isinstance(name, str) and isinstance(pat, str):
        if name.isascii() and pat.isascii():
            pat_b = pat.encode("ascii")
            name_b = name.encode("ascii")
            return bool(_lib.py_fnmatch_case(pat_b, len(pat_b), name_b, len(name_b)))
        return _fnmatch_unicode_dp(name, pat)
    raise TypeError(
        f"cannot use a {type(pat).__name__} pattern on a {type(name).__name__} object"
    )


def fnmatch(name: AnyStr, pat: AnyStr) -> bool:
    """Test whether FILENAME matches PATTERN.

    Patterns are Unix shell style:
      *       matches everything
      ?       matches any single character
      [seq]   matches any character in seq
      [!seq]  matches any char not in seq
    """
    name = os.path.normcase(name)
    pat = os.path.normcase(pat)
    return fnmatchcase(name, pat)


def filter(names: Iterable[AnyStr], pat: AnyStr) -> List[AnyStr]:
    """Construct a list from those elements of the iterable NAMES that match PAT."""
    result: List[AnyStr] = []
    pat = os.path.normcase(pat)
    if isinstance(pat, bytes):
        for name in names:
            if fnmatchcase(name, pat):
                result.append(name)
    elif os.path.normcase is posixpath.normcase:
        for name in names:
            if fnmatchcase(name, pat):
                result.append(name)
    else:
        for name in names:
            if fnmatchcase(os.path.normcase(name), pat):
                result.append(name)
    return result
