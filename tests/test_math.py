import math

import pytest

from stdlib.math import ceil, cos, floor, isclose, isqrt, pi, pow, sin, sqrt, tan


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
    for n in [0, 1, 2, 3, 4, 8, 9, 15, 16, 99, 100, 10_000]:
        assert isqrt(n) == math.isqrt(n)
    with pytest.raises(ValueError):
        isqrt(-5)
