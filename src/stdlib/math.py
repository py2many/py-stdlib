import math as _py_math
import operator as _operator

from stdlib._cffi_util import load_rust_ffi

_CDEF = """
    double py_math_sin(double x);
    double py_math_cos(double x);
    double py_math_tan(double x);
    double py_math_sqrt(double x);
    double py_math_pow(double x, double y);
    double py_math_floor(double x);
    double py_math_ceil(double x);
    int32_t py_math_isqrt(int32_t n);
    int32_t py_math_clamp_nonneg(int32_t n);
    int32_t py_math_isclose(double a, double b, double rel_tol, double abs_tol);

    int64_t py_math_gcd(int64_t a, int64_t b);
    int64_t py_math_lcm(int64_t a, int64_t b);
    int64_t py_math_factorial(int64_t n);
    int64_t py_math_comb(int64_t n, int64_t k);
    int64_t py_math_perm(int64_t n, int64_t k);
    double py_math_log(double x);
    double py_math_log2(double x);
    double py_math_log10(double x);
    double py_math_exp(double x);
    int32_t py_math_isnan(double x);
    int32_t py_math_isinf(double x);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_I64_MAX = (1 << 63) - 1
_I64_MIN_SAFE = -_I64_MAX

pi: float = 3.14159265358979323846
e: float = 2.71828182845904523536
tau: float = 6.283185307179586476925286766559
inf: float = float("inf")
nan: float = float("nan")


def sin(x: float) -> float:
    return float(_lib.py_math_sin(float(x)))


def cos(x: float) -> float:
    return float(_lib.py_math_cos(float(x)))


def tan(x: float) -> float:
    return float(_lib.py_math_tan(float(x)))


def sqrt(x: float) -> float:
    xf = float(x)
    if xf < 0.0:
        raise ValueError("math domain error")
    return float(_lib.py_math_sqrt(xf))


def pow(x: float, y: float) -> float:
    return float(_lib.py_math_pow(float(x), float(y)))


def floor(x: float) -> int:
    xf = float(x)
    if isnan(xf):
        raise ValueError("cannot convert float NaN to integer")
    if isinf(xf):
        raise OverflowError("cannot convert float infinity to integer")
    return int(_lib.py_math_floor(xf))


def ceil(x: float) -> int:
    xf = float(x)
    if isnan(xf):
        raise ValueError("cannot convert float NaN to integer")
    if isinf(xf):
        raise OverflowError("cannot convert float infinity to integer")
    return int(_lib.py_math_ceil(xf))


def isclose(
    a: float,
    b: float,
    *,
    rel_tol: float = 1e-09,
    abs_tol: float = 0.0,
) -> bool:
    rc = int(_lib.py_math_isclose(float(a), float(b), float(rel_tol), float(abs_tol)))
    if rc < 0:
        raise ValueError("tolerances must be non-negative")
    return rc != 0


def isqrt(n: int) -> int:
    n = _operator.index(n)
    if n < 0:
        raise ValueError("isqrt() argument must be nonnegative")
    if n <= 2_147_483_647:
        return int(_lib.py_math_isqrt(n))
    return _py_math.isqrt(n)


def isnan(x: float) -> bool:
    return int(_lib.py_math_isnan(float(x))) != 0


def isinf(x: float) -> bool:
    return int(_lib.py_math_isinf(float(x))) != 0


def exp(x: float) -> float:
    xf = float(x)
    if isnan(xf):
        return nan
    if isinf(xf):
        return inf if xf > 0.0 else 0.0
    res = float(_lib.py_math_exp(xf))
    if isinf(res):
        raise OverflowError("math range error")
    return res


def log(x: float, base: float | None = None) -> float:
    xf = float(x)
    if isnan(xf):
        return nan
    if xf <= 0.0:
        raise ValueError("math domain error")
    lx = float(_lib.py_math_log(xf))
    if base is None:
        return lx
    bf = float(base)
    if isnan(bf):
        return nan
    if bf <= 0.0:
        raise ValueError("math domain error")
    if bf == 1.0:
        raise ZeroDivisionError("float division by zero")
    return lx / float(_lib.py_math_log(bf))


def log2(x: float) -> float:
    xf = float(x)
    if isnan(xf):
        return nan
    if xf <= 0.0:
        raise ValueError("math domain error")
    return float(_lib.py_math_log2(xf))


def log10(x: float) -> float:
    xf = float(x)
    if isnan(xf):
        return nan
    if xf <= 0.0:
        raise ValueError("math domain error")
    return float(_lib.py_math_log10(xf))


def _gcd2(a: int, b: int) -> int:
    if _I64_MIN_SAFE <= a <= _I64_MAX and _I64_MIN_SAFE <= b <= _I64_MAX:
        rc = int(_lib.py_math_gcd(a, b))
        if rc >= 0:
            return rc
    x = abs(a)
    y = abs(b)
    while y != 0:
        x, y = y, x % y
    return x


def gcd(*integers: int) -> int:
    if not integers:
        return 0
    vals = [_operator.index(v) for v in integers]
    acc = abs(vals[0])
    for v in vals[1:]:
        if acc == 1:
            return 1
        acc = _gcd2(acc, v)
    return acc


def _lcm2(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    if _I64_MIN_SAFE <= a <= _I64_MAX and _I64_MIN_SAFE <= b <= _I64_MAX:
        rc = int(_lib.py_math_lcm(a, b))
        if rc >= 0:
            return rc
    ax = abs(a)
    bx = abs(b)
    return (ax // _gcd2(ax, bx)) * bx


def lcm(*integers: int) -> int:
    if not integers:
        return 1
    vals = [_operator.index(v) for v in integers]
    acc = abs(vals[0])
    for v in vals[1:]:
        if acc == 0 or v == 0:
            return 0
        acc = _lcm2(acc, v)
    return acc


def factorial(n: int) -> int:
    n = _operator.index(n)
    if n < 0:
        raise ValueError("factorial() not defined for negative values")
    if n <= 20:
        return int(_lib.py_math_factorial(n))
    res = int(_lib.py_math_factorial(20))
    for i in range(21, n + 1):
        res *= i
    return res


def comb(n: int, k: int) -> int:
    n = _operator.index(n)
    k = _operator.index(k)
    if n < 0:
        raise ValueError("n must be a non-negative integer")
    if k < 0:
        raise ValueError("k must be a non-negative integer")
    if k > n:
        return 0
    if n <= _I64_MAX and k <= _I64_MAX:
        rc = int(_lib.py_math_comb(n, k))
        if rc >= 0:
            return rc
    kk = min(k, n - k)
    res = 1
    for i in range(1, kk + 1):
        res = (res * (n - kk + i)) // i
    return res


def perm(n: int, k: int | None = None) -> int:
    n = _operator.index(n)
    if n < 0:
        raise ValueError("n must be a non-negative integer")
    if k is None:
        return factorial(n)
    k = _operator.index(k)
    if k < 0:
        raise ValueError("k must be a non-negative integer")
    if k > n:
        return 0
    if n <= _I64_MAX and k <= _I64_MAX:
        rc = int(_lib.py_math_perm(n, k))
        if rc >= 0:
            return rc
    res = 1
    for i in range(k):
        res *= n - i
    return res


if __name__ == "__main__":
    import math

    x = 1.0
    print(f"sin({x}) = {sin(x)} (Python math.sin: {math.sin(x)})")
    print(f"cos({x}) = {cos(x)} (Python math.cos: {math.cos(x)})")
