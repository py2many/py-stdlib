"""RFC 2104 HMAC & constant-time compare backed by Static Python -> Rust."""

from __future__ import annotations

from typing import Any, Callable, Optional, Union

from ._cffi_util import load_rust_ffi, take_buf
from . import hashlib as _hashlib

_CDEF = """
    ByteBuf py_hmac_pad_key(const uint8_t* key, size_t key_len, size_t block_size, uint8_t pad_byte);
    int py_ct_compare_bytes(const uint8_t* a, size_t a_len, const uint8_t* b, size_t b_len);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_NAMED_HASHES = {
    "md5": _hashlib.md5,
    "sha1": _hashlib.sha1,
    "sha256": _hashlib.sha256,
    "sha512": _hashlib.sha512,
}


def _as_bytes(data: Any) -> bytes:
    if isinstance(data, bytes):
        return data
    if isinstance(data, (bytearray, memoryview)):
        return bytes(data)
    raise TypeError(
        f"key/msg: expected bytes or bytearray, but got {type(data).__name__!r}"
    )


def _resolve_digest_cons(digestmod: Any) -> Callable[..., Any]:
    if digestmod is None:
        raise TypeError("Missing required argument 'digestmod'.")
    if callable(digestmod):
        return digestmod
    if isinstance(digestmod, str):
        key = digestmod.lower()
        ctor = _NAMED_HASHES.get(key)
        if ctor is None:
            raise ValueError(f"unsupported hash type {digestmod}")
        return ctor
    raise TypeError(
        f"digestmod must be a string name or callable, not {type(digestmod).__name__}"
    )


def _pad_key(key: bytes, block_size: int, pad_byte: int) -> bytes:
    buf = _lib.py_hmac_pad_key(key, len(key), block_size, pad_byte)
    out, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise RuntimeError("py_hmac_pad_key failed")
    return out


class HMAC:
    """RFC 2104 HMAC object."""

    def __init__(
        self,
        key: Any,
        msg: Optional[Any] = None,
        digestmod: Any = None,
    ) -> None:
        key_bytes = _as_bytes(key)
        self._digest_cons = _resolve_digest_cons(digestmod)
        self._inner = self._digest_cons()
        self._outer = self._digest_cons()
        self.digest_size: int = int(self._inner.digest_size)
        self.block_size: int = int(getattr(self._inner, "block_size", 64))
        self.name: str = f"hmac-{self._inner.name}"

        if len(key_bytes) > self.block_size:
            key_bytes = self._digest_cons(key_bytes).digest()

        ipad = _pad_key(key_bytes, self.block_size, 0x36)
        opad = _pad_key(key_bytes, self.block_size, 0x5C)
        self._inner.update(ipad)
        self._outer.update(opad)
        if msg is not None:
            self.update(msg)

    def update(self, msg: Any) -> None:
        """Feed bytes-like msg into the HMAC object."""
        self._inner.update(_as_bytes(msg))

    def copy(self) -> "HMAC":
        """Return a separate copy of this HMAC object."""
        other = self.__class__.__new__(self.__class__)
        other._digest_cons = self._digest_cons
        other._inner = self._inner.copy()
        other._outer = self._outer.copy()
        other.digest_size = self.digest_size
        other.block_size = self.block_size
        other.name = self.name
        return other

    def _current(self) -> Any:
        h = self._outer.copy()
        h.update(self._inner.digest())
        return h

    def digest(self) -> bytes:
        """Return the hash value of this HMAC object as bytes."""
        return self._current().digest()

    def hexdigest(self) -> str:
        """Return the hash value of this HMAC object as a hex string."""
        return self._current().hexdigest()


def new(key: Any, msg: Optional[Any] = None, digestmod: Any = None) -> HMAC:
    """Create a new HMAC object."""
    return HMAC(key, msg, digestmod)


def digest(key: Any, msg: Any, digest: Any) -> bytes:
    """Return digest of msg for given secret key and digest algorithm."""
    return HMAC(key, msg, digest).digest()


def compare_digest(
    a: Union[str, bytes, bytearray, memoryview],
    b: Union[str, bytes, bytearray, memoryview],
) -> bool:
    """Return True if a == b using constant-time byte comparison."""
    if isinstance(a, str) and isinstance(b, str):
        try:
            ba = a.encode("ascii")
            bb = b.encode("ascii")
        except UnicodeEncodeError as exc:
            raise TypeError(
                "comparing strings with non-ASCII characters is not supported"
            ) from exc
    elif isinstance(a, (bytes, bytearray, memoryview)) and isinstance(
        b, (bytes, bytearray, memoryview)
    ):
        ba = bytes(a)
        bb = bytes(b)
    else:
        raise TypeError(
            f"unsupported operand types(s) or combination of types: "
            f"{type(a).__name__!r} and {type(b).__name__!r}"
        )
    return bool(_lib.py_ct_compare_bytes(ba, len(ba), bb, len(bb)))


__all__ = ["HMAC", "new", "digest", "compare_digest"]
