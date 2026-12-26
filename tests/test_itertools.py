import itertools as py_it

import pytest

from stdlib import itertools as my_it


def test_chain_and_from_iterable():
    assert list(my_it.chain([1, 2], (3,), range(4, 6))) == list(
        py_it.chain([1, 2], (3,), range(4, 6))
    )
    assert list(my_it.chain()) == []
    nested = [[1, 2], [], ("a", "b")]
    assert list(my_it.chain.from_iterable(nested)) == list(
        py_it.chain.from_iterable(nested)
    )


def test_islice():
    data = list(range(20))
    cases = [
        (5,),
        (None,),
        (0,),
        (2, 10),
        (2, None),
        (2, 15, 3),
        (0, 20, 4),
        (10, 5, 1),
        (0, 100, 7),
    ]
    for args in cases:
        assert list(my_it.islice(data, *args)) == list(py_it.islice(data, *args))

    # Infinite / generator input
    def gen():
        i = 0
        while True:
            yield i
            i += 1

    assert list(my_it.islice(gen(), 3, 12, 2)) == [3, 5, 7, 9, 11]

    with pytest.raises(ValueError):
        my_it.islice(data, 0, 5, 0)
    with pytest.raises(ValueError):
        my_it.islice(data, -1)


def test_product():
    assert list(my_it.product([1, 2], ["a", "b", "c"])) == list(
        py_it.product([1, 2], ["a", "b", "c"])
    )
    assert list(my_it.product("AB", repeat=3)) == list(py_it.product("AB", repeat=3))
    assert list(my_it.product()) == list(py_it.product())
    assert list(my_it.product([1, 2], [])) == []
    assert list(my_it.product([1, 2], repeat=0)) == [()]


def test_permutations():
    for items in ["ABC", [1, 2, 3, 4], []]:
        for r in [None, 0, 1, 2, 3, 5]:
            if r is None:
                assert list(my_it.permutations(items)) == list(
                    py_it.permutations(items)
                )
            else:
                assert list(my_it.permutations(items, r)) == list(
                    py_it.permutations(items, r)
                )


def test_combinations():
    for items in ["ABCD", [10, 20, 30, 40, 50], []]:
        for r in [0, 1, 2, 3, 4, 6]:
            assert list(my_it.combinations(items, r)) == list(
                py_it.combinations(items, r)
            )


def test_groupby():
    def run_gb(data, key=None):
        return [(k, list(g)) for k, g in my_it.groupby(data, key=key)]

    def ref_gb(data, key=None):
        return [(k, list(g)) for k, g in py_it.groupby(data, key=key)]

    for data in ["AAAABBBCCDAA", [], [1, 1, 2, 2, 2, 1, 3]]:
        assert run_gb(data) == ref_gb(data)

    words = ["apple", "apricot", "banana", "blueberry", "avocado"]
    assert run_gb(words, key=lambda w: w[0]) == ref_gb(words, key=lambda w: w[0])
