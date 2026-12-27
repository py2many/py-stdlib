"""Interpret bytes as packed binary data backed by Rust FFI + Lean 4 verified cores."""

from __future__ import annotations

import struct as _py_struct
from typing import Any, Tuple, Union

from ._cffi_util import load_rust_ffi, take_buf

__all__ = [
    "error",
    "Struct",
    "calcsize",
    "pack",
    "pack_into",
    "unpack",
    "unpack_from",
]


class error(Exception):
    """Exception raised on various occasions during struct packing/unpacking."""


_CDEF = """
    typedef struct {
        uint8_t tag;
        int64_t i_val;
        uint64_t u_val;
        double f_val;
        const uint8_t* b_ptr;
        size_t b_len;
    } StructVal;

    int64_t py_struct_calcsize(const uint8_t* fmt_ptr, size_t fmt_len);
    ByteBuf py_struct_pack(
        const uint8_t* fmt_ptr,
        size_t fmt_len,
        const StructVal* vals_ptr,
        size_t vals_len
    );
    ByteBuf py_struct_unpack(
        const uint8_t* fmt_ptr,
        size_t fmt_len,
        const uint8_t* buf_ptr,
        size_t buf_len
    );
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_I64_MIN = -(1 << 63)
_I64_MAX = (1 << 63) - 1
_U64_MAX = (1 << 64) - 1


def _fmt_bytes(fmt: Union[str, bytes]) -> bytes:
    if isinstance(fmt, bytes):
        return fmt
    if isinstance(fmt, str):
        try:
            return fmt.encode("ascii")
        except UnicodeEncodeError as exc:
            raise error("bad char in struct format") from exc
    raise TypeError(
        f"a bytes-like object or str is required, not '{type(fmt).__name__}'"
    )


def _encode_vals(values: Tuple[Any, ...]) -> Tuple[Any, list[Any]]:
    n = len(values)
    if n == 0:
        return _ffi.NULL, []
    arr = _ffi.new("StructVal[]", n)
    keepalive: list[Any] = []
    for i, val in enumerate(values):
        slot = arr[i]
        if isinstance(val, bool):
            slot.tag = 3
            slot.i_val = 1 if val else 0
        elif isinstance(val, int):
            if _I64_MIN <= val <= _I64_MAX:
                slot.tag = 0
                slot.i_val = val
            elif 0 <= val <= _U64_MAX:
                slot.tag = 1
                slot.u_val = val
            else:
                raise error("argument out of range")
        elif isinstance(val, float):
            slot.tag = 2
            slot.f_val = val
        elif isinstance(val, (bytes, bytearray, memoryview)):
            b = bytes(val)
            buf = _ffi.from_buffer("const uint8_t[]", b)
            keepalive.append(b)
            keepalive.append(buf)
            slot.tag = 4
            slot.b_ptr = buf
            slot.b_len = len(b)
        else:
            raise error(f"unsupported argument type: {type(val).__name__}")
    return arr, keepalive


def _decode_tagged_tuple(data: bytes) -> Tuple[Any, ...]:
    items: list[Any] = []
    pos = 0
    total = len(data)
    while pos < total:
        tag = data[pos]
        pos += 1
        if tag == 0:
            items.append(int.from_bytes(data[pos : pos + 8], "little", signed=True))
            pos += 8
        elif tag == 1:
            items.append(int.from_bytes(data[pos : pos + 8], "little", signed=False))
            pos += 8
        elif tag == 2:
            # Exact IEEE-754 bit reinterpretation of 8-byte LE float64.
            items.append(_py_struct.unpack("<d", data[pos : pos + 8])[0])
            pos += 8
        elif tag == 3:
            items.append(data[pos] != 0)
            pos += 1
        elif tag == 4:
            blen = int.from_bytes(data[pos : pos + 8], "little", signed=False)
            pos += 8
            items.append(data[pos : pos + blen])
            pos += blen
        else:
            raise error(f"corrupt unpack stream tag: {tag}")
    return tuple(items)


def calcsize(fmt: Union[str, bytes]) -> int:
    """Return the size of the struct corresponding to the format string fmt."""
    fb = _fmt_bytes(fmt)
    ptr = _ffi.from_buffer("const uint8_t[]", fb) if fb else _ffi.NULL
    size = int(_lib.py_struct_calcsize(ptr, len(fb)))
    if size < 0:
        raise error("bad char in struct format")
    return size


def pack(fmt: Union[str, bytes], *values: Any) -> bytes:
    """Return a bytes object containing values packed according to fmt."""
    fb = _fmt_bytes(fmt)
    f_ptr = _ffi.from_buffer("const uint8_t[]", fb) if fb else _ffi.NULL
    v_arr, _keep = _encode_vals(values)
    raw = _lib.py_struct_pack(f_ptr, len(fb), v_arr, len(values))
    data, err = take_buf(_ffi, _lib, raw)
    if err != 0:
        msg = data.decode("utf-8", errors="replace") if data else "struct pack error"
        raise error(msg)
    return data


def unpack(fmt: Union[str, bytes], buffer: Any) -> Tuple[Any, ...]:
    """Unpack from buffer according to the format string fmt."""
    fb = _fmt_bytes(fmt)
    bb = bytes(memoryview(buffer))
    f_ptr = _ffi.from_buffer("const uint8_t[]", fb) if fb else _ffi.NULL
    b_ptr = _ffi.from_buffer("const uint8_t[]", bb) if bb else _ffi.NULL
    raw = _lib.py_struct_unpack(f_ptr, len(fb), b_ptr, len(bb))
    data, err = take_buf(_ffi, _lib, raw)
    if err != 0:
        msg = data.decode("utf-8", errors="replace") if data else "struct unpack error"
        raise error(msg)
    return _decode_tagged_tuple(data)


def pack_into(fmt: Union[str, bytes], buffer: Any, offset: int, *values: Any) -> None:
    """Pack values into buffer starting at offset."""
    packed = pack(fmt, *values)
    size = len(packed)
    mv = memoryview(buffer)
    buf_len = len(mv)
    if offset < 0:
        offset += buf_len
    if offset < 0 or offset + size > buf_len:
        raise error(
            f"pack_into requires a buffer of at least {size} bytes for packing "
            f"{size} bytes at offset {offset} (actual buffer size is {buf_len})"
        )
    mv[offset : offset + size] = packed


def unpack_from(
    fmt: Union[str, bytes], buffer: Any, offset: int = 0
) -> Tuple[Any, ...]:
    """Unpack from buffer starting at offset."""
    size = calcsize(fmt)
    mv = memoryview(buffer)
    buf_len = len(mv)
    if offset < 0:
        offset += buf_len
    if offset < 0 or offset + size > buf_len:
        raise error(
            f"unpack_from requires a buffer of at least {size} bytes for unpacking "
            f"{size} bytes at offset {offset} (actual buffer size is {buf_len})"
        )
    return unpack(fmt, mv[offset : offset + size])


class Struct:
    """Compiled struct object supporting pack, unpack, pack_into, unpack_from."""

    __slots__ = ("format", "size")

    def __init__(self, fmt: Union[str, bytes]) -> None:
        if isinstance(fmt, bytes):
            self.format: str = fmt.decode("ascii")
        elif isinstance(fmt, str):
            self.format = fmt
        else:
            raise TypeError(
                f"Struct() argument 1 must be a str or bytes object, not {type(fmt).__name__}"
            )
        self.size: int = calcsize(fmt)

    def pack(self, *values: Any) -> bytes:
        return pack(self.format, *values)

    def pack_into(self, buffer: Any, offset: int, *values: Any) -> None:
        pack_into(self.format, buffer, offset, *values)

    def unpack(self, buffer: Any) -> Tuple[Any, ...]:
        return unpack(self.format, buffer)

    def unpack_from(self, buffer: Any, offset: int = 0) -> Tuple[Any, ...]:
        return unpack_from(self.format, buffer, offset)
