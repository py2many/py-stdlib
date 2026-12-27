import string

import pytest

from stdlib import secrets as my_secrets


def test_token_bytes():
    default = my_secrets.token_bytes()
    assert isinstance(default, bytes)
    assert len(default) == my_secrets.DEFAULT_ENTROPY == 32
    assert my_secrets.token_bytes(0) == b""
    assert len(my_secrets.token_bytes(16)) == 16
    assert len(my_secrets.token_bytes(64)) == 64
    assert my_secrets.token_bytes(32) != my_secrets.token_bytes(32)
    with pytest.raises(ValueError):
        my_secrets.token_bytes(-1)


def test_token_hex():
    default = my_secrets.token_hex()
    assert isinstance(default, str)
    assert len(default) == 64
    assert all(ch in string.hexdigits for ch in default)
    assert my_secrets.token_hex(0) == ""
    t = my_secrets.token_hex(16)
    assert len(t) == 32
    assert t == t.lower()
    assert my_secrets.token_hex(16) != my_secrets.token_hex(16)
    with pytest.raises(ValueError):
        my_secrets.token_hex(-5)


def test_token_urlsafe():
    allowed = set(string.ascii_letters + string.digits + "-_")
    t = my_secrets.token_urlsafe(32)
    assert isinstance(t, str)
    assert len(t) > 0
    assert set(t).issubset(allowed)
    assert my_secrets.token_urlsafe(0) == ""
    assert my_secrets.token_urlsafe(24) != my_secrets.token_urlsafe(24)
    assert my_secrets.compare_digest(t, t) is True
