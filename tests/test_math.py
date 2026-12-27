import math

import pytest

from stdlib.math import (
    ceil,
    comb,
    cos,
    e,
    exp,
    factorial,
    floor,
    gcd,
    inf,
    isclose,
    isinf,
    isnan,
    isqrt,
    lcm,
    log,
    log2,
    log10,
    nan,
    perm,
    pi,
    pow,
    sin,
    sqrt,
    tan,
    tau,
)


# Test cases
def test_sin():
    test_values = [0, math.pi / 6, math.pi / 4, math.pi / 3, math.pi / 2, math.pi]
    for x in test_values:
        custom_result = sin(x)
        math_result = math.sin(x)
        assert math.isclose(
            custom_result, math_result, rel_tol=1e-9
        ), f"sin({x}) failed: {custom_result} != {math_result}"
    print("All sin() tests passed!")


def test_cos():
    test_values = [0, math.pi / 6, math.pi / 4, math.pi / 3, math.pi / 2, math.pi]
    for x in test_values:
        custom_result = cos(x)
        math_result = math.cos(x)
        assert math.isclose(
            custom_result, math_result, rel_tol=1e-9
        ), f"cos({x}) failed: {custom_result} != {math_result}"
    print("All cos() tests passed!")


def test_tan():
    test_values = [0, math.pi / 6, math.pi / 4, math.pi / 3]
    for x in test_values:
        custom_result = tan(x)
        math_result = math.tan(x)
        assert math.isclose(
            custom_result, math_result, rel_tol=1e-9
        ), f"tan({x}) failed: {custom_result} != {math_result}"
    print("All tan() tests passed!")


def test_sqrt():
    test_values = [0, 1, 2, 4, 9, 16, 25]
    for x in test_values:
        custom_result = sqrt(x)
        math_result = math.sqrt(x)
        assert math.isclose(
            custom_result, math_result, rel_tol=1e-9
        ), f"sqrt({x}) failed: {custom_result} != {math_result}"
    with pytest.raises(ValueError):
        sqrt(-1.0)
    print("All sqrt() tests passed!")


def test_pow():
    test_values = [(0, 1), (2, 3), (3, 2), (4, 0.5), (10, -1)]
    for x, y in test_values:
        custom_result = pow(x, y)
        math_result = math.pow(x, y)
        assert math.isclose(
            custom_result, math_result, rel_tol=1e-9
        ), f"pow({x}, {y}) failed: {custom_result} != {math_result}"
    print("All pow() tests passed!")


def test_pi():
    assert math.isclose(pi, math.pi, rel_tol=1e-15)
    assert math.isclose(e, math.e, rel_tol=1e-15)
    assert math.isclose(tau, math.tau, rel_tol=1e-15)


def test_floor():
    cases = [0.0, 1.0, 1.2, 1.9, -0.1, -1.2, -2.0, 3.7, -3.7]
    for x in cases:
        res = floor(x)
        assert isinstance(res, int)
        assert res == math.floor(x)
    with pytest.raises(ValueError):
        floor(float("nan"))
    with pytest.raises(OverflowError):
        floor(float("inf"))


def test_ceil():
    cases = [0.0, 1.0, 1.2, 1.9, -0.1, -1.2, -2.0, 3.7, -3.7]
    for x in cases:
        res = ceil(x)
        assert isinstance(res, int)
        assert res == math.ceil(x)
    with pytest.raises(ValueError):
        ceil(float("nan"))
    with pytest.raises(OverflowError):
        ceil(float("-inf"))


def test_isclose():
    assert isclose(1.0, 1.0 + 1e-10) is True
    assert isclose(1.0, 1.0 + 1e-8) is False
    assert isclose(0.0, 1e-10, abs_tol=1e-9) is True
    assert isclose(0.0, 1e-8, abs_tol=1e-9) is False
    assert isclose(100.0, 100.5, rel_tol=0.01) is True
    assert isclose(float("inf"), float("inf")) is True
    assert isclose(float("inf"), 1.0) is False
    assert isclose(float("nan"), float("nan")) is False
    with pytest.raises(ValueError):
        isclose(1.0, 1.0, rel_tol=-1.0)
    with pytest.raises(ValueError):
        isclose(1.0, 1.0, abs_tol=-1.0)


def test_isqrt():
    for n in [0, 1, 2, 3, 4, 8, 9, 15, 16, 99, 100, 10_000, 10**30 + 7]:
        assert isqrt(n) == math.isqrt(n)
    with pytest.raises(ValueError):
        isqrt(-5)


