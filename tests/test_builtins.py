"""Comprehensive differential tests for all 51 core built-ins in stdlib.builtins."""

from __future__ import annotations

import builtins as py
import io
import math

import pytest

from stdlib import builtins as sb

EXPECTED_ALL = {
    # I/O & formatting (6)
    "print",
    "input",
    "open",
    "format",
    "repr",
    "ascii",
    # Types & constructors (13)
    "int",
    "float",
    "complex",
    "bool",
    "str",
    "bytes",
    "bytearray",
    "memoryview",
    "list",
    "tuple",
    "dict",
    "set",
    "frozenset",
    # Math & numbers (7)
    "abs",
    "round",
    "min",
    "max",
    "sum",
    "pow",
    "divmod",
    # Characters & bases (5)
    "ord",
    "chr",
    "bin",
    "oct",
    "hex",
    # Iteration & sequences (13)
    "len",
    "range",
    "enumerate",
    "zip",
    "iter",
    "next",
    "sorted",
    "reversed",
    "map",
    "filter",
    "all",
    "any",
    "slice",
    # Objects & introspection (7)
    "type",
    "isinstance",
    "issubclass",
    "getattr",
    "setattr",
    "hasattr",
    "callable",
}


def test_exports_all_51():
    assert set(sb.__all__) == EXPECTED_ALL
    assert len(sb.__all__) == 51
    for name in EXPECTED_ALL:
        assert hasattr(sb, name)


# ── 1. I/O & formatting ─────────────────────────────────────────


def test_print():
    buf1, buf2 = io.StringIO(), io.StringIO()
    sb.print(1, "two", 3.0, sep="-", end="!\n", file=buf1)
    py.print(1, "two", 3.0, sep="-", end="!\n", file=buf2)
    assert buf1.getvalue() == buf2.getvalue()


def test_input(monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("hello world\n"))
    buf1, buf2 = io.StringIO(), io.StringIO()
    monkeypatch.setattr("sys.stdout", buf1)
    assert sb.input("p> ") == "hello world"
    monkeypatch.setattr("sys.stdin", io.StringIO("hello world\n"))
    monkeypatch.setattr("sys.stdout", buf2)
    assert py.input("p> ") == "hello world"
    assert buf1.getvalue() == buf2.getvalue()


def test_open(tmp_path):
    p = tmp_path / "sample.txt"
    with sb.open(p, "w", encoding="utf-8") as f:
        f.write("alpha\nbeta\n")
    with (
        sb.open(p, "r", encoding="utf-8") as f1,
        py.open(p, "r", encoding="utf-8") as f2,
    ):
        assert f1.read() == f2.read()


@pytest.mark.parametrize(
    "val,spec",
    [
        (3.14159, ".2f"),
        (255, "08x"),
        ("hi", ">10"),
        (1234567, ","),
        (0.5, ".1%"),
        (42, ""),
    ],
)
def test_format(val, spec):
    assert sb.format(val, spec) == py.format(val, spec)


@pytest.mark.parametrize(
    "obj", [0, -42, 3.5, "a\nb\tc", b"xyz", [1, "a"], {"k": 1}, None]
)
def test_repr(obj):
    assert sb.repr(obj) == py.repr(obj)


@pytest.mark.parametrize(
    "obj",
    [
        "hello",
        "café",
        "€",
        "😀",
        "line1\nline2\t\\end\r",
        "red\r\n",
        "it's",
        'say "hi"',
        'it\'s "both"',
        "a\x00b\x7fc",
        ["café", "😀"],
        {"k": "€"},
        123,
        b"bytes",
    ],
)
def test_ascii(obj):
    assert sb.ascii(obj) == py.ascii(obj)


# ── 2. Types & constructors ─────────────────────────────────────


def test_int_basic_and_radix():
    assert sb.int() == py.int()
    for val in [0, 42, -99, 3.9, -3.9, True, False, "123", " -42 ", "1_000_000"]:
        assert sb.int(val) == py.int(val)
    cases = [
        ("0xff", 16),
        (" -0XFF ", 16),
        ("0x_10_ff", 16),
        ("0b1010_0101", 2),
        ("-0B111", 2),
        ("0o755", 8),
        ("z", 36),
        ("-ZZ", 36),
        ("0", 10),
        ("0xff", 0),
        ("0b1010", 0),
        ("0o77", 0),
        (b"  -1234  ", 10),
        (bytearray(b"0x2a"), 16),
        ("9" * 40, 10),
    ]
    for s, base in cases:
        assert sb.int(s, base) == py.int(s, base)
    for bad, base in [
        ("1__0", 10),
        ("_1", 10),
        ("1_", 10),
        ("", 10),
        ("g", 16),
        ("2", 2),
    ]:
        with pytest.raises(ValueError):
            sb.int(bad, base)
    with pytest.raises(TypeError):
        sb.int(base=10)


def test_float_complex_bool():
    for v in [0, 42, "3.14", "-1e-5", True]:
        assert sb.float(v) == py.float(v)
    assert math.isnan(sb.float("nan"))
    assert sb.complex() == py.complex()
    assert sb.complex(3, -4) == py.complex(3, -4)
    assert sb.complex("1+2j") == py.complex("1+2j")
    for v in [0, 1, "", "a", [], [1], None, False, True]:
        assert sb.bool(v) == py.bool(v)


