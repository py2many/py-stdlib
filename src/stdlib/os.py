"""OS operations backed by Rust `std::fs` / `std::env` FFI."""

from __future__ import annotations

import struct
from typing import Generator, List, Optional, Tuple, Union, overload

from stdlib import pathlib

from ._cffi_util import load_rust_ffi, take_buf, take_str

_CDEF = """
    ByteBuf py_os_getenv(const uint8_t* key_ptr, size_t key_len, int* found_out);
    ByteBuf py_os_listdir(const uint8_t* ptr, size_t len);
    ByteBuf py_os_mkdir(const uint8_t* ptr, size_t len, uint32_t mode);
    ByteBuf py_os_makedirs(const uint8_t* ptr, size_t len, uint32_t mode, int exist_ok);
    ByteBuf py_os_rmdir(const uint8_t* ptr, size_t len);
    ByteBuf py_os_remove(const uint8_t* ptr, size_t len);
    ByteBuf py_os_rename(const uint8_t* src_ptr, size_t src_len, const uint8_t* dst_ptr, size_t dst_len);
    ByteBuf py_os_chdir(const uint8_t* ptr, size_t len);
    ByteBuf py_os_getcwd(void);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

# Permission bit constants
S_IRWXU = 0o700
S_IRWXG = 0o070
S_IRWXO = 0o007

PathLike = Union[str, pathlib.Path]


def _fspath_str(p) -> str:
    if isinstance(p, str):
        return p
    if hasattr(p, "__fspath__"):
        res = p.__fspath__()
        if isinstance(res, bytes):
            return res.decode("utf-8")
        return res
    return str(p)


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


def _check_err(err: int, msg: str, path: str = "") -> None:
    if err != 0:
        if path:
            raise OSError(err, msg, path)
        raise OSError(err, msg)


def getenv(key: str, default: Optional[str] = None) -> Optional[str]:
    """Return the value of environment variable `key`, or `default` if unset."""
    kb = key.encode("utf-8")
    found = _ffi.new("int[1]")
    val, err = take_str(_ffi, _lib, _lib.py_os_getenv(kb, len(kb), found))
    if err != 0:
        _check_err(err, val)
    if found[0] == 0:
        return default
    return val


def mkdir(path: PathLike, mode: int = S_IRWXU | S_IRWXG | S_IRWXO) -> None:
    """Create a directory."""
    ps = _fspath_str(path)
    pb = ps.encode("utf-8")
    msg, err = take_str(_ffi, _lib, _lib.py_os_mkdir(pb, len(pb), mode))
    _check_err(err, msg, ps)


def makedirs(name: PathLike, mode: int = 0o777, exist_ok: bool = False) -> None:
    """Super-mkdir; create leaf directory and all intermediate ones."""
    ps = _fspath_str(name)
    pb = ps.encode("utf-8")
    msg, err = take_str(
        _ffi, _lib, _lib.py_os_makedirs(pb, len(pb), mode, 1 if exist_ok else 0)
    )
    _check_err(err, msg, ps)


def rmdir(path: PathLike) -> None:
    """Remove a directory."""
    ps = _fspath_str(path)
    pb = ps.encode("utf-8")
    msg, err = take_str(_ffi, _lib, _lib.py_os_rmdir(pb, len(pb)))
    _check_err(err, msg, ps)


def remove(path: PathLike) -> None:
    """Remove a file."""
    ps = _fspath_str(path)
    pb = ps.encode("utf-8")
    msg, err = take_str(_ffi, _lib, _lib.py_os_remove(pb, len(pb)))
    _check_err(err, msg, ps)


def rename(src: PathLike, dst: PathLike) -> None:
    """Rename a file or directory."""
    ss = _fspath_str(src)
    ds = _fspath_str(dst)
    sb = ss.encode("utf-8")
    db = ds.encode("utf-8")
    msg, err = take_str(_ffi, _lib, _lib.py_os_rename(sb, len(sb), db, len(db)))
    _check_err(err, msg, ss)


@overload
def listdir(path: str = ".") -> List[str]: ...


@overload
def listdir(path: pathlib.Path) -> List[pathlib.Path]: ...


def listdir(path: PathLike = ".") -> Union[List[str], List[pathlib.Path]]:
    """Return a list of entries in `path`.

    Supports both `str` (-> `List[str]`, matching CPython) and `stdlib.pathlib.Path`
    (-> `List[pathlib.Path]`, preserving existing `tests/test_os.py` contract).
    """
    is_path_obj = isinstance(path, pathlib.Path)
    ps = _fspath_str(path)
    pb = ps.encode("utf-8")
    data, err = take_buf(_ffi, _lib, _lib.py_os_listdir(pb, len(pb)))
    if err != 0:
        _check_err(err, data.decode("utf-8", errors="replace"), ps)
    names = [
        b.decode("utf-8", errors="surrogateescape") for b in _decode_byte_list(data)
    ]
    if is_path_obj:
        return [pathlib.Path(n) for n in names]
    return names


def walk(top: PathLike) -> Generator[Tuple[str, List[str], List[str]], None, None]:
    """Recursively walk a directory tree."""
    top_str = _fspath_str(top)
    top_path = pathlib.Path(top_str)
    dirs: List[str] = []
    files: List[str] = []
    for name in listdir(top_str):
        assert isinstance(name, str)
        full_path = top_path / name
        if full_path.is_dir():
            dirs.append(name)
        else:
            files.append(name)
    yield top_str, dirs, files
    for dir_name in dirs:
        yield from walk(str(top_path / dir_name))


def chdir(path: PathLike) -> None:
    """Change the current working directory."""
    ps = _fspath_str(path)
    pb = ps.encode("utf-8")
    msg, err = take_str(_ffi, _lib, _lib.py_os_chdir(pb, len(pb)))
    _check_err(err, msg, ps)


def getcwd() -> str:
    """Return the current working directory."""
    data, err = take_buf(_ffi, _lib, _lib.py_os_getcwd())
    if err != 0:
        _check_err(err, data.decode("utf-8", errors="replace"))
    return data.decode("utf-8", errors="surrogateescape")


__all__ = [
    "S_IRWXU",
    "S_IRWXG",
    "S_IRWXO",
    "getenv",
    "mkdir",
    "makedirs",
    "rmdir",
    "remove",
    "rename",
    "listdir",
    "walk",
    "chdir",
    "getcwd",
]
