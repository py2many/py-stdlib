"""A lexical analyzer class for simple shell-like syntaxes, backed by Rust FFI."""

from __future__ import annotations

import struct
from typing import Iterable, List, Optional

from ._cffi_util import load_rust_ffi, take_buf, take_str

__all__ = ["split", "quote", "join"]

_CDEF = """
    ByteBuf py_shlex_quote(const uint8_t* s, size_t s_len);
    ByteBuf py_shlex_split(
        const uint8_t* s, size_t s_len,
        int32_t comments, int32_t posix
    );
"""

_ffi, _lib = load_rust_ffi(_CDEF)


def quote(s: str) -> str:
    """Return a shell-escaped version of the string *s*."""
    raw = s.encode("utf-8", "surrogatepass")
    buf = _lib.py_shlex_quote(raw, len(raw))
    data, _err = take_buf(_ffi, _lib, buf)
    return data.decode("utf-8", "surrogatepass")


def join(split_command: Iterable[str]) -> str:
    """Return a shell-escaped string from *split_command*."""
    return " ".join(quote(arg) for arg in split_command)


def split(s: Optional[str], comments: bool = False, posix: bool = True) -> List[str]:
    """Split the string *s* using shell-like syntax."""
    if s is None:
        raise ValueError("s argument must not be None")
    raw = s.encode("utf-8", "surrogatepass")
    buf = _lib.py_shlex_split(raw, len(raw), 1 if comments else 0, 1 if posix else 0)
    data, err = take_buf(_ffi, _lib, buf)
    if err == 1:
        raise ValueError("No closing quotation")
    if err == 2:
        raise ValueError("No escaped character")
    if err != 0:
        raise ValueError(data.decode("utf-8", "replace") or "shlex.split failed")
    if len(data) < 4:
        return []
    (count,) = struct.unpack_from("<I", data, 0)
    pos = 4
    tokens: List[str] = []
    for _ in range(count):
        (tlen,) = struct.unpack_from("<I", data, pos)
        pos += 4
        tok = data[pos : pos + tlen].decode("utf-8", "surrogatepass")
        pos += tlen
        tokens.append(tok)
    return tokens


# Re-export take_str suppression check? Keep namespace clean.
del take_str