def test_str_bytes_bytearray_memoryview():
    assert sb.str() == py.str()
    assert sb.str(123) == py.str(123)
    for raw in [b"hello", "café€😀".encode("utf-8"), b""]:
        assert sb.str(raw, "utf-8") == py.str(raw, "utf-8")
        assert sb.str(bytearray(raw), "utf-8", "strict") == py.str(
            bytearray(raw), "utf-8", "strict"
        )
    for bad in [b"\xc0\xaf", b"\xed\xa0\x80", b"\xf4\x90\x80\x80", b"\xc3"]:
        with pytest.raises(UnicodeDecodeError):
            sb.str(bad, "utf-8")
    assert sb.bytes() == py.bytes()
    assert sb.bytes(5) == py.bytes(5)
    assert sb.bytes([1, 2, 3]) == py.bytes([1, 2, 3])
    assert sb.bytes("café", "utf-8") == py.bytes("café", "utf-8")
    assert sb.bytearray() == py.bytearray()
    assert sb.bytearray([65, 66]) == py.bytearray([65, 66])
    assert sb.bytearray("hi", "utf-8") == py.bytearray("hi", "utf-8")
    mv1 = sb.memoryview(b"abcdef")
    mv2 = py.memoryview(b"abcdef")
    assert mv1.tobytes() == mv2.tobytes()
    assert mv1[1:4].tobytes() == mv2[1:4].tobytes()


def test_container_constructors():
    assert sb.list() == py.list()
    assert sb.list((1, 2, 3)) == py.list((1, 2, 3))
    assert sb.tuple() == py.tuple()
    assert sb.tuple([1, 2, 3]) == py.tuple([1, 2, 3])
    assert sb.dict() == py.dict()
    assert sb.dict(a=1, b=2) == py.dict(a=1, b=2)
    assert sb.dict([("x", 10), ("y", 20)]) == py.dict([("x", 10), ("y", 20)])
    assert sb.set() == py.set()
    assert sb.set([1, 2, 2, 3]) == py.set([1, 2, 2, 3])
    assert sb.frozenset() == py.frozenset()
    assert sb.frozenset([1, 1, 2]) == py.frozenset([1, 1, 2])


# ── 3. Math & numbers ───────────────────────────────────────────


@pytest.mark.parametrize(
    "x",
    [0, 1, -1, 42, -999999, -(1 << 63) + 1, -(1 << 63), -(10**40), -3.5, 3 - 4j],
)
def test_abs(x):
    assert sb.abs(x) == py.abs(x)


@pytest.mark.parametrize(
    "x,n",
    [
        (2.5, None),
        (3.5, None),
        (-2.5, None),
        (-3.5, None),
        (0.5, None),
        (1.5, None),
        (3.14159, 2),
        (1234.5, -2),
        (42, None),
    ],
)
def test_round(x, n):
    if n is None:
        assert sb.round(x) == py.round(x)
    else:
        assert sb.round(x, n) == py.round(x, n)


def test_min_max_sum():
    assert sb.min(5, -3) == py.min(5, -3)
    assert sb.min(-10, -20) == py.min(-10, -20)
    assert sb.min([4, 1, 9]) == py.min([4, 1, 9])
    assert sb.min(["bb", "a", "ccc"], key=py.len) == py.min(
        ["bb", "a", "ccc"], key=py.len
    )
    assert sb.max(5, -3) == py.max(5, -3)
    assert sb.max([4, 1, 9]) == py.max([4, 1, 9])
    assert sb.max([], default=-1) == py.max([], default=-1)
    assert sb.sum([]) == py.sum([])
    assert sb.sum([1, -2, 3, 4]) == py.sum([1, -2, 3, 4])
    assert sb.sum([1, 2, 3], 10) == py.sum([1, 2, 3], 10)
    assert sb.sum([10**30, 10**30]) == py.sum([10**30, 10**30])
    assert sb.sum([1.5, 2.5]) == py.sum([1.5, 2.5])


def test_pow_and_divmod():
    for base, exp in [(2, 0), (2, 10), (-3, 3), (-3, 2), (2, 62), (2, 100), (2, -2)]:
        assert sb.pow(base, exp) == py.pow(base, exp)
    for base, exp, mod in [
        (2, 10, 1000),
        (3, 5, 7),
        (-5, 3, 7),
        (5, 0, 1),
        (123456, 789, 1000000007),
    ]:
        assert sb.pow(base, exp, mod) == py.pow(base, exp, mod)
    for a, b in [
        (7, 3),
        (-7, 3),
        (7, -3),
        (-7, -3),
        (0, 5),
        (10, 5),
        (-10, 5),
        (-(1 << 63), -1),
        (10**30, 7),
        (7.5, 2.0),
    ]:
        assert sb.divmod(a, b) == py.divmod(a, b)
    with pytest.raises(ZeroDivisionError):
        sb.divmod(5, 0)


