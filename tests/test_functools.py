import functools as py_ft

import pytest

from stdlib import functools as my_ft


def test_reduce_matches_cpython():
    assert my_ft.reduce(lambda a, b: a + b, [1, 2, 3, 4, 5]) == py_ft.reduce(
        lambda a, b: a + b, [1, 2, 3, 4, 5]
    )
    assert my_ft.reduce(lambda a, b: a * b, [1, 2, 3, 4], 10) == py_ft.reduce(
        lambda a, b: a * b, [1, 2, 3, 4], 10
    )
    assert my_ft.reduce(lambda a, b: a + b, [], 99) == 99
    assert my_ft.reduce(lambda a, b: a + b, ["a", "b", "c"]) == "abc"
    with pytest.raises(TypeError):
        my_ft.reduce(lambda a, b: a + b, [])


def test_partial_matches_cpython():
    def f(a, b, c=0, *, d=10):
        return (a, b, c, d)

    p = my_ft.partial(f, 1, c=3)
    ref = py_ft.partial(f, 1, c=3)
    assert p(2) == ref(2)
    assert p(2, d=20) == ref(2, d=20)
    assert p(2, c=99) == ref(2, c=99)
    assert p.func is f
    assert p.args == (1,)
    assert p.keywords == {"c": 3}

    p2 = my_ft.partial(p, 2, d=42)
    assert p2() == (1, 2, 3, 42)


def test_lru_cache_bounded_eviction():
    calls = []

    @my_ft.lru_cache(maxsize=2)
    def compute(x, y=0):
        calls.append((x, y))
        return x * 10 + y

    assert compute(1) == 10
    assert compute(2) == 20
    assert compute(1) == 10  # hit; 2 is now LRU
    assert compute.cache_info() == my_ft.CacheInfo(
        hits=1, misses=2, maxsize=2, currsize=2
    )
    assert compute(3) == 30  # evicts 2
    assert compute.cache_info() == my_ft.CacheInfo(
        hits=1, misses=3, maxsize=2, currsize=2
    )
    assert compute(1) == 10  # still cached -> hit!
    assert compute(2) == 20  # was evicted -> miss!
    assert calls == [(1, 0), (2, 0), (3, 0), (2, 0)]

    compute.cache_clear()
    assert compute.cache_info() == my_ft.CacheInfo(
        hits=0, misses=0, maxsize=2, currsize=0
    )


def test_lru_cache_unbounded_and_zero_and_bare():
    @my_ft.lru_cache
    def fib(n):
        if n < 2:
            return n
        return fib(n - 1) + fib(n - 2)

    assert fib(20) == 6765
    info = fib.cache_info()
    assert info.maxsize == 128
    assert info.currsize == 21
    assert info.hits > 0

    @my_ft.lru_cache(maxsize=None)
    def sq(x):
        return x * x

    for i in range(200):
        assert sq(i) == i * i
    assert sq.cache_info().maxsize is None
    assert sq.cache_info().currsize == 200

    n_calls = 0

    @my_ft.lru_cache(maxsize=0)
    def inc(x):
        nonlocal n_calls
        n_calls += 1
        return x + 1

    assert inc(1) == 2
    assert inc(1) == 2
    assert n_calls == 2
    assert inc.cache_info() == my_ft.CacheInfo(hits=0, misses=2, maxsize=0, currsize=0)
