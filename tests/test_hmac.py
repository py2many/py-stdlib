import hashlib as py_hashlib
import hmac as py_hmac

import pytest

from stdlib import hashlib as my_hashlib
from stdlib import hmac as my_hmac


ALGS = ["md5", "sha1", "sha256", "sha512"]
KEYS = [
    b"",
    b"key",
    b"\x0b" * 20,
    b"Jefe",
    b"k" * 64,
    b"k" * 130,
    b"k" * 200,
]
MSGS = [
    b"",
    b"Hi There",
    b"what do ya want for nothing?",
    b"The quick brown fox jumps over the lazy dog" * 5,
]


@pytest.mark.parametrize("alg", ALGS)
@pytest.mark.parametrize("key", KEYS)
@pytest.mark.parametrize("msg", MSGS)
def test_hmac_matches_cpython_by_name(alg, key, msg):
    actual = my_hmac.new(key, msg, alg)
    expected = py_hmac.new(key, msg, alg)
    assert actual.digest() == expected.digest()
    assert actual.hexdigest() == expected.hexdigest()
    assert actual.name == expected.name
    assert actual.digest_size == expected.digest_size
    assert actual.block_size == expected.block_size
    assert my_hmac.digest(key, msg, alg) == py_hmac.digest(key, msg, alg)


@pytest.mark.parametrize("alg", ALGS)
def test_hmac_callable_digestmod_and_streaming(alg):
    my_ctor = getattr(my_hashlib, alg)
    py_ctor = getattr(py_hashlib, alg)
    h1 = my_hmac.new(b"secret", digestmod=my_ctor)
    ref = py_hmac.new(b"secret", digestmod=py_ctor)

    for chunk in [b"part1-", b"", b"part2-" * 20, b"end"]:
        h1.update(chunk)
        ref.update(chunk)
        assert h1.digest() == ref.digest()

    h2 = h1.copy()
    ref2 = ref.copy()
    h1.update(b"A")
    ref.update(b"A")
    h2.update(b"B")
    ref2.update(b"B")
    assert h1.hexdigest() == ref.hexdigest()
    assert h2.hexdigest() == ref2.hexdigest()


def test_rfc4231_case2_sha256():
    actual = my_hmac.new(b"Jefe", b"what do ya want for nothing?", "sha256").hexdigest()
    assert actual == "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"


def test_compare_digest():
    assert my_hmac.compare_digest(b"abc", b"abc") is True
    assert my_hmac.compare_digest(b"abc", b"abd") is False
    assert my_hmac.compare_digest(b"abc", b"ab") is False
    assert my_hmac.compare_digest(b"", b"") is True
    assert my_hmac.compare_digest("hello", "hello") is True
    assert my_hmac.compare_digest("hello", "world") is False
    assert my_hmac.compare_digest(bytearray(b"xyz"), memoryview(b"xyz")) is True
    with pytest.raises(TypeError):
        my_hmac.compare_digest(b"abc", "abc")
    with pytest.raises(TypeError):
        my_hmac.compare_digest("héllo", "héllo")


def test_hmac_errors():
    with pytest.raises(TypeError):
        my_hmac.new(b"key", b"msg")
    with pytest.raises(ValueError):
        my_hmac.new(b"key", b"msg", "unknown_alg")
    with pytest.raises(TypeError):
        my_hmac.new("str key", b"msg", "sha256")  # type: ignore[arg-type]
