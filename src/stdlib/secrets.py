"""Cryptographically strong random tokens backed by Rust /dev/urandom CSPRNG."""

from __future__ import annotations

from typing import Optional

from ._cffi_util import load_rust_ffi, take_buf
from . import base64 as _base64
from . import binascii as _binascii
from .hmac import compare_digest

_CDEF = """
    ByteBuf py_csprng_bytes(size_t n);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

DEFAULT_ENTROPY = 32


def token_bytes(nbytes: Optional[int] = None) -> bytes:
    """Return a random byte string containing nbytes bytes."""
    if nbytes is None:
        nbytes = DEFAULT_ENTROPY
    if nbytes < 0:
        raise ValueError("negative argument not allowed")
    buf = _lib.py_csprng_bytes(nbytes)
    out, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise OSError(out.decode("utf-8", errors="replace"))
    return out


def token_hex(nbytes: Optional[int] = None) -> str:
    """Return a random text string, in hexadecimal, with nbytes random bytes."""
    return _binascii.hexlify(token_bytes(nbytes)).decode("ascii")


def token_urlsafe(nbytes: Optional[int] = None) -> str:
    """Return a random URL-safe text string with nbytes random bytes."""
    tok = token_bytes(nbytes)
    return _base64.urlsafe_b64encode(tok).rstrip(b"=").decode("ascii")


__all__ = [
    "DEFAULT_ENTROPY",
    "token_bytes",
    "token_hex",
    "token_urlsafe",
    "compare_digest",
]
