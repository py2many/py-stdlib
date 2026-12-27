import base64 as py_base64
import binascii as py_binascii

import pytest

from stdlib import base64 as my_base64
from stdlib import binascii as my_binascii


RFC4648_VECTORS = [
    b"",
    b"f",
    b"fo",
    b"foo",
    b"foob",
    b"fooba",
    b"foobar",
]

SAMPLE_PAYLOADS = RFC4648_VECTORS + [
    b"\x00",
    b"\xff",
    b"\xfb\xff\xfe",
    b"\x00\x01\x02\x03\x04\x05\x06\x07\x08",
    bytes(range(256)),
    b"The quick brown fox jumps over the lazy dog" * 7,
]


@pytest.mark.parametrize("data", SAMPLE_PAYLOADS)
def test_b64_roundtrip_matches_cpython(data):
    enc = my_base64.b64encode(data)
    assert enc == py_base64.b64encode(data)
    assert my_base64.b64decode(enc) == data
    assert my_base64.b64decode(enc.decode("ascii")) == data
    assert my_base64.b64decode(enc, validate=True) == data


@pytest.mark.parametrize("data", SAMPLE_PAYLOADS)
def test_urlsafe_b64_matches_cpython(data):
    enc = my_base64.urlsafe_b64encode(data)
    assert enc == py_base64.urlsafe_b64encode(data)
    assert b"+" not in enc and b"/" not in enc
    assert my_base64.urlsafe_b64decode(enc) == data
    assert my_base64.urlsafe_b64decode(enc.decode("ascii")) == data


def test_b64_altchars():
    data = b"\xfb\xff\xfe\xfb\xff"
    enc = my_base64.b64encode(data, altchars=b".:")
    assert enc == py_base64.b64encode(data, altchars=b".:")
    assert my_base64.b64decode(enc, altchars=b".:") == data
    with pytest.raises(ValueError):
        my_base64.b64encode(data, altchars=b".")
    with pytest.raises(ValueError):
        my_base64.b64decode(enc, altchars=b".")


def test_b64_decode_non_alphabet_and_validate():
    # validate=False ignores non-base64 chars like whitespace/newlines
    encoded = b"Zm9v\nYmFy!"
    assert my_base64.b64decode(encoded) == py_base64.b64decode(encoded)
    with pytest.raises((my_binascii.Error, ValueError)):
        my_base64.b64decode(encoded, validate=True)
    with pytest.raises((my_binascii.Error, ValueError)):
        my_base64.b64decode(b"Zg=")
    with pytest.raises((my_binascii.Error, ValueError)):
        my_base64.b64decode(b"abc")
    with pytest.raises(TypeError):
        my_base64.b64encode("not bytes")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        my_base64.b64decode("héllo")
    assert issubclass(my_binascii.Error, ValueError)
    assert issubclass(py_binascii.Error, ValueError)


@pytest.mark.parametrize("data", SAMPLE_PAYLOADS)
def test_b32_matches_cpython(data):
    enc = my_base64.b32encode(data)
    assert enc == py_base64.b32encode(data)
    assert my_base64.b32decode(enc) == data
    assert my_base64.b32decode(enc.decode("ascii")) == data


def test_b32_casefold_and_map01():
    data = b"foobar!"
    enc = my_base64.b32encode(data)
    lower = enc.lower()
    with pytest.raises(my_binascii.Error):
        my_base64.b32decode(lower)
    assert my_base64.b32decode(lower, casefold=True) == data

    # map01: '0' -> 'O', '1' -> 'I' or 'L'
    assert my_base64.b32decode(b"01======", map01=b"I") == py_base64.b32decode(
        b"01======", map01=b"I"
    )
    assert my_base64.b32decode(b"01======", map01=b"L") == py_base64.b32decode(
        b"01======", map01=b"L"
    )
    with pytest.raises(my_binascii.Error):
        my_base64.b32decode(b"01======")
    with pytest.raises(my_binascii.Error):
        my_base64.b32decode(b"MY====")
    with pytest.raises(my_binascii.Error):
        my_base64.b32decode(b"MZXW6=Y=")


def test_buffer_inputs():
    data = b"hello buffer world"
    assert my_base64.b64encode(bytearray(data)) == py_base64.b64encode(data)
    assert my_base64.b64encode(memoryview(data)) == py_base64.b64encode(data)
    assert my_base64.b32encode(bytearray(data)) == py_base64.b32encode(data)
    assert my_base64.b32encode(memoryview(data)) == py_base64.b32encode(data)
