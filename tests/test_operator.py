import operator as py_op
from types import SimpleNamespace

import pytest

from stdlib import operator as my_op


def test_itemgetter_single_and_multiple():
    g1 = my_op.itemgetter(1)
    r1 = py_op.itemgetter(1)
    data = ["a", "b", "c", "d"]
    assert g1(data) == r1(data)
    assert repr(g1) == repr(r1)

    g_multi = my_op.itemgetter(2, 0, -1)
    r_multi = py_op.itemgetter(2, 0, -1)
    assert g_multi(data) == r_multi(data)
    assert repr(g_multi) == repr(r_multi)

    d = {"x": 10, "y": 20}
    assert my_op.itemgetter("y")(d) == py_op.itemgetter("y")(d)
    assert my_op.itemgetter("x", "y")(d) == py_op.itemgetter("x", "y")(d)

    rows = [("b", 2), ("a", 3), ("c", 1)]
    assert sorted(rows, key=my_op.itemgetter(1)) == sorted(
        rows, key=py_op.itemgetter(1)
    )


def test_attrgetter_single_dotted_and_multiple():
    obj = SimpleNamespace(
        name="alice",
        score=42,
        addr=SimpleNamespace(city="NYC", geo=SimpleNamespace(lat=40.7)),
    )
    for args in [
        ("name",),
        ("addr.city",),
        ("addr.geo.lat",),
        ("name", "addr.city", "score"),
    ]:
        mg = my_op.attrgetter(*args)
        pg = py_op.attrgetter(*args)
        assert mg(obj) == pg(obj)
        assert repr(mg) == repr(pg)

    with pytest.raises(TypeError):
        my_op.attrgetter(123)  # type: ignore[arg-type]


def test_methodcaller():
    mc1 = my_op.methodcaller("upper")
    pc1 = py_op.methodcaller("upper")
    assert mc1("hello") == pc1("hello")
    assert repr(mc1) == repr(pc1)

    mc2 = my_op.methodcaller("replace", "l", "x", 1)
    pc2 = py_op.methodcaller("replace", "l", "x", 1)
    assert mc2("hello") == pc2("hello")

    mc3 = my_op.methodcaller("split", sep=",")
    pc3 = py_op.methodcaller("split", sep=",")
    assert mc3("a,b,c") == pc3("a,b,c")

    with pytest.raises(TypeError):
        my_op.methodcaller(42)  # type: ignore[arg-type]


def test_add_and_arithmetic_comparison_ops():
    # Fast-path i64 and f64
    assert my_op.add(3, 4) == py_op.add(3, 4)
    assert my_op.add(-10, 25) == py_op.add(-10, 25)
    assert my_op.add(1.5, 2.25) == py_op.add(1.5, 2.25)
    assert my_op.sub(10, 3) == py_op.sub(10, 3)
    assert my_op.sub(3.5, 1.25) == py_op.sub(3.5, 1.25)
    assert my_op.mul(6, 7) == py_op.mul(6, 7)
    assert my_op.mul(2.5, 4.0) == py_op.mul(2.5, 4.0)

    # Overflow fallback to Python arbitrary-precision int
    big = (1 << 63) - 1
    assert my_op.add(big, 10) == py_op.add(big, 10)
    assert my_op.sub(-(1 << 63), 1) == py_op.sub(-(1 << 63), 1)
    assert my_op.mul(1 << 40, 1 << 40) == py_op.mul(1 << 40, 1 << 40)

    # Polymorphic containers & strings
    assert my_op.add("foo", "bar") == py_op.add("foo", "bar")
    assert my_op.add([1, 2], [3]) == py_op.add([1, 2], [3])
    assert my_op.mul("ab", 3) == py_op.mul("ab", 3)

    # Extra ops
    assert my_op.truediv(7, 2) == py_op.truediv(7, 2)
    assert my_op.floordiv(-7, 2) == py_op.floordiv(-7, 2)
    assert my_op.mod(-7, 3) == py_op.mod(-7, 3)
    assert my_op.neg(5) == py_op.neg(5)
    assert my_op.eq(2, 2) == py_op.eq(2, 2)
    assert my_op.ne(2, 3) == py_op.ne(2, 3)
    assert my_op.lt(2, 3) == py_op.lt(2, 3)
    assert my_op.le(3, 3) == py_op.le(3, 3)
    assert my_op.gt(4, 3) == py_op.gt(4, 3)
    assert my_op.ge(3, 3) == py_op.ge(3, 3)
    assert my_op.truth([1]) == py_op.truth([1])
    assert my_op.truth([]) == py_op.truth([])
    assert my_op.not_(False) == py_op.not_(False)
    assert my_op.getitem([10, 20, 30], 1) == py_op.getitem([10, 20, 30], 1)
