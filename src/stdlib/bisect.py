"""Array bisection algorithms backed by Rust FFI + Lean 4 verified cores."""

from __future__ import annotations

from typing import Any, Callable, MutableSequence, Optional, Sequence

from ._cffi_util import load_rust_ffi

__all__ = [
    "bisect_left",
    "bisect_right",
    "bisect",
    "insort_left",
    "insort_right",
    "insort",
]

_CDEF = """
    size_t py_bisect_left_i64(const int64_t* xs, size_t len, int64_t x, size_t lo, size_t hi);
    size_t py_bisect_right_i64(const int64_t* xs, size_t len, int64_t x, size_t lo, size_t hi);
    size_t py_bisect_left_f64(const double* xs, size_t len, double x, size_t lo, size_t hi);
    size_t py_bisect_right_f64(const double* xs, size_t len, double x, size_t lo, size_t hi);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_I64_MIN = -(1 << 63)
_I64_MAX = (1 << 63) - 1


def _is_i64(v: Any) -> bool:
    return type(v) is int and _I64_MIN <= v <= _I64_MAX


def _is_i64_list(a: Any, x: Any, lo: int, hi: int) -> bool:
    if type(a) is not list or not _is_i64(x):
        return False
    for idx in range(lo, hi):
        if not _is_i64(a[idx]):
            return False
    return True


def _is_f64_list(a: Any, x: Any, lo: int, hi: int) -> bool:
    if type(a) is not list or type(x) is not float:
        return False
    for idx in range(lo, hi):
        if type(a[idx]) is not float:
            return False
    return True


def _check_bounds(a: Sequence[Any], lo: int, hi: Optional[int]) -> tuple[int, int]:
    if lo < 0:
        raise ValueError("lo must be non-negative")
    if hi is None:
        hi = len(a)
    return lo, hi


def bisect_right(
    a: Sequence[Any],
    x: Any,
    lo: int = 0,
    hi: Optional[int] = None,
    *,
    key: Optional[Callable[[Any], Any]] = None,
) -> int:
    """Return the index where to insert item x in list a, assuming a is sorted."""
    lo, hi = _check_bounds(a, lo, hi)
    if key is None:
        n = len(a)
        if 0 < n and hi <= n and lo < hi:
            if _is_i64_list(a, x, lo, hi):
                arr = _ffi.new("int64_t[]", a)
                return int(_lib.py_bisect_right_i64(arr, n, x, lo, hi))
            if _is_f64_list(a, x, lo, hi):
                arr = _ffi.new("double[]", a)
                return int(_lib.py_bisect_right_f64(arr, n, x, lo, hi))
        while lo < hi:
            mid = (lo + hi) // 2
            if x < a[mid]:
                hi = mid
            else:
                lo = mid + 1
    else:
        while lo < hi:
            mid = (lo + hi) // 2
            if x < key(a[mid]):
                hi = mid
            else:
                lo = mid + 1
    return lo


def bisect_left(
    a: Sequence[Any],
    x: Any,
    lo: int = 0,
    hi: Optional[int] = None,
    *,
    key: Optional[Callable[[Any], Any]] = None,
) -> int:
    """Return the index where to insert item x in list a, assuming a is sorted."""
    lo, hi = _check_bounds(a, lo, hi)
    if key is None:
        n = len(a)
        if 0 < n and hi <= n and lo < hi:
            if _is_i64_list(a, x, lo, hi):
                arr = _ffi.new("int64_t[]", a)
                return int(_lib.py_bisect_left_i64(arr, n, x, lo, hi))
            if _is_f64_list(a, x, lo, hi):
                arr = _ffi.new("double[]", a)
                return int(_lib.py_bisect_left_f64(arr, n, x, lo, hi))
        while lo < hi:
            mid = (lo + hi) // 2
            if a[mid] < x:
                lo = mid + 1
            else:
                hi = mid
    else:
        while lo < hi:
            mid = (lo + hi) // 2
            if key(a[mid]) < x:
                lo = mid + 1
            else:
                hi = mid
    return lo


def insort_right(
    a: MutableSequence[Any],
    x: Any,
    lo: int = 0,
    hi: Optional[int] = None,
    *,
    key: Optional[Callable[[Any], Any]] = None,
) -> None:
    """Insert item x in list a, and keep it sorted assuming a is sorted."""
    if key is None:
        idx = bisect_right(a, x, lo, hi)
    else:
        idx = bisect_right(a, key(x), lo, hi, key=key)
    a.insert(idx, x)


def insort_left(
    a: MutableSequence[Any],
    x: Any,
    lo: int = 0,
    hi: Optional[int] = None,
    *,
    key: Optional[Callable[[Any], Any]] = None,
) -> None:
    """Insert item x in list a, and keep it sorted assuming a is sorted."""
    if key is None:
        idx = bisect_left(a, x, lo, hi)
    else:
        idx = bisect_left(a, key(x), lo, hi, key=key)
    a.insert(idx, x)


bisect = bisect_right
insort = insort_right
