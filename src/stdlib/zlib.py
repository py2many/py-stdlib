"""Data compression/decompression compatible with CPython `zlib` (RFC 1950 / 1951)."""

from __future__ import annotations

from typing import Union

from ._cffi_util import load_rust_ffi, take_buf

_CDEF = """
    ByteBuf py_zlib_compress(const uint8_t* ptr, size_t len, int level);
    ByteBuf py_zlib_decompress(const uint8_t* ptr, size_t len);
    uint32_t py_zlib_adler32(const uint8_t* ptr, size_t len, uint32_t value);
    uint32_t py_zlib_crc32(const uint8_t* ptr, size_t len, uint32_t value);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

Z_DEFAULT_COMPRESSION = -1
Z_NO_COMPRESSION = 0
Z_BEST_SPEED = 1
Z_BEST_COMPRESSION = 9
MAX_WBITS = 15

BytesLike = Union[bytes, bytearray, memoryview]


class error(Exception):
    """Exception raised on compression and decompression errors."""


def _as_bytes(data: BytesLike) -> bytes:
    if isinstance(data, bytes):
        return data
    if isinstance(data, (bytearray, memoryview)):
        return bytes(data)
    raise TypeError(f"a bytes-like object is required, not '{type(data).__name__}'")


def compress(data: BytesLike, /, level: int = Z_DEFAULT_COMPRESSION) -> bytes:
    """Return a bytes object containing compressed data (RFC 1950 zlib stream)."""
    raw = _as_bytes(data)
    if level == -1:
        eff_level = 6
    elif 0 <= level <= 9:
        eff_level = level
    else:
        raise error("Bad compression level")
    buf, err = take_buf(_ffi, _lib, _lib.py_zlib_compress(raw, len(raw), eff_level))
    if err != 0:
        raise error(buf.decode("utf-8", errors="replace"))
    return buf


def decompress(
    data: BytesLike, /, wbits: int = MAX_WBITS, bufsize: int = 16384
) -> bytes:
    """Return a bytes object containing the uncompressed data."""
    raw = _as_bytes(data)
    if not raw:
        raise error("Error -5 while decompressing data: incomplete or truncated stream")
    if wbits != MAX_WBITS and wbits != 15:
        raise error(f"Unsupported wbits: {wbits}")
    buf, err = take_buf(_ffi, _lib, _lib.py_zlib_decompress(raw, len(raw)))
    if err != 0:
        raise error(buf.decode("utf-8", errors="replace"))
    return buf


def adler32(data: BytesLike, value: int = 1, /) -> int:
    """Compute an Adler-32 checksum of data."""
    raw = _as_bytes(data)
    return int(_lib.py_zlib_adler32(raw, len(raw), value & 0xFFFFFFFF))


def crc32(data: BytesLike, value: int = 0, /) -> int:
    """Compute a CRC-32 checksum of data."""
    raw = _as_bytes(data)
    return int(_lib.py_zlib_crc32(raw, len(raw), value & 0xFFFFFFFF))


__all__ = [
    "error",
    "compress",
    "decompress",
    "adler32",
    "crc32",
    "Z_DEFAULT_COMPRESSION",
    "Z_NO_COMPRESSION",
    "Z_BEST_SPEED",
    "Z_BEST_COMPRESSION",
    "MAX_WBITS",
]
