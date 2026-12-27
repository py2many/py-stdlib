import heapq as py_heapq

import pytest

from stdlib import heapq as my_heapq


def _is_min_heap(xs):
    return all(xs[(i - 1) // 2] <= xs[i] for i in range(1, len(xs)))


def test_heapify_and_heappop_ints():
    data = [9, -4, 7, 1, 0, -4, 12, 3, 5, 8, 2, -10]
    mh = list(data)
    ph = list(data)
    my_heapq.heapify(mh)
    py_heapq.heapify(ph)
    assert _is_min_heap(mh)
    assert sorted(mh) == sorted(data)

    m_out = [my_heapq.heappop(mh) for _ in range(len(data))]
    p_out = [py_heapq.heappop(ph) for _ in range(len(data))]
    assert m_out == p_out == sorted(data)
    assert mh == []

    with pytest.raises(IndexError):
        my_heapq.heappop(mh)


def test_heappush_and_edge_cases():
    mh = []
    ph = []
    for v in [5, 1, -3, 10, 1, 0, 7, -100, 42]:
        my_heapq.heappush(mh, v)
        py_heapq.heappush(ph, v)
        assert _is_min_heap(mh)
        assert mh[0] == ph[0]
    assert [my_heapq.heappop(mh) for _ in range(len(mh))] == [
        py_heapq.heappop(ph) for _ in range(len(ph))
    ]

    single = [99]
    my_heapq.heapify(single)
    assert single == [99]
    assert my_heapq.heappop(single) == 99
    assert single == []

    empty = []
    my_heapq.heapify(empty)
    assert empty == []


def test_heappushpop_and_heapreplace():
    mh = [1, 3, 5, 7, 9]
    ph = [1, 3, 5, 7, 9]
    assert my_heapq.heappushpop(mh, 0) == py_heapq.heappushpop(ph, 0)
    assert my_heapq.heappushpop(mh, 4) == py_heapq.heappushpop(ph, 4)
    assert _is_min_heap(mh)
    assert sorted(mh) == sorted(ph)

    assert my_heapq.heappushpop([], 42) == py_heapq.heappushpop([], 42)

    assert my_heapq.heapreplace(mh, 2) == py_heapq.heapreplace(ph, 2)
    assert my_heapq.heapreplace(mh, 100) == py_heapq.heapreplace(ph, 100)
    assert _is_min_heap(mh)
    assert sorted(mh) == sorted(ph)

    with pytest.raises(IndexError):
        my_heapq.heapreplace([], 1)


def test_nlargest_nsmallest_ints():
    data = [9, -3, 7, 1, 5, -3, 12, 4, 0, 12, -10]
    for n in (-1, 0, 1, 3, 5, len(data), len(data) + 10):
        assert my_heapq.nsmallest(n, data) == py_heapq.nsmallest(n, data)
        assert my_heapq.nlargest(n, data) == py_heapq.nlargest(n, data)
    assert my_heapq.nsmallest(3, []) == py_heapq.nsmallest(3, [])
    assert my_heapq.nlargest(3, []) == py_heapq.nlargest(3, [])
    # Generator input
    assert my_heapq.nsmallest(4, (x for x in data)) == py_heapq.nsmallest(
        4, (x for x in data)
    )
    assert my_heapq.nlargest(4, (x for x in data)) == py_heapq.nlargest(
        4, (x for x in data)
    )


def test_generic_tuples_strings_and_key():
    mh = []
    ph = []
    items = [(3, "c"), (1, "a"), (2, "b"), (1, "z"), (0, "zero")]
    for it in items:
        my_heapq.heappush(mh, it)
        py_heapq.heappush(ph, it)
    assert _is_min_heap(mh)
    assert [my_heapq.heappop(mh) for _ in range(len(items))] == [
        py_heapq.heappop(ph) for _ in range(len(items))
    ]

    words = ["pear", "fig", "apple", "kiwi", "banana", "plum"]
    assert my_heapq.nsmallest(3, words, key=len) == py_heapq.nsmallest(
        3, words, key=len
    )
    assert my_heapq.nlargest(3, words, key=len) == py_heapq.nlargest(3, words, key=len)
    assert my_heapq.nsmallest(3, words) == py_heapq.nsmallest(3, words)
    assert my_heapq.nlargest(3, words) == py_heapq.nlargest(3, words)

    # Big ints exceeding i64
    big = [1 << 80, -(1 << 90), 5, 1 << 70]
    mh_big = list(big)
    ph_big = list(big)
    my_heapq.heapify(mh_big)
    py_heapq.heapify(ph_big)
    assert [my_heapq.heappop(mh_big) for _ in range(len(big))] == [
        py_heapq.heappop(ph_big) for _ in range(len(big))
    ]
    assert my_heapq.nlargest(2, big) == py_heapq.nlargest(2, big)
    assert my_heapq.nsmallest(2, big) == py_heapq.nsmallest(2, big)
