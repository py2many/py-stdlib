from decimal import Decimal
from fractions import Fraction
import math
import statistics as py_stats

import pytest

from stdlib import statistics as s


def test_statistics_error_hierarchy():
    assert issubclass(s.StatisticsError, ValueError)


def test_mean_and_fmean():
    datasets = [
        [1],
        [1, 2, 3, 4],
        [1, 2, 3, 4, 5],
        [-5, 0, 5, 10],
        [1.5, 2.5, 3.5, 4.75],
    ]
    for data in datasets:
        assert math.isclose(s.mean(data), py_stats.mean(data), rel_tol=1e-12)
        assert isinstance(s.fmean(data), float)
        assert math.isclose(s.fmean(data), py_stats.fmean(data), rel_tol=1e-12)

    assert s.mean([Fraction(1, 2), Fraction(3, 2)]) == py_stats.mean(
        [Fraction(1, 2), Fraction(3, 2)]
    )
    assert s.mean([Decimal("1.5"), Decimal("2.5")]) == py_stats.mean(
        [Decimal("1.5"), Decimal("2.5")]
    )
    assert math.isclose(
        s.fmean([10, 20, 30], [1, 2, 1]),
        py_stats.fmean([10, 20, 30], [1, 2, 1]),
        rel_tol=1e-12,
    )
    with pytest.raises(s.StatisticsError):
        s.mean([])
    with pytest.raises(s.StatisticsError):
        s.fmean([])


def test_median():
    datasets = [
        [42],
        [3, 1, 2],
        [1, 3, 5, 7],
        [10, -2, 4, 0, 8],
        [1.5, 3.5, 2.0, 4.0],
        [Decimal("1.1"), Decimal("3.3"), Decimal("2.2")],
        [Fraction(1, 4), Fraction(3, 4)],
    ]
    for data in datasets:
        assert s.median(data) == py_stats.median(data)
    with pytest.raises(s.StatisticsError):
        s.median([])


def test_variance_and_pvariance():
    datasets = [
        [1, 2, 3, 4, 5],
        [2.75, 1.75, 1.25, 0.25, 0.5, 1.25, 3.5],
        [-10, -5, 0, 5, 10],
        [7, 7, 7, 7],
    ]
    for data in datasets:
        assert math.isclose(
            s.variance(data), py_stats.variance(data), rel_tol=1e-12, abs_tol=1e-15
        )
        assert math.isclose(
            s.pvariance(data), py_stats.pvariance(data), rel_tol=1e-12, abs_tol=1e-15
        )
        m = py_stats.mean(data)
        assert math.isclose(
            s.variance(data, m),
            py_stats.variance(data, m),
            rel_tol=1e-12,
            abs_tol=1e-15,
        )
        assert math.isclose(
            s.pvariance(data, m),
            py_stats.pvariance(data, m),
            rel_tol=1e-12,
            abs_tol=1e-15,
        )
    assert s.pvariance([5]) == 0
    with pytest.raises(s.StatisticsError):
        s.variance([])
    with pytest.raises(s.StatisticsError):
        s.variance([5])
    with pytest.raises(s.StatisticsError):
        s.pvariance([])


def test_stdev_and_pstdev():
    datasets = [
        [1, 2, 3, 4, 5],
        [1.5, 2.5, 2.5, 2.75, 3.25, 4.75],
        [-3, -1, 0, 1, 3],
    ]
    for data in datasets:
        assert math.isclose(
            s.stdev(data), py_stats.stdev(data), rel_tol=1e-12, abs_tol=1e-15
        )
        assert math.isclose(
            s.pstdev(data), py_stats.pstdev(data), rel_tol=1e-12, abs_tol=1e-15
        )
    assert s.pstdev([9]) == 0.0
    with pytest.raises(s.StatisticsError):
        s.stdev([1])
    with pytest.raises(s.StatisticsError):
        s.pstdev([])


def test_mode_and_multimode():
    cases = [
        [42],
        [1, 1, 2, 3, 3, 3, 3, 4],
        [5, 1, 1, 5, 2],
        [-1, 2, -1, 3],
        ["red", "blue", "blue", "red", "green", "red", "red"],
        [10**30, 1, 10**30, 2],
    ]
    for data in cases:
        assert s.mode(data) == py_stats.mode(data)
        assert s.multimode(data) == py_stats.multimode(data)
    assert s.multimode([]) == []
    with pytest.raises(s.StatisticsError):
        s.mode([])