# ── 4. Characters & bases ───────────────────────────────────────


def test_ord_chr():
    for cp in [
        0,
        32,
        65,
        127,
        128,
        233,
        2047,
        2048,
        8364,
        65535,
        65536,
        128512,
        0x10FFFF,
    ]:
        ch = py.chr(cp)
        assert sb.chr(cp) == ch
        assert sb.ord(ch) == py.ord(ch) == cp
    for bad in [-1, 0x110000]:
        with pytest.raises(ValueError):
            sb.chr(bad)
    # Lone surrogate roundtrip matches CPython
    assert sb.chr(0xD800) == py.chr(0xD800)
    assert sb.ord(py.chr(0xD800)) == py.ord(py.chr(0xD800))


@pytest.mark.parametrize(
    "n", [0, 1, -1, 42, -42, 255, -255, 123456789, -(1 << 63) + 1, -(1 << 63), 10**40]
)
def test_bin_oct_hex(n):
    assert sb.bin(n) == py.bin(n)
    assert sb.oct(n) == py.oct(n)
    assert sb.hex(n) == py.hex(n)


# ── 5. Iteration & sequences ────────────────────────────────────


def test_len_range_slice():
    assert sb.len([]) == 0
    assert sb.len("hello") == 5
    for args in [
        (10,),
        (2, 10),
        (0, 10, 2),
        (0, 10, 3),
        (10, 0, -3),
        (10, 0, 1),
        (0, 10, -1),
        (0, 0, 1),
    ]:
        r1 = sb.range(*args)
        r2 = py.range(*args)
        assert sb.list(r1) == py.list(r2)
        assert sb.len(r1) == py.len(r2)
    assert sb.slice(5) == py.slice(5)
    assert sb.slice(1, 8, 2) == py.slice(1, 8, 2)
    data = py.list(py.range(10))
    assert data[sb.slice(1, 8, 2)] == data[py.slice(1, 8, 2)]
    assert data[sb.slice(None, None, -1)] == data[py.slice(None, None, -1)]


def test_enumerate_zip_iter_next():
    assert sb.list(sb.enumerate(["a", "b"], start=1)) == py.list(
        py.enumerate(["a", "b"], start=1)
    )
    assert sb.list(sb.zip([1, 2], ["a", "b", "c"])) == py.list(
        py.zip([1, 2], ["a", "b", "c"])
    )
    with pytest.raises(ValueError):
        sb.list(sb.zip([1, 2], [3], strict=True))
    it = sb.iter([10, 20])
    assert sb.next(it) == 10
    assert sb.next(it) == 20
    assert sb.next(it, -1) == -1
    with pytest.raises(StopIteration):
        sb.next(it)


def test_sorted_reversed_map_filter_all_any():
    for xs in [[], [1], [5, -2, 9, 1, 5, 0, -7, 3], [10**30, -(10**30), 0]]:
        assert sb.sorted(xs) == py.sorted(xs)
        assert sb.sorted(xs, reverse=True) == py.sorted(xs, reverse=True)
        assert sb.list(sb.reversed(xs)) == py.list(py.reversed(xs))
    assert sb.sorted(["bb", "a", "ccc"], key=py.len) == py.sorted(
        ["bb", "a", "ccc"], key=py.len
    )
    assert sb.list(sb.reversed("abc")) == py.list(py.reversed("abc"))
    assert sb.list(sb.map(lambda x: x * 2, [1, 2, 3])) == [2, 4, 6]
    assert sb.list(sb.filter(lambda x: x > 2, [1, 5, 2, 8])) == [5, 8]
    for xs in [
        [],
        [True],
        [False],
        [True, True],
        [True, False],
        [1, "a", [1]],
        [1, 0, 2],
    ]:
        assert sb.all(xs) == py.all(xs)
        assert sb.any(xs) == py.any(xs)


# ── 6. Objects & introspection ──────────────────────────────────


def test_introspection():
    class Base:
        x = 1

    class Sub(Base):
        pass

    inst = Sub()
    assert sb.type(42) is py.int
    assert sb.type(inst) is Sub
    Dyn = sb.type("Dyn", (object,), {"v": 99})
    assert Dyn.v == 99

    assert sb.isinstance(42, sb.int) is True
    assert sb.isinstance(True, sb.int) is True
    assert sb.isinstance(42, (sb.str, sb.int)) is True
    assert sb.isinstance("hi", sb.int) is False
    assert sb.isinstance(inst, Base) is True

    assert sb.issubclass(Sub, Base) is True
    assert sb.issubclass(sb.bool, sb.int) is True
    assert sb.issubclass(Base, Sub) is False
    assert sb.issubclass(Sub, (sb.int, Base)) is True

    assert sb.hasattr(inst, "x") is True
    assert sb.hasattr(inst, "missing") is False
    assert sb.getattr(inst, "x") == 1
    assert sb.getattr(inst, "missing", 42) == 42
    sb.setattr(inst, "y", 123)
    assert sb.getattr(inst, "y") == 123

    assert sb.callable(lambda: None) is True
    assert sb.callable(sb.abs) is True
    assert sb.callable(42) is False
