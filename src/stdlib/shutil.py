"""High-level file operations backed by Rust `std::fs` FFI."""

from __future__ import annotations

from typing import Union

from ._cffi_util import load_rust_ffi, take_buf, take_str

_CDEF = """
    ByteBuf py_shutil_copy2(const uint8_t* src_ptr, size_t src_len, const uint8_t* dst_ptr, size_t dst_len);
    ByteBuf py_shutil_rmtree(const uint8_t* ptr, size_t len, int ignore_errors);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

PathLike = Union[str, object]


def _fspath_str(p) -> str:
    if isinstance(p, str):
        return p
    if hasattr(p, "__fspath__"):
        res = p.__fspath__()
        if isinstance(res, bytes):
            return res.decode("utf-8")
        return res
    return str(p)


def copy2(src: PathLike, dst: PathLike) -> str:
    """Copy file data and metadata (permissions, atime, mtime) from `src` to `dst`.

    If `dst` is an existing directory, copies into `dst / basename(src)`.
    Returns the path to the newly created file.
    """
    ss = _fspath_str(src)
    ds = _fspath_str(dst)
    sb = ss.encode("utf-8")
    db = ds.encode("utf-8")
    data, err = take_buf(_ffi, _lib, _lib.py_shutil_copy2(sb, len(sb), db, len(db)))
    if err != 0:
        raise OSError(err, data.decode("utf-8", errors="replace"), ss)
    return data.decode("utf-8", errors="surrogateescape")


def rmtree(path: PathLike, ignore_errors: bool = False) -> None:
    """Recursively delete a directory tree without following directory symlinks."""
    ps = _fspath_str(path)
    pb = ps.encode("utf-8")
    msg, err = take_str(
        _ffi, _lib, _lib.py_shutil_rmtree(pb, len(pb), 1 if ignore_errors else 0)
    )
    if err != 0:
        raise OSError(err, msg, ps)


__all__ = ["copy2", "rmtree"]
