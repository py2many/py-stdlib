import math
import struct as py_struct

import pytest

from stdlib import struct as my_struct


@pytest.mark.parametrize(
    "fmt",
    [
        "",
        "   ",
        "bhi",
        "bqi",
        "ib",
        "bd",
        "ci",
        "b0i",
        "b0h",
        "b0s",
        "b0p",
        "lL",
        "qQ",
        "fd",
        "3h",
        "10s",
        "5p",
        "0s",
        "0i",
        "4x",
        "@bhi",
        "=bhi",
        "<bhi",
        ">bhi",
        "!bhi",
        "!lLqQ",
        "<2s 3x ? c b B h H i I l L q Q f d 4p",
        b">HH",
    ],
)
def test_calcsize_differential(fmt):
    assert my_struct.calcsize(fmt) == py_struct.calcsize(fmt)


def test_calcsize_invalid_formats():
    for bad in ["z", "3", "3<i", " <i", "i\x00"]:
        with pytest.raises(my_struct.error):
            my_struct.calcsize(bad)


@pytest.mark.parametrize(
    "fmt,args",
    [
        ("", ()),
        ("x", ()),
        ("4x", ()),
        ("c", (b"A",)),
        ("3c", (b"x", b"y", b"z")),
        ("?", (True,)),
        ("?", (False,)),
        ("?", (5,)),
        ("bB", (-128, 255)),
        ("bB", (127, 0)),
        ("hH", (-32768, 65535)),
        ("<hH", (-12345, 54321)),
        (">hH", (-12345, 54321)),
        ("!iI", (-2147483648, 4294967295)),
        ("<iI", (-42, 305419896)),
        ("=lL", (-123456, 789012)),
        ("@lL", (-(1 << 62), (1 << 63) + 7)),
        ("<qQ", (-(1 << 63), (1 << 64) - 1)),
        (">qQ", (-1, (1 << 64) - 1)),
        ("!qQ", (123456789012345, 987654321098765)),
        ("<f", (1.5,)),
        (">f", (-3.25,)),
        ("<d", (math.pi,)),
        (">d", (-math.e,)),
        ("@bhi", (-5, 1234, -987654)),
        ("<bhi", (-5, 1234, -987654)),
        (">bqi", (7, -123456789012, 42)),
        ("5s", (b"hi",)),
        ("5s", (b"abcdefgh",)),
        ("0s", (b"abc",)),
        ("6p", (b"hi",)),
        ("6p", (b"abcdefgh",)),
        (b"!H I", (0x1234, 0xDEADBEEF)),
    ],
)
def test_pack_unpack_differential(fmt, args):
    mp = my_struct.pack(fmt, *args)
    pp = py_struct.pack(fmt, *args)
    assert mp == pp
    assert my_struct.unpack(fmt, mp) == py_struct.unpack(fmt, pp)


def test_pack_unpack_0p_edge_case():
    # CPython 3.12 raises SystemError on struct.unpack('0p', b''); verify pack
    # matches CPython and unpack returns (b'',) cleanly.
    mp = my_struct.pack("0p", b"abc")
    assert mp == py_struct.pack("0p", b"abc") == b""
    assert my_struct.unpack("0p", mp) == (b"",)


def test_float_special_values():
    for fmt in ("<f", ">f", "<d", ">d"):
        for val in (0.0, -0.0, float("inf"), float("-inf")):
            mp = my_struct.pack(fmt, val)
            pp = py_struct.pack(fmt, val)
            assert mp == pp
            mu = my_struct.unpack(fmt, mp)[0]
            pu = py_struct.unpack(fmt, pp)[0]
            assert math.copysign(1.0, mu) == math.copysign(1.0, pu)
            assert mu == pu

        mp_nan = my_struct.pack(fmt, float("nan"))
        assert math.isnan(my_struct.unpack(fmt, mp_nan)[0])


def test_pack_into_unpack_from_and_struct_class():
    fmt = "<HI4s"
    s = my_struct.Struct(fmt)
    ref = py_struct.Struct(fmt)
    assert s.format == ref.format
    assert s.size == ref.size

    buf_m = bytearray(16)
    buf_p = bytearray(16)
    s.pack_into(buf_m, 4, 0x1234, 0xABCD1234, b"ok")
    ref.pack_into(buf_p, 4, 0x1234, 0xABCD1234, b"ok")
    assert buf_m == buf_p
    assert s.unpack_from(buf_m, 4) == ref.unpack_from(buf_p, 4)
    assert my_struct.unpack_from(fmt, buf_m, -12) == py_struct.unpack_from(
        fmt, buf_p, -12
    )

    packed = s.pack(7, 8, b"test")
    assert packed == ref.pack(7, 8, b"test")
    assert s.unpack(packed) == ref.unpack(packed)


def test_pack_unpack_errors():
    with pytest.raises(my_struct.error):
        my_struct.pack("<B", 256)
    with pytest.raises(my_struct.error):
        my_struct.pack("<b", -129)
    with pytest.raises(my_struct.error):
        my_struct.pack("<H", -1)
    with pytest.raises(my_struct.error):
        my_struct.pack("<I", 1 << 32)
    with pytest.raises(my_struct.error):
        my_struct.pack("<c", b"ab")
    with pytest.raises(my_struct.error):
        my_struct.pack("<HH", 1)
    with pytest.raises(my_struct.error):
        my_struct.pack("<H", 1, 2)
    with pytest.raises(my_struct.error):
        my_struct.unpack("<I", b"12")
    with pytest.raises(my_struct.error):
        my_struct.pack_into("<I", bytearray(2), 0, 1)
    with pytest.raises(my_struct.error):
        my_struct.unpack_from("<I", b"12", 0)
