"""Binary/ASCII conversions backed by Static Python (Lean 4 verified) -> Rust."""

from __future__ import annotations

from typing import Any

from ._cffi_util import load_rust_ffi, take_buf

_CDEF = """
    ByteBuf py_hex_encode(const uint8_t* data, size_t len);
    ByteBuf py_hex_decode(const uint8_t* data, size_t len);
    uint32_t py_crc32(uint32_t value, const uint8_t* data, size_t len);
    uint32_t py_adler32(uint32_t value, const uint8_t* data, size_t len);
"""

_ffi, _lib = load_rust_ffi(_CDEF)


class Error(ValueError):
    """Exception raised on invalid binary/ASCII conversion input."""


def _as_bytes(data: Any) -> bytes:
    if isinstance(data, bytes):
        return data
    if isinstance(data, (bytearray, memoryview)):
        return bytes(data)
    raise TypeError(f"a bytes-like object is required, not '{type(data).__name__}'")


def _as_ascii_bytes(data: Any) -> bytes:
    if isinstance(data, str):
        try:
            return data.encode("ascii")
        except UnicodeEncodeError as exc:
            raise ValueError(
                "string argument should contain only ASCII characters"
            ) from exc
    return _as_bytes(data)


def hexlify(data: Any, sep: Any = None, bytes_per_sep: int = 1) -> bytes:
    """Return the hexadecimal representation of the binary data."""
    raw = _as_bytes(data)
    buf = _lib.py_hex_encode(raw, len(raw))
    out, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise Error(out.decode("utf-8", errors="replace"))
    if sep is None:
        return out
    sep_bytes = _as_ascii_bytes(sep)
    if len(sep_bytes) != 1:
        raise ValueError("sep must be length 1.")
    if bytes_per_sep == 0 or not raw:
        return out
    step = abs(bytes_per_sep) * 2
    if bytes_per_sep > 0:
        chunks = [out[max(0, i - step) : i] for i in range(len(out), 0, -step)]
        chunks.reverse()
        return sep_bytes.join(chunks)
    chunks = [out[i : i + step] for i in range(0, len(out), step)]
    return sep_bytes.join(chunks)


b2a_hex = hexlify


def unhexlify(hexstr: Any) -> bytes:
    """Return the binary data represented by the hexadecimal string hexstr."""
    raw = _as_ascii_bytes(hexstr)
    buf = _lib.py_hex_decode(raw, len(raw))
    out, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise Error(out.decode("utf-8", errors="replace"))
    return out


a2b_hex = unhexlify


def crc32(data: Any, value: int = 0) -> int:
    """Compute IEEE 802.3 CRC-32 checksum of data, starting from value."""
    raw = _as_bytes(data)
    return int(_lib.py_crc32(value & 0xFFFFFFFF, raw, len(raw)))


def adler32(data: Any, value: int = 1) -> int:
    """Compute Adler-32 checksum of data, starting from value."""
    raw = _as_bytes(data)
    return int(_lib.py_adler32(value & 0xFFFFFFFF, raw, len(raw)))


__all__ = [
    "Error",
    "hexlify",
    "unhexlify",
    "b2a_hex",
    "a2b_hex",
    "crc32",
    "adler32",
]
