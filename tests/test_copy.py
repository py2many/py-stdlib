import copy as py_copy
from dataclasses import dataclass, field
from typing import List

from stdlib import copy as my_copy


@dataclass
class Node:
    value: int
    children: List["Node"] = field(default_factory=list)


class Slotted:
    __slots__ = ("a", "b")

    def __init__(self, a, b):
        self.a = a
        self.b = b


class CustomDeepCopy:
    def __init__(self, items):
        self.items = list(items)
        self.tag = "orig"

    def __deepcopy__(self, memo):
        clone = CustomDeepCopy(my_copy.deepcopy(self.items, memo))
        clone.tag = "cloned"
        return clone


def test_primitives_and_immutables():
    for val in [None, True, False, 0, 42, 3.14, 1 + 2j, "hello", b"bytes", range(5)]:
        assert my_copy.deepcopy(val) == py_copy.deepcopy(val)


def test_nested_containers_independent():
    src = {
        "list": [1, [2, 3], {"a": {4, 5}}],
        "tuple": (1, [2, 3]),
        "fset": frozenset([1, 2, 3]),
        "barray": bytearray(b"abc"),
    }
    dup = my_copy.deepcopy(src)
    assert dup == src
    assert dup is not src
    assert dup["list"] is not src["list"]
    assert dup["list"][1] is not src["list"][1]
    assert dup["list"][2]["a"] is not src["list"][2]["a"]
    assert dup["tuple"][1] is not src["tuple"][1]
    assert dup["barray"] is not src["barray"]

    dup["list"][1].append(99)
    dup["list"][2]["a"].add(100)
    dup["barray"][0] = ord("Z")
    assert src["list"][1] == [2, 3]
    assert src["list"][2]["a"] == {4, 5}
    assert src["barray"] == bytearray(b"abc")


def test_cycles_list_and_dict():
    lst = []
    lst.append(lst)
    dup = my_copy.deepcopy(lst)
    assert dup is not lst
    assert dup[0] is dup

    d = {}
    d["self"] = d
    d["list"] = [d]
    dup_d = my_copy.deepcopy(d)
    assert dup_d is not d
    assert dup_d["self"] is dup_d
    assert dup_d["list"][0] is dup_d


def test_shared_reference_preserved():
    shared = [1, 2]
    src = [shared, shared]
    dup = my_copy.deepcopy(src)
    assert dup[0] is dup[1]
    assert dup[0] is not shared
    dup[0].append(3)
    assert dup[1] == [1, 2, 3]
    assert shared == [1, 2]


def test_dataclass_and_slotted_objects():
    n1 = Node(1)
    n2 = Node(2, [n1])
    n1.children.append(n2)
    dup = my_copy.deepcopy(n1)
    assert dup is not n1
    assert dup.value == 1
    assert dup.children[0].value == 2
    assert dup.children[0].children[0] is dup

    s = Slotted([1, 2], {"k": "v"})
    sd = my_copy.deepcopy(s)
    assert sd is not s
    assert sd.a == [1, 2]
    assert sd.a is not s.a
    assert sd.b is not s.b


def test_custom_deepcopy_protocol():
    obj = CustomDeepCopy([[1, 2], [3]])
    dup = my_copy.deepcopy(obj)
    assert dup.tag == "cloned"
    assert dup.items == [[1, 2], [3]]
    assert dup.items[0] is not obj.items[0]


def test_tuple_of_immutables_identity():
    t = (1, "a", (2, 3))
    assert my_copy.deepcopy(t) is t


def test_collections_subclasses():
    from stdlib.collections import Counter, defaultdict, deque, namedtuple

    c = Counter({"a": 2, "b": 1})
    cd = my_copy.deepcopy(c)
    assert cd == c and cd is not c
    cd["a"] = 99
    assert c["a"] == 2

    dd = defaultdict(list)
    dd["x"].append([1, 2])
    ddd = my_copy.deepcopy(dd)
    assert ddd == dd and ddd is not dd
    ddd["x"][0].append(3)
    assert dd["x"] == [[1, 2]]

    dq = deque([[1], [2]], maxlen=3)
    dqd = my_copy.deepcopy(dq)
    assert list(dqd) == [[1], [2]]
    assert dqd.maxlen == 3
    dqd[0].append(9)
    assert list(dq) == [[1], [2]]

    Pt = namedtuple("Pt", ["x", "y"])
    p = Pt([1], [2])
    pd = my_copy.deepcopy(p)
    assert pd == p and pd is not p
    pd.x.append(5)
    assert p.x == [1]
