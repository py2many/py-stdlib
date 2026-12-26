import collections as py_col

import pytest

from stdlib import collections as my_col


def test_counter_basics_and_most_common():
    data = list("abracadabra")
    c = my_col.Counter(data)
    ref = py_col.Counter(data)
    assert dict(c) == dict(ref)
    assert c["a"] == ref["a"]
    assert c["z"] == 0
    assert c.most_common() == ref.most_common()
    assert c.most_common(2) == ref.most_common(2)
    assert c.most_common(0) == ref.most_common(0)
    assert c.most_common(100) == ref.most_common(100)
    assert list(c.elements()) == list(ref.elements())


def test_counter_update_subtract_arithmetic():
    c1 = my_col.Counter(a=3, b=1)
    c2 = my_col.Counter({"a": 1, "b": 2, "c": 4})
    r1 = py_col.Counter(a=3, b=1)
    r2 = py_col.Counter({"a": 1, "b": 2, "c": 4})

    assert dict(c1 + c2) == dict(r1 + r2)
    assert dict(c1 - c2) == dict(r1 - r2)
    assert dict(c2 - c1) == dict(r2 - r1)
    assert c1.total() == r1.total()

    c1.update(["a", "d", "d"])
    r1.update(["a", "d", "d"])
    assert dict(c1) == dict(r1)

    c1.subtract({"a": 10, "d": 1})
    r1.subtract({"a": 10, "d": 1})
    assert dict(c1) == dict(r1)


def test_defaultdict():
    d = my_col.defaultdict(list)
    r = py_col.defaultdict(list)
    for k, v in [("a", 1), ("b", 2), ("a", 3)]:
        d[k].append(v)
        r[k].append(v)
    assert dict(d) == dict(r)
    assert d.default_factory is list

    d_none = my_col.defaultdict()
    with pytest.raises(KeyError):
        _ = d_none["missing"]

    d_int = my_col.defaultdict(int, x=5)
    assert d_int["x"] == 5
    assert d_int["y"] == 0
    d_int["y"] += 7
    assert d_int["y"] == 7


def test_deque_operations_and_maxlen():
    dq = my_col.deque([1, 2, 3])
    ref = py_col.deque([1, 2, 3])
    dq.append(4)
    ref.append(4)
    dq.appendleft(0)
    ref.appendleft(0)
    assert list(dq) == list(ref)
    assert dq.pop() == ref.pop()
    assert dq.popleft() == ref.popleft()
    dq.extend([9, 10])
    ref.extend([9, 10])
    dq.extendleft([-1, -2])
    ref.extendleft([-1, -2])
    assert list(dq) == list(ref)
    dq.rotate(2)
    ref.rotate(2)
    assert list(dq) == list(ref)
    dq.rotate(-3)
    ref.rotate(-3)
    assert list(dq) == list(ref)
    assert dq[0] == ref[0]
    assert dq[-1] == ref[-1]
    assert len(dq) == len(ref)
    assert list(reversed(dq)) == list(reversed(ref))

    dq.clear()
    ref.clear()
    assert len(dq) == 0
    with pytest.raises(IndexError):
        dq.pop()
    with pytest.raises(IndexError):
        dq.popleft()

    bdq = my_col.deque([1, 2, 3, 4], maxlen=3)
    bref = py_col.deque([1, 2, 3, 4], maxlen=3)
    assert list(bdq) == list(bref) == [2, 3, 4]
    assert bdq.maxlen == 3
    bdq.append(5)
    bref.append(5)
    assert list(bdq) == list(bref) == [3, 4, 5]
    bdq.appendleft(0)
    bref.appendleft(0)
    assert list(bdq) == list(bref) == [0, 3, 4]

    zero_dq = my_col.deque([1, 2], maxlen=0)
    zero_dq.append(3)
    assert list(zero_dq) == []


def test_namedtuple():
    Pt = my_col.namedtuple("Point", ["x", "y"])
    p = Pt(3, y=4)
    assert p.x == 3
    assert p.y == 4
    assert p[0] == 3
    assert p[1] == 4
    assert p._fields == ("x", "y")
    assert p._asdict() == {"x": 3, "y": 4}
    assert p._replace(x=10) == Pt(10, 4)
    assert Pt._make([7, 8]) == (7, 8)
    assert repr(p) == "Point(x=3, y=4)"

    Pt2 = my_col.namedtuple("Pt2", "a, b c", defaults=(99,))
    assert Pt2(1, 2) == (1, 2, 99)
    assert Pt2(1, 2, 3) == (1, 2, 3)
    Pt3 = my_col.namedtuple("Pt3", "a b c", defaults=(10, 20))
    p3 = Pt3(1)
    assert p3 == (1, 10, 20)
    assert p3._fields == ("a", "b", "c")
    assert p3._field_defaults == {"b": 10, "c": 20}

    with pytest.raises(ValueError):
        my_col.namedtuple("Bad", ["1abc"])
    with pytest.raises(ValueError):
        my_col.namedtuple("Bad", ["a", "a"])
