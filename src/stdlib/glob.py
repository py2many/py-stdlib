"""Filename globbing utility backed by Rust `std::fs` + Static Python matching."""

from __future__ import annotations

import os as _os
import re
import struct
from typing import Iterator, List, Optional, Union, cast

from ._cffi_util import load_rust_ffi, take_buf

_CDEF = """
    int py_glob_has_magic(const uint8_t* ptr, size_t len);
    ByteBuf py_glob_search(
        const uint8_t* root_ptr,
        size_t root_len,
        const uint8_t* pat_ptr,
        size_t pat_len,
        int recursive,
        int include_hidden
    );
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_MAGIC_RE = re.compile(r"([*?[])")
_MAGIC_BYTES_RE = re.compile(rb"([*?[])")

PathStr = Union[str, bytes]


def has_magic(s: PathStr) -> bool:
    """Return True if pathname pattern `s` contains glob metacharacters."""
    if isinstance(s, bytes):
        return bool(_lib.py_glob_has_magic(s, len(s)))
    sb = s.encode("utf-8")
    return bool(_lib.py_glob_has_magic(sb, len(sb)))


def escape(pathname: PathStr) -> PathStr:
    """Escape all special characters ('?', '*', '[')."""
    if isinstance(pathname, bytes):
        return _MAGIC_BYTES_RE.sub(rb"[\1]", pathname)
    return _MAGIC_RE.sub(r"[\1]", pathname)


def _decode_byte_list(data: bytes) -> List[bytes]:
    if len(data) < 4:
        return []
    (count,) = struct.unpack_from("<I", data, 0)
    pos = 4
    out: List[bytes] = []
    for _ in range(count):
        (n,) = struct.unpack_from("<I", data, pos)
        pos += 4
        out.append(data[pos : pos + n])
        pos += n
    return out


def _search(
    pathname: PathStr,
    *,
    root_dir: Optional[Union[str, bytes, _os.PathLike]] = None,
    recursive: bool = False,
    include_hidden: bool = False,
) -> List[PathStr]:
    is_bytes = isinstance(pathname, bytes)
    pat_b = pathname if is_bytes else _os.fspath(pathname).encode("utf-8")
    if root_dir is not None:
        rd = _os.fspath(root_dir)
        root_b = rd if isinstance(rd, bytes) else rd.encode("utf-8")
    else:
        root_b = b""

    data, err = take_buf(
        _ffi,
        _lib,
        _lib.py_glob_search(
            root_b,
            len(root_b),
            pat_b,
            len(pat_b),
            1 if recursive else 0,
            1 if include_hidden else 0,
        ),
    )
    if err != 0:
        return []
    items = _decode_byte_list(data)
    if is_bytes:
        return cast(List[PathStr], items)
    return cast(
        List[PathStr], [b.decode("utf-8", errors="surrogateescape") for b in items]
    )


def glob(
    pathname: PathStr,
    *,
    root_dir: Optional[Union[str, bytes, _os.PathLike]] = None,
    dir_fd: Optional[int] = None,
    recursive: bool = False,
    include_hidden: bool = False,
) -> List[PathStr]:
    """Return a list of paths matching a pathname pattern."""
    return list(
        iglob(
            pathname,
            root_dir=root_dir,
            dir_fd=dir_fd,
            recursive=recursive,
            include_hidden=include_hidden,
        )
    )


def iglob(
    pathname: PathStr,
    *,
    root_dir: Optional[Union[str, bytes, _os.PathLike]] = None,
    dir_fd: Optional[int] = None,
    recursive: bool = False,
    include_hidden: bool = False,
) -> Iterator[PathStr]:
    """Return an iterator which yields the paths matching a pathname pattern."""
    if dir_fd is not None:
        raise NotImplementedError("dir_fd is not supported")
    yield from _search(
        pathname,
        root_dir=root_dir,
        recursive=recursive,
        include_hidden=include_hidden,
    )


__all__ = [
    "glob",
    "iglob",
    "escape",
    "has_magic",
]
