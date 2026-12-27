import hashlib as py_hashlib

import pytest

from stdlib import hashlib as my_hashlib


HASH_INPUTS = [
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
    b"a" * 111,
    b"a" * 112,
    b"a" * 119,
    b"a" * 120,
    b"a" * 127,
    b"a" * 128,
    b"a" * 129,
    bytes(range(256)),
    b"The quick brown fox jumps over the lazy dog" * 100,
]


@pytest.mark.parametrize("data", HASH_INPUTS)
def test_sha256_matches_cpython(data):
    expected = py_hashlib.sha256(data)
    actual = my_hashlib.sha256(data)
    assert actual.digest() == expected.digest()
    assert actual.hexdigest() == expected.hexdigest()
    assert actual.digest_size == 32
    assert actual.block_size == 64
    assert actual.name == "sha256"


@pytest.mark.parametrize("data", HASH_INPUTS)
def test_md5_matches_cpython(data):
    expected = py_hashlib.md5(data)
    actual = my_hashlib.md5(data)
    assert actual.digest() == expected.digest()
    assert actual.hexdigest() == expected.hexdigest()
    assert actual.digest_size == 16
    assert actual.block_size == 64
    assert actual.name == "md5"


@pytest.mark.parametrize("data", HASH_INPUTS)
def test_sha1_matches_cpython(data):
    expected = py_hashlib.sha1(data)
    actual = my_hashlib.sha1(data)
    assert actual.digest() == expected.digest()
    assert actual.hexdigest() == expected.hexdigest()
    assert actual.digest_size == 20
    assert actual.block_size == 64
    assert actual.name == "sha1"


@pytest.mark.parametrize("data", HASH_INPUTS)
def test_sha512_matches_cpython(data):
    expected = py_hashlib.sha512(data)
    actual = my_hashlib.sha512(data)
    assert actual.digest() == expected.digest()
    assert actual.hexdigest() == expected.hexdigest()
    assert actual.digest_size == 64
    assert actual.block_size == 128
    assert actual.name == "sha512"


@pytest.mark.parametrize("alg", ["md5", "sha1", "sha256", "sha512"])
def test_incremental_update_and_copy(alg):
    h1 = getattr(my_hashlib, alg)()
    ref1 = getattr(py_hashlib, alg)()

    for chunk in [b"hello ", b"world", b"", b"!" * 140, b"tail"]:
        h1.update(chunk)
        ref1.update(chunk)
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


@pytest.mark.parametrize("alg", ["md5", "sha1", "sha256", "sha512"])
def test_new_and_metadata(alg):
    data = b"hashlib.new dispatch test"
    assert alg in my_hashlib.algorithms_guaranteed
    assert alg in my_hashlib.algorithms_available
    assert (
        my_hashlib.new(alg, data).hexdigest() == py_hashlib.new(alg, data).hexdigest()
    )
    assert (
        my_hashlib.new(alg.upper(), data).hexdigest()
        == py_hashlib.new(alg, data).hexdigest()
    )


def test_new_unsupported():
    with pytest.raises(ValueError):
        my_hashlib.new("no_such_hash")


def test_sha256_incremental_update_and_copy():
    h1 = my_hashlib.sha256()
    ref1 = py_hashlib.sha256()

    for chunk in [b"hello ", b"world", b"", b"!" * 70, b"tail"]:
        h1.update(chunk)
        ref1.update(chunk)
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


def test_nist_and_rfc_vectors():
    assert my_hashlib.md5(b"").hexdigest() == "d41d8cd98f00b204e9800998ecf8427e"
    assert my_hashlib.md5(b"abc").hexdigest() == "900150983cd24fb0d6963f7d28e17f72"
    assert (
        my_hashlib.sha1(b"").hexdigest() == "da39a3ee5e6b4b0d3255bfef95601890afd80709"
    )
    assert (
        my_hashlib.sha1(b"abc").hexdigest()
        == "a9993e364706816aba3e25717850c26c9cd0d89d"
    )
    assert (
        my_hashlib.sha256(b"").hexdigest()
        == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )
    assert (
        my_hashlib.sha256(b"abc").hexdigest()
        == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )
    assert (
        my_hashlib.sha512(b"").hexdigest()
        == "cf83e1357eefb8bdf1542850d66d8007d620e4050b5715dc83f4a921d36ce9ce"
        "47d0d13c5d85f2b0ff8318d2877eec2f63b931bd47417a81a538327af927da3e"
    )
    assert (
        my_hashlib.sha512(b"abc").hexdigest()
        == "ddaf35a193617abacc417349ae20413112e6fa4e89a97ea20a9eeee64b55d39a"
        "2192992a274fc1a836ba3c23a3feebbd454d4423643ce80e2a9ac94fa54ca49f"
    )
    assert (
        my_hashlib.sha256(b"a" * 100000).hexdigest()
        == py_hashlib.sha256(b"a" * 100000).hexdigest()
    )
