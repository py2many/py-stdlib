import hashlib as py_hashlib

import pytest

from stdlib import hashlib as my_hashlib


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"a",
        b"abc",
        b"message digest",
        b"abcdefghijklmnopqrstuvwxyz",
        b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",
        b"a" * 55,
        b"a" * 56,
        b"a" * 63,
        b"a" * 64,
        b"a" * 65,
        b"a" * 119,
        b"a" * 120,
        b"a" * 128,
        bytes(range(256)),
        b"The quick brown fox jumps over the lazy dog" * 100,
    ],
)
def test_sha256_matches_cpython(data):
    expected = py_hashlib.sha256(data)
    actual = my_hashlib.sha256(data)
    assert actual.digest() == expected.digest()
    assert actual.hexdigest() == expected.hexdigest()
    assert actual.digest_size == 32
    assert actual.block_size == 64
    assert actual.name == "sha256"


def test_sha256_incremental_update_and_copy():
    h1 = my_hashlib.sha256()
    ref1 = py_hashlib.sha256()

    for chunk in [b"hello ", b"world", b"", b"!" * 70, b"tail"]:
        h1.update(chunk)
        ref1.update(chunk)
        # Digest calls must be non-destructive
        assert h1.digest() == ref1.digest()
        assert h1.hexdigest() == ref1.hexdigest()

    h2 = h1.copy()
    ref2 = ref1.copy()

    h1.update(b"branch A")
    ref1.update(b"branch A")
    h2.update(b"branch B")
    ref2.update(b"branch B")

    assert h1.hexdigest() == ref1.hexdigest()
    assert h2.hexdigest() == ref2.hexdigest()
    assert h1.hexdigest() != h2.hexdigest()


def test_sha256_bytearray_and_memoryview():
    data = b"buffer protocol check" * 5
    expected = py_hashlib.sha256(data).hexdigest()
    assert my_hashlib.sha256(bytearray(data)).hexdigest() == expected
    assert my_hashlib.sha256(memoryview(data)).hexdigest() == expected
    h = my_hashlib.sha256()
    h.update(bytearray(data[:10]))
    h.update(memoryview(data[10:]))
    assert h.hexdigest() == expected


def test_sha256_type_error_on_str():
    with pytest.raises(TypeError):
        my_hashlib.sha256("not bytes")  # type: ignore[arg-type]
    h = my_hashlib.sha256()
    with pytest.raises(TypeError):
        h.update("not bytes")  # type: ignore[arg-type]


def test_sha256_nist_vectors():
    assert (
        my_hashlib.sha256(b"").hexdigest()
        == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )
    assert (
        my_hashlib.sha256(b"abc").hexdigest()
        == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )
    assert (
        my_hashlib.sha256(b"a" * 100000).hexdigest()
        == py_hashlib.sha256(b"a" * 100000).hexdigest()
    )
