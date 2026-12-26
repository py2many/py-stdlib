"""Path manipulation and filesystem API backed by Static Python (Lean 4) + Rust FFI."""

from __future__ import annotations

import errno as _errno
import struct
from typing import List, Union

from ._cffi_util import load_rust_ffi, take_buf, take_str

_CDEF = """
    ByteBuf py_path_normalize(const uint8_t* ptr, size_t len);
    ByteBuf py_path_join(const uint8_t* a_ptr, size_t a_len, const uint8_t* b_ptr, size_t b_len);
    ByteBuf py_path_parent(const uint8_t* ptr, size_t len);
    ByteBuf py_path_basename(const uint8_t* ptr, size_t len);
    int py_path_glob_match(const uint8_t* pat_ptr, size_t pat_len, const uint8_t* txt_ptr, size_t txt_len);

    int py_path_exists(const uint8_t* ptr, size_t len);
    int py_path_is_dir(const uint8_t* ptr, size_t len);
    int py_path_is_file(const uint8_t* ptr, size_t len);
    ByteBuf py_path_read_bytes(const uint8_t* ptr, size_t len);
    ByteBuf py_path_write_bytes(const uint8_t* path_ptr, size_t path_len, const uint8_t* data_ptr, size_t data_len);
    ByteBuf py_path_iterdir(const uint8_t* ptr, size_t len);
    ByteBuf py_path_glob(const uint8_t* root_ptr, size_t root_len, const uint8_t* pat_ptr, size_t pat_len);

    ByteBuf py_os_mkdir(const uint8_t* ptr, size_t len, uint32_t mode);
    ByteBuf py_os_makedirs(const uint8_t* ptr, size_t len, uint32_t mode, int exist_ok);
    ByteBuf py_os_rmdir(const uint8_t* ptr, size_t len);
    ByteBuf py_os_remove(const uint8_t* ptr, size_t len);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

PathLike = Union[str, "Path"]


def _as_str(p) -> str:
    if isinstance(p, Path):
        return p._path
    if isinstance(p, str):
        return p
    if hasattr(p, "__fspath__"):
        res = p.__fspath__()
        if isinstance(res, bytes):
            return res.decode("utf-8")
        return res
    return str(p)


def _raise_os_error(err: int, msg: str, path: str = "") -> None:
    if err == 0:
        return
    if path:
        raise OSError(err, msg, path)
    raise OSError(err, msg)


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


def _strip_trailing_slashes(s: str) -> str:
    if not s:
        return "."
    stripped = s.rstrip("/")
    if not stripped:
        return "/"
    return stripped


def _path_join_str(a: str, b: str) -> str:
    ab = a.encode("utf-8")
    bb = b.encode("utf-8")
    buf = _lib.py_path_join(ab, len(ab), bb, len(bb))
    out, _ = take_str(_ffi, _lib, buf)
    return out


def _path_normalize_str(s: str) -> str:
    sb = s.encode("utf-8")
    buf = _lib.py_path_normalize(sb, len(sb))
    out, _ = take_str(_ffi, _lib, buf)
    return out


def _path_parent_str(s: str) -> str:
    sb = s.encode("utf-8")
    buf = _lib.py_path_parent(sb, len(sb))
    out, _ = take_str(_ffi, _lib, buf)
    return out


def _path_basename_str(s: str) -> str:
    sb = s.encode("utf-8")
    buf = _lib.py_path_basename(sb, len(sb))
    out, _ = take_str(_ffi, _lib, buf)
    return out


def _glob_match_str(pattern: str, text: str) -> bool:
    pb = pattern.encode("utf-8")
    tb = text.encode("utf-8")
    return bool(_lib.py_path_glob_match(pb, len(pb), tb, len(tb)))


class Path:
    """POSIX filesystem path backed by verified Static Python + Rust FFI."""

    __slots__ = ("_path",)

    def __init__(self, *args: PathLike) -> None:
        if not args:
            self._path = "."
            return
        acc = _as_str(args[0])
        if acc == "":
            acc = "."
        for part in args[1:]:
            ps = _as_str(part)
            if ps == "" or ps == ".":
                continue
            acc = _path_join_str(acc, ps)
        # Collapse redundant slashes while preserving leading '/' and '..'
        self._path = _collapse_slashes(_strip_trailing_slashes(acc))

    def __str__(self) -> str:
        return self._path

    def __repr__(self) -> str:
        return f"Path({self._path!r})"

    def __fspath__(self) -> str:
        return self._path

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Path):
            return NotImplemented
        return self._path == other._path

    def __hash__(self) -> int:
        return hash(self._path)

    def __truediv__(self, other: PathLike) -> "Path":
        other_s = _as_str(other)
        if other_s == "" or other_s == ".":
            return Path(self._path)
        joined = _path_join_str(self._path, other_s)
        return Path(joined)

    def normalize(self) -> "Path":
        """Normalize redundant separators, '.' and '..' using verified Static Python."""
        return Path(_path_normalize_str(self._path))

    def match_glob(self, pattern: str) -> bool:
        """Match path name against a glob pattern using verified Static Python."""
        return _glob_match_str(pattern, self.name)

    def exists(self) -> bool:
        pb = self._path.encode("utf-8")
        return bool(_lib.py_path_exists(pb, len(pb)))

    def is_dir(self) -> bool:
        pb = self._path.encode("utf-8")
        return bool(_lib.py_path_is_dir(pb, len(pb)))

    def is_file(self) -> bool:
        pb = self._path.encode("utf-8")
        return bool(_lib.py_path_is_file(pb, len(pb)))

    def read_bytes(self) -> bytes:
        pb = self._path.encode("utf-8")
        data, err = take_buf(_ffi, _lib, _lib.py_path_read_bytes(pb, len(pb)))
        if err != 0:
            _raise_os_error(err, data.decode("utf-8", errors="replace"), self._path)
        return data

    def write_bytes(self, data: bytes) -> int:
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError(
                f"a bytes-like object is required, not '{type(data).__name__}'"
            )
        raw = bytes(data)
        pb = self._path.encode("utf-8")
        msg, err = take_str(
            _ffi, _lib, _lib.py_path_write_bytes(pb, len(pb), raw, len(raw))
        )
        if err != 0:
            _raise_os_error(err, msg, self._path)
        return len(raw)

    def read_text(self, encoding: str = "utf-8", errors: str = "strict") -> str:
        return self.read_bytes().decode(encoding, errors)

    def write_text(
        self, data: str, encoding: str = "utf-8", errors: str = "strict"
    ) -> int:
        if not isinstance(data, str):
            raise TypeError(f"data must be str, not {type(data).__name__}")
        raw = data.encode(encoding, errors)
        self.write_bytes(raw)
        return len(data)

    def mkdir(
        self, mode: int = 0o777, parents: bool = False, exist_ok: bool = False
    ) -> None:
        pb = self._path.encode("utf-8")
        if parents:
            msg, err = take_str(
                _ffi,
                _lib,
                _lib.py_os_makedirs(pb, len(pb), mode, 1 if exist_ok else 0),
            )
            if err != 0:
                _raise_os_error(err, msg, self._path)
        else:
            msg, err = take_str(_ffi, _lib, _lib.py_os_mkdir(pb, len(pb), mode))
            if err != 0:
                if exist_ok and err == _errno.EEXIST and self.is_dir():
                    return
                _raise_os_error(err, msg, self._path)

    def rmdir(self) -> None:
        pb = self._path.encode("utf-8")
        msg, err = take_str(_ffi, _lib, _lib.py_os_rmdir(pb, len(pb)))
        if err != 0:
            _raise_os_error(err, msg, self._path)

    def unlink(self, missing_ok: bool = False) -> None:
        pb = self._path.encode("utf-8")
        msg, err = take_str(_ffi, _lib, _lib.py_os_remove(pb, len(pb)))
        if err != 0:
            if missing_ok and err == _errno.ENOENT:
                return
            _raise_os_error(err, msg, self._path)

    def iterdir(self) -> List["Path"]:
        pb = self._path.encode("utf-8")
        data, err = take_buf(_ffi, _lib, _lib.py_path_iterdir(pb, len(pb)))
        if err != 0:
            _raise_os_error(err, data.decode("utf-8", errors="replace"), self._path)
        names = [
            b.decode("utf-8", errors="surrogateescape") for b in _decode_byte_list(data)
        ]
        return [self / name for name in names]

    def glob(self, pattern: str) -> List["Path"]:
        if not pattern:
            raise ValueError(f"Unacceptable pattern: {pattern!r}")
        rb = self._path.encode("utf-8")
        pb = pattern.encode("utf-8")
        data, err = take_buf(_ffi, _lib, _lib.py_path_glob(rb, len(rb), pb, len(pb)))
        if err != 0:
            _raise_os_error(err, data.decode("utf-8", errors="replace"), self._path)
        rels = [
            b.decode("utf-8", errors="surrogateescape") for b in _decode_byte_list(data)
        ]
        out: List[Path] = []
        for rel in rels:
            if rel == "" or rel == ".":
                out.append(Path(self._path))
            else:
                out.append(self / rel)
        return out

    @property
    def parent(self) -> "Path":
        return Path(_path_parent_str(self._path))

    @property
    def name(self) -> str:
        if self._path == ".":
            return ""
        return _path_basename_str(self._path)

    @property
    def suffix(self) -> str:
        name = self.name
        idx = name.rfind(".")
        if idx > 0 and idx < len(name) - 1:
            return name[idx:]
        return ""

    @property
    def stem(self) -> str:
        name = self.name
        idx = name.rfind(".")
        if idx > 0 and idx < len(name) - 1:
            return name[:idx]
        return name


def _collapse_slashes(s: str) -> str:
    if "//" not in s:
        return s
    parts: List[str] = []
    prev_slash = False
    for ch in s:
        if ch == "/":
            if not prev_slash:
                parts.append(ch)
            prev_slash = True
        else:
            parts.append(ch)
            prev_slash = False
    return "".join(parts)


__all__ = ["Path"]
