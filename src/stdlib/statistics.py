"""Verified statistics module backed by Rust/Static Python cores."""

from __future__ import annotations

from collections import Counter
from decimal import Decimal as _Decimal
from fractions import Fraction as _Fraction
import math as _math
from typing import Any, Iterable, List

from stdlib._cffi_util import load_rust_ffi

_CDEF = """
    int32_t py_stats_mean(const double* ptr, size_t len, double* out);
    int32_t py_stats_variance(const double* ptr, size_t len, int32_t ddof, double* out);
    int32_t py_stats_stdev(const double* ptr, size_t len, int32_t ddof, double* out);
    int32_t py_stats_median(const double* ptr, size_t len, double* out);
    int32_t py_stats_mode_index_i64(const int64_t* ptr, size_t len, int64_t* out);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_I64_MIN = -(1 << 63)
_I64_MAX = (1 << 63) - 1


class StatisticsError(ValueError):
    """Error raised for statistics-related failures."""


def _is_real_primitive(x: Any) -> bool:
    return isinstance(x, (int, float))


def _is_exact_ratio_or_dec(data: list[Any]) -> bool:
    return any(isinstance(x, (_Decimal, _Fraction)) for x in data)


def _to_f64_array(data: list[Any]):
    arr = _ffi.new("double[]", len(data))
    for i, v in enumerate(data):
        arr[i] = float(v)
    return arr


def _is_all_i64(data: list[Any]) -> bool:
    for v in data:
        if type(v) is not int:
            return False
        if v < _I64_MIN or v > _I64_MAX:
            return False
    return True


def _mean_exact(data: list[Any]) -> Any:
    if any(isinstance(x, _Decimal) for x in data):
        total = _Decimal(0)
        for x in data:
            total += x if isinstance(x, _Decimal) else _Decimal(x)
        return total / _Decimal(len(data))
    if any(isinstance(x, _Fraction) for x in data):
        total_f = _Fraction(0, 1)
        for x in data:
            total_f += x if isinstance(x, _Fraction) else _Fraction(x)
        return total_f / len(data)
    arr = _to_f64_array(data)
    out = _ffi.new("double *")
    rc = int(_lib.py_stats_mean(arr, len(data), out))
    if rc != 0:
        raise StatisticsError("mean failed")
    return float(out[0])


def mean(data: Iterable[Any]) -> Any:
    items = list(data)
    if not items:
        raise StatisticsError("mean requires at least one data point")
    return _mean_exact(items)


def fmean(data: Iterable[Any], weights: Iterable[float] | None = None) -> float:
    items = list(data)
    if not items:
        raise StatisticsError("fmean requires at least one data point")
    if weights is None:
        if all(_is_real_primitive(x) for x in items):
            arr = _to_f64_array(items)
            out = _ffi.new("double *")
            rc = int(_lib.py_stats_mean(arr, len(items), out))
            if rc != 0:
                raise StatisticsError("fmean failed")
            return float(out[0])
        return sum(float(x) for x in items) / len(items)
    ws = [float(w) for w in weights]
    if len(ws) != len(items):
        raise ValueError("weighted mean requires equal lengths")
    total_w = sum(ws)
    if total_w == 0.0:
        raise StatisticsError("weights must not sum to zero")
    return sum(float(x) * w for x, w in zip(items, ws)) / total_w


def median(data: Iterable[Any]) -> Any:
    items = list(data)
    n = len(items)
    if n == 0:
        raise StatisticsError("no median for empty data")
    if _is_exact_ratio_or_dec(items) or not all(_is_real_primitive(x) for x in items):
        s = sorted(items)
        i = n // 2
        if n % 2 == 1:
            return s[i]
        return (s[i - 1] + s[i]) / 2
    if all(type(x) is int for x in items) and n % 2 == 1:
        s = sorted(items)
        return s[n // 2]
    arr = _to_f64_array(items)
    out = _ffi.new("double *")
    rc = int(_lib.py_stats_median(arr, n, out))
    if rc != 0:
        raise StatisticsError("median failed")
    return float(out[0])


def _variance_dispatch(data: list[Any], ddof: int, center: Any) -> Any:
    n = len(data)
    if center is None and not _is_exact_ratio_or_dec(data):
        if all(_is_real_primitive(x) for x in data):
            arr = _to_f64_array(data)
            out = _ffi.new("double *")
            rc = int(_lib.py_stats_variance(arr, n, ddof, out))
            if rc != 0:
                raise StatisticsError("variance failed")
            return float(out[0])
    if any(isinstance(x, _Decimal) for x in data) or isinstance(center, _Decimal):
        c = _mean_exact(data) if center is None else center
        if not isinstance(c, _Decimal):
            c = _Decimal(c)
        acc = _Decimal(0)
        for x in data:
            xd = x if isinstance(x, _Decimal) else _Decimal(x)
            d = xd - c
            acc += d * d
        return acc / _Decimal(n - ddof)
    if any(isinstance(x, _Fraction) for x in data) or isinstance(center, _Fraction):
        c = _mean_exact(data) if center is None else center
        if not isinstance(c, _Fraction):
            c = _Fraction(c)
        acc_f = _Fraction(0, 1)
        for x in data:
            xf = x if isinstance(x, _Fraction) else _Fraction(x)
            d = xf - c
            acc_f += d * d
        return acc_f / (n - ddof)
    c = float(mean(data) if center is None else center)
    return sum((float(x) - c) ** 2 for x in data) / (n - ddof)


def variance(data: Iterable[Any], xbar: Any = None) -> Any:
    items = list(data)
    if len(items) < 2:
        raise StatisticsError("variance requires at least two data points")
    return _variance_dispatch(items, 1, xbar)


def pvariance(data: Iterable[Any], mu: Any = None) -> Any:
    items = list(data)
    if len(items) < 1:
        raise StatisticsError("pvariance requires at least one data point")
    return _variance_dispatch(items, 0, mu)


def stdev(data: Iterable[Any], xbar: Any = None) -> float:
    items = list(data)
    if len(items) < 2:
        raise StatisticsError("stdev requires at least two data points")
    if xbar is None and not _is_exact_ratio_or_dec(items):
        if all(_is_real_primitive(x) for x in items):
            arr = _to_f64_array(items)
            out = _ffi.new("double *")
            rc = int(_lib.py_stats_stdev(arr, len(items), 1, out))
            if rc != 0:
                raise StatisticsError("stdev failed")
            return float(out[0])
    v = _variance_dispatch(items, 1, xbar)
    return v.sqrt() if isinstance(v, _Decimal) else _math.sqrt(float(v))


def pstdev(data: Iterable[Any], mu: Any = None) -> float:
    items = list(data)
    if len(items) < 1:
        raise StatisticsError("pstdev requires at least one data point")
    if mu is None and not _is_exact_ratio_or_dec(items):
        if all(_is_real_primitive(x) for x in items):
            arr = _to_f64_array(items)
            out = _ffi.new("double *")
            rc = int(_lib.py_stats_stdev(arr, len(items), 0, out))
            if rc != 0:
                raise StatisticsError("pstdev failed")
            return float(out[0])
    v = _variance_dispatch(items, 0, mu)
    return v.sqrt() if isinstance(v, _Decimal) else _math.sqrt(float(v))


def mode(data: Iterable[Any]) -> Any:
    items = list(data)
    if not items:
        raise StatisticsError("no mode for empty data")
    if _is_all_i64(items):
        arr = _ffi.new("int64_t[]", len(items))
        for i, v in enumerate(items):
            arr[i] = v
        out = _ffi.new("int64_t *")
        rc = int(_lib.py_stats_mode_index_i64(arr, len(items), out))
        if rc == 0:
            idx = int(out[0])
            return items[idx]
    return Counter(items).most_common(1)[0][0]


def multimode(data: Iterable[Any]) -> List[Any]:
    items = list(data)
    if not items:
        return []
    counts = Counter(items)
    max_count = max(counts.values())
    return [k for k, v in counts.items() if v == max_count]