def test_isnan_and_isinf():
    for x in [0.0, -0.0, 1.5, -3.2, inf, -inf, nan, -nan]:
        assert isnan(x) == math.isnan(x)
        assert isinf(x) == math.isinf(x)


def test_exp():
    for x in [-1000.0, -10.0, -1.0, 0.0, 0.5, 1.0, 2.0, 10.0, 100.0]:
        assert math.isclose(exp(x), math.exp(x), rel_tol=1e-12, abs_tol=1e-15)
    assert exp(inf) == inf
    assert exp(-inf) == 0.0
    assert math.isnan(exp(nan))
    with pytest.raises(OverflowError):
        exp(1000.0)


def test_log_log2_log10():
    for x in [1e-10, 0.25, 0.5, 1.0, math.e, 2.0, 8.0, 10.0, 1000.0]:
        assert math.isclose(log(x), math.log(x), rel_tol=1e-12, abs_tol=1e-15)
        assert math.isclose(log2(x), math.log2(x), rel_tol=1e-12, abs_tol=1e-15)
        assert math.isclose(log10(x), math.log10(x), rel_tol=1e-12, abs_tol=1e-15)
    for x, base in [(8.0, 2.0), (1000.0, 10.0), (81.0, 3.0), (2.5, 7.0)]:
        assert math.isclose(
            log(x, base), math.log(x, base), rel_tol=1e-12, abs_tol=1e-15
        )
    assert math.isinf(log(inf))
    assert math.isnan(log(nan))
    with pytest.raises(ValueError):
        log(0.0)
    with pytest.raises(ValueError):
        log(-1.0)
    with pytest.raises(ValueError):
        log(10.0, -2.0)
    with pytest.raises(ZeroDivisionError):
        log(10.0, 1.0)
    with pytest.raises(ValueError):
        log2(0.0)
    with pytest.raises(ValueError):
        log10(-5.0)


def test_gcd_variadic_and_bigint():
    cases = [
        (),
        (0,),
        (-12,),
        (48, 18),
        (-48, 18),
        (48, -18),
        (-48, -18),
        (0, 7),
        (7, 0),
        (12, 18, 24),
        (100, 75, 50, 25, 10),
        (17, 19, 23),
        (10**30 * 6, 10**30 * 10, 10**30 * 15),
    ]
    for args in cases:
        assert gcd(*args) == math.gcd(*args), f"gcd{args}"
    assert gcd(-(1 << 63), 8) == math.gcd(-(1 << 63), 8)
    with pytest.raises(TypeError):
        gcd(1.5, 2)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        gcd(1, 2.5)  # type: ignore[arg-type]


def test_lcm_variadic_and_bigint():
    cases = [
        (),
        (0,),
        (-12,),
        (0, 5),
        (5, 0),
        (4, 6),
        (-12, 18),
        (4, 6, 10),
        (2, 3, 5, 7, 11),
        (10**12, 10**12 + 2),
        (10**25 * 2, 10**25 * 3),
    ]
    for args in cases:
        assert lcm(*args) == math.lcm(*args), f"lcm{args}"
    assert lcm(-(1 << 63), 3) == math.lcm(-(1 << 63), 3)
    with pytest.raises(TypeError):
        lcm(2, 3.0)  # type: ignore[arg-type]


def test_factorial():
    for n in [0, 1, 2, 5, 10, 20, 21, 50, 100]:
        assert factorial(n) == math.factorial(n)
    with pytest.raises(ValueError):
        factorial(-1)
    with pytest.raises(TypeError):
        factorial(3.5)  # type: ignore[arg-type]


def test_comb_and_perm():
    for n in range(0, 15):
        for k in range(0, n + 3):
            assert comb(n, k) == math.comb(n, k)
            assert perm(n, k) == math.perm(n, k)
        assert perm(n) == math.perm(n)
    # Larger values hitting big-int fallback
    assert comb(100, 50) == math.comb(100, 50)
    assert comb(1000, 5) == math.comb(1000, 5)
    assert perm(40, 20) == math.perm(40, 20)
    with pytest.raises(ValueError):
        comb(-1, 2)
    with pytest.raises(ValueError):
        comb(5, -1)
    with pytest.raises(ValueError):
        perm(-1, 2)
    with pytest.raises(ValueError):
        perm(5, -1)
