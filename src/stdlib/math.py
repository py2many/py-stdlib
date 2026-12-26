import math as _py_math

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
"""

_ffi, _lib = load_rust_ffi(_CDEF)

pi: float = 3.14159265358979323846
e: float = 2.71828182845904523536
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
    if _py_math.isnan(xf):
        raise ValueError("cannot convert float NaN to integer")
    if _py_math.isinf(xf):
        raise OverflowError("cannot convert float infinity to integer")
    return int(_lib.py_math_floor(xf))


def ceil(x: float) -> int:
    xf = float(x)
    if _py_math.isnan(xf):
        raise ValueError("cannot convert float NaN to integer")
    if _py_math.isinf(xf):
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
    if n < 0:
        raise ValueError("isqrt() argument must be nonnegative")
    if n <= 2_147_483_647:
        return int(_lib.py_math_isqrt(n))
    return _py_math.isqrt(n)


if __name__ == "__main__":
    import math

    x = 1.0
    print(f"sin({x}) = {sin(x)} (Python math.sin: {math.sin(x)})")
    print(f"cos({x}) = {cos(x)} (Python math.cos: {math.cos(x)})")
