"""RFC 4648 Base64 & Base32 backed by Static Python (Lean 4 verified) -> Rust."""

from __future__ import annotations

from typing import Any, Optional

from ._cffi_util import load_rust_ffi, take_buf
from .binascii import Error as _BinasciiError

_CDEF = """
    ByteBuf py_b64_encode(const uint8_t* data, size_t len, int urlsafe);
    ByteBuf py_b64_decode(const uint8_t* data, size_t len, int urlsafe, int validate);
    ByteBuf py_b32_encode(const uint8_t* data, size_t len);
    ByteBuf py_b32_decode(const uint8_t* data, size_t len, int casefold, uint8_t map01);
"""

_ffi, _lib = load_rust_ffi(_CDEF)


def _bytes_from_encode_input(s: Any) -> bytes:
    if isinstance(s, bytes):
        return s
    if isinstance(s, (bytearray, memoryview)):
        return bytes(s)
    raise TypeError(f"a bytes-like object is required, not '{type(s).__name__}'")


def _bytes_from_decode_input(s: Any) -> bytes:
    if isinstance(s, str):
        try:
            return s.encode("ascii")
        except UnicodeEncodeError as exc:
            raise ValueError(
                "string argument should contain only ASCII characters"
            ) from exc
    return _bytes_from_encode_input(s)


def b64encode(s: Any, altchars: Optional[Any] = None) -> bytes:
    """Encode the bytes-like object s using Base64 and return a bytes object."""
    raw = _bytes_from_encode_input(s)
    if altchars is not None:
        alt = _bytes_from_encode_input(altchars)
        if len(alt) != 2:
            raise ValueError(
                f"altchars must be a 2-byte bytes-like object, not {len(alt)}"
            )
        if alt == b"-_":
            buf = _lib.py_b64_encode(raw, len(raw), 1)
            out, err = take_buf(_ffi, _lib, buf)
            if err != 0:
                raise _BinasciiError(out.decode("utf-8", errors="replace"))
            return out
        buf = _lib.py_b64_encode(raw, len(raw), 0)
        out, err = take_buf(_ffi, _lib, buf)
        if err != 0:
            raise _BinasciiError(out.decode("utf-8", errors="replace"))
        return out.translate(bytes.maketrans(b"+/", alt))
    buf = _lib.py_b64_encode(raw, len(raw), 0)
    out, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise _BinasciiError(out.decode("utf-8", errors="replace"))
    return out


def b64decode(s: Any, altchars: Optional[Any] = None, validate: bool = False) -> bytes:
    """Decode the Base64 encoded bytes-like object or ASCII string s."""
    raw = _bytes_from_decode_input(s)
    urlsafe = 0
    if altchars is not None:
        alt = _bytes_from_encode_input(altchars)
        if len(alt) != 2:
            raise ValueError(
                f"altchars must be a 2-byte bytes-like object, not {len(alt)}"
            )
        if alt == b"-_":
            urlsafe = 1
        else:
            raw = raw.translate(bytes.maketrans(alt, b"+/"))
    buf = _lib.py_b64_decode(raw, len(raw), urlsafe, 1 if validate else 0)
    out, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise _BinasciiError(out.decode("utf-8", errors="replace"))
    return out


def urlsafe_b64encode(s: Any) -> bytes:
    """Encode bytes using the URL- and filesystem-safe Base64 alphabet."""
    raw = _bytes_from_encode_input(s)
    buf = _lib.py_b64_encode(raw, len(raw), 1)
    out, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise _BinasciiError(out.decode("utf-8", errors="replace"))
    return out


def urlsafe_b64decode(s: Any) -> bytes:
    """Decode bytes using the URL- and filesystem-safe Base64 alphabet."""
    raw = _bytes_from_decode_input(s)
    buf = _lib.py_b64_decode(raw, len(raw), 1, 0)
    out, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise _BinasciiError(out.decode("utf-8", errors="replace"))
    return out


def b32encode(s: Any) -> bytes:
    """Encode the bytes-like object s using Base32 and return a bytes object."""
    raw = _bytes_from_encode_input(s)
    buf = _lib.py_b32_encode(raw, len(raw))
    out, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise _BinasciiError(out.decode("utf-8", errors="replace"))
    return out


def b32decode(s: Any, casefold: bool = False, map01: Optional[Any] = None) -> bytes:
    """Decode the Base32 encoded bytes-like object or ASCII string s."""
    raw = _bytes_from_decode_input(s)
    map_byte = 0
    if map01 is not None:
        m = _bytes_from_decode_input(map01)
        if len(m) != 1:
            raise ValueError("map01 must be a 1-byte value")
        map_byte = m[0]
    buf = _lib.py_b32_decode(raw, len(raw), 1 if casefold else 0, map_byte)
    out, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise _BinasciiError(out.decode("utf-8", errors="replace"))
    return out


__all__ = [
    "b64encode",
    "b64decode",
    "urlsafe_b64encode",
    "urlsafe_b64decode",
    "b32encode",
    "b32decode",
]
