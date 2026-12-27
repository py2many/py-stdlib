import binascii as py_binascii
import zlib as py_zlib

import pytest

from stdlib import binascii as my_binascii


PAYLOADS = [
    b"",
    b"\x00",
    b"\xff",
    b"123456789",
    b"Wikipedia",
    b"hello world",
    bytes(range(256)),
    b"The quick brown fox jumps over the lazy dog" * 17,
]


@pytest.mark.parametrize("data", PAYLOADS)
def test_hexlify_unhexlify_matches_cpython(data):
    hx = my_binascii.hexlify(data)
    assert hx == py_binascii.hexlify(data)
    assert my_binascii.unhexlify(hx) == data
    assert my_binascii.unhexlify(hx.upper()) == data
    assert my_binascii.unhexlify(hx.decode("ascii")) == data
    assert my_binascii.b2a_hex(data) == hx
    assert my_binascii.a2b_hex(hx) == data


def test_hexlify_sep():
    data = b"\xf0\xf1\xf2\xf3"
    assert my_binascii.hexlify(data, ":") == py_binascii.hexlify(data, ":")
    assert my_binascii.hexlify(data, b"-", 2) == py_binascii.hexlify(data, b"-", 2)
    assert my_binascii.hexlify(data, b" ", -2) == py_binascii.hexlify(data, b" ", -2)


def test_unhexlify_errors():
    assert issubclass(my_binascii.Error, ValueError)
    with pytest.raises(my_binascii.Error):
        my_binascii.unhexlify(b"abc")
    with pytest.raises(my_binascii.Error):
        my_binascii.unhexlify(b"zz")
    with pytest.raises(ValueError):
        my_binascii.unhexlify("éé")
    with pytest.raises(TypeError):
        my_binascii.hexlify("not bytes")  # type: ignore[arg-type]


@pytest.mark.parametrize("data", PAYLOADS)
def test_crc32_matches_cpython(data):
    assert my_binascii.crc32(data) == py_binascii.crc32(data)
    assert my_binascii.crc32(bytearray(data)) == py_binascii.crc32(data)
    assert my_binascii.crc32(memoryview(data)) == py_binascii.crc32(data)


def test_crc32_incremental_and_vector():
    assert my_binascii.crc32(b"123456789") == 0xCBF43926
    c = my_binascii.crc32(b"hello ")
    c = my_binascii.crc32(b"world", c)
    assert c == py_binascii.crc32(b"hello world")


@pytest.mark.parametrize("data", PAYLOADS)
def test_adler32_matches_cpython_zlib(data):
    assert my_binascii.adler32(data) == py_zlib.adler32(data)
    assert my_binascii.adler32(bytearray(data)) == py_zlib.adler32(data)
    assert my_binascii.adler32(memoryview(data)) == py_zlib.adler32(data)


def test_adler32_incremental_and_vector():
    assert my_binascii.adler32(b"Wikipedia") == 0x11E60398
    a = my_binascii.adler32(b"Wiki")
    a = my_binascii.adler32(b"pedia", a)
    assert a == py_zlib.adler32(b"Wikipedia")
