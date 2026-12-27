import bisect as py_bisect

import pytest

from stdlib import bisect as my_bisect


def test_bisect_int_differential():
    arr = [-100, -10, 0, 1, 2, 2, 2, 5, 9, 42]
    queries = [-200, -100, -50, -10, 0, 1, 2, 3, 5, 9, 42, 100]
    for x in queries:
        assert my_bisect.bisect_left(arr, x) == py_bisect.bisect_left(arr, x)
        assert my_bisect.bisect_right(arr, x) == py_bisect.bisect_right(arr, x)
        assert my_bisect.bisect(arr, x) == py_bisect.bisect(arr, x)


def test_bisect_float_differential():
    arr = [-3.5, -1.0, 0.0, 0.0, 1.25, 2.5, 10.0, 99.9]
    queries = [-10.0, -3.5, -2.0, 0.0, 0.5, 1.25, 2.5, 50.0, 100.0]
    for x in queries:
        assert my_bisect.bisect_left(arr, x) == py_bisect.bisect_left(arr, x)
        assert my_bisect.bisect_right(arr, x) == py_bisect.bisect_right(arr, x)


def test_bisect_bounds_and_errors():
    arr = [1, 2, 2, 2, 3, 4, 5]
    for lo in (0, 1, 3, 7):
        for hi in (None, lo, min(lo + 2, 7), 7):
            assert my_bisect.bisect_left(arr, 2, lo, hi) == py_bisect.bisect_left(
                arr, 2, lo, hi
            )
            assert my_bisect.bisect_right(arr, 2, lo, hi) == py_bisect.bisect_right(
                arr, 2, lo, hi
            )
    assert my_bisect.bisect_left([], 1) == py_bisect.bisect_left([], 1)
    assert my_bisect.bisect_right([], 1) == py_bisect.bisect_right([], 1)
    with pytest.raises(ValueError):
        my_bisect.bisect_left(arr, 2, -1)
    with pytest.raises(ValueError):
        my_bisect.bisect_right(arr, 2, -1)


def test_bisect_generic_and_big_ints():
    words = ["apple", "banana", "cherry", "cherry", "date"]
    for w in ["aardvark", "apple", "cherry", "elderberry"]:
        assert my_bisect.bisect_left(words, w) == py_bisect.bisect_left(words, w)
        assert my_bisect.bisect_right(words, w) == py_bisect.bisect_right(words, w)

    # Values exceeding signed 64-bit integer range use Python fallback cleanly.
    big = [-(1 << 80), 0, 1 << 80, 1 << 100]
    assert my_bisect.bisect_left(big, 1 << 80) == py_bisect.bisect_left(big, 1 << 80)
    assert my_bisect.bisect_right(big, 1 << 80) == py_bisect.bisect_right(big, 1 << 80)

    # Tuples (non-list sequence)
    tup = (1, 3, 5, 7)
    assert my_bisect.bisect_left(tup, 4) == py_bisect.bisect_left(tup, 4)
    assert my_bisect.bisect_right(tup, 5) == py_bisect.bisect_right(tup, 5)


def test_bisect_and_insort_with_key():
    data = [("a", 1), ("b", 2), ("c", 2), ("d", 5)]
    key = lambda item: item[1]
    assert my_bisect.bisect_left(data, 2, key=key) == py_bisect.bisect_left(
        data, 2, key=key
    )
    assert my_bisect.bisect_right(data, 2, key=key) == py_bisect.bisect_right(
        data, 2, key=key
    )

    m_left = list(data)
    p_left = list(data)
    my_bisect.insort_left(m_left, ("x", 2), key=key)
    py_bisect.insort_left(p_left, ("x", 2), key=key)
    assert m_left == p_left

    m_right = list(data)
    p_right = list(data)
    my_bisect.insort_right(m_right, ("x", 2), key=key)
    py_bisect.insort_right(p_right, ("x", 2), key=key)
    assert m_right == p_right


def test_insort_variants():
    m1 = [1, 2, 2, 4]
    p1 = [1, 2, 2, 4]
    for v in (0, 2, 3, 5, 2):
        my_bisect.insort_left(m1, v)
        py_bisect.insort_left(p1, v)
        assert m1 == p1

    m2 = [1, 2, 2, 4]
    p2 = [1, 2, 2, 4]
    for v in (0, 2, 3, 5, 2):
        my_bisect.insort(m2, v)
        py_bisect.insort(p2, v)
        assert m2 == p2

    # Sub-range insort
    m3 = [10, 20, 30, 40, 50]
    p3 = [10, 20, 30, 40, 50]
    my_bisect.insort_right(m3, 25, 1, 4)
    py_bisect.insort_right(p3, 25, 1, 4)
    assert m3 == p3
