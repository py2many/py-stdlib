"""Temporary files and directories backed by atomic Rust `O_CREAT|O_EXCL` FFI."""

from __future__ import annotations

import os as _os
import shutil as _shutil
from typing import Any, Optional, Tuple, Union

from ._cffi_util import load_rust_ffi, take_str

_CDEF = """
    ByteBuf py_tempfile_gettempdir(void);
    ByteBuf py_tempfile_mkstemp(
        const uint8_t* dir_ptr,
        size_t dir_len,
        const uint8_t* prefix_ptr,
        size_t prefix_len,
        const uint8_t* suffix_ptr,
        size_t suffix_len,
        int* fd_out
    );
    ByteBuf py_tempfile_mkdtemp(
        const uint8_t* dir_ptr,
        size_t dir_len,
        const uint8_t* prefix_ptr,
        size_t prefix_len,
        const uint8_t* suffix_ptr,
        size_t suffix_len
    );
"""

_ffi, _lib = load_rust_ffi(_CDEF)

tempdir: Optional[str] = None
PathLike = Union[str, _os.PathLike]


def _opt_bytes(val: Optional[Union[str, bytes, _os.PathLike]]) -> bytes:
    if val is None:
        return b""
    s = _os.fspath(val)
    return s if isinstance(s, bytes) else s.encode("utf-8")


def gettempdir() -> str:
    """Return the default directory to use for temporary files."""
    if tempdir is not None:
        return tempdir
    val, err = take_str(_ffi, _lib, _lib.py_tempfile_gettempdir())
    if err != 0 or not val:
        return "/tmp"
    return val


def mkstemp(
    suffix: Optional[str] = None,
    prefix: Optional[str] = None,
    dir: Optional[PathLike] = None,
    text: bool = False,
) -> Tuple[int, str]:
    """Create and return a unique temporary file atomically (`O_CREAT|O_EXCL`, 0o600)."""
    dir_b = _opt_bytes(dir) if dir is not None else gettempdir().encode("utf-8")
    pref_b = _opt_bytes(prefix if prefix is not None else "tmp")
    suf_b = _opt_bytes(suffix if suffix is not None else "")
    fd_out = _ffi.new("int[1]")
    path_str, err = take_str(
        _ffi,
        _lib,
        _lib.py_tempfile_mkstemp(
            dir_b, len(dir_b), pref_b, len(pref_b), suf_b, len(suf_b), fd_out
        ),
    )
    if err != 0:
        raise OSError(err, path_str)
    return int(fd_out[0]), path_str


def mkdtemp(
    suffix: Optional[str] = None,
    prefix: Optional[str] = None,
    dir: Optional[PathLike] = None,
) -> str:
    """Create and return a unique temporary directory (mode 0o700)."""
    dir_b = _opt_bytes(dir) if dir is not None else gettempdir().encode("utf-8")
    pref_b = _opt_bytes(prefix if prefix is not None else "tmp")
    suf_b = _opt_bytes(suffix if suffix is not None else "")
    path_str, err = take_str(
        _ffi,
        _lib,
        _lib.py_tempfile_mkdtemp(
            dir_b, len(dir_b), pref_b, len(pref_b), suf_b, len(suf_b)
        ),
    )
    if err != 0:
        raise OSError(err, path_str)
    return path_str


class _TemporaryFileWrapper:
    """Wrapper around an open temporary file that removes it on close when `delete=True`."""

    def __init__(self, file: Any, name: str, delete: bool = True) -> None:
        self.file = file
        self.name = name
        self.delete = delete
        self._closed = False

    def __getattr__(self, name: str) -> Any:
        return getattr(self.file, name)

    @property
    def closed(self) -> bool:
        return self._closed or self.file.closed

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            try:
                self.file.close()
            finally:
                if self.delete:
                    try:
                        _os.unlink(self.name)
                    except OSError:
                        pass

    def __enter__(self) -> "_TemporaryFileWrapper":
        self.file.__enter__()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        try:
            self.file.__exit__(exc_type, exc_val, exc_tb)
        finally:
            self.close()

    def __iter__(self):
        return iter(self.file)

    def __del__(self) -> None:
        try:
            self.close()
        except Exception:
            pass


def NamedTemporaryFile(
    mode: str = "w+b",
    buffering: int = -1,
    encoding: Optional[str] = None,
    newline: Optional[str] = None,
    suffix: Optional[str] = None,
    prefix: Optional[str] = None,
    dir: Optional[PathLike] = None,
    delete: bool = True,
) -> _TemporaryFileWrapper:
    """Create and return a temporary file with a visible name in the filesystem."""
    fd, name = mkstemp(suffix=suffix, prefix=prefix, dir=dir)
    try:
        if "b" in mode:
            f = _os.fdopen(fd, mode, buffering=buffering)
        else:
            f = _os.fdopen(
                fd, mode, buffering=buffering, encoding=encoding, newline=newline
            )
    except Exception:
        _os.close(fd)
        try:
            _os.unlink(name)
        except OSError:
            pass
        raise
    return _TemporaryFileWrapper(f, name, delete=delete)


class TemporaryDirectory:
    """Create and return a temporary directory cleaned up on exit."""

    def __init__(
        self,
        suffix: Optional[str] = None,
        prefix: Optional[str] = None,
        dir: Optional[PathLike] = None,
        ignore_cleanup_errors: bool = False,
    ) -> None:
        self.name = mkdtemp(suffix=suffix, prefix=prefix, dir=dir)
        self._ignore_cleanup_errors = ignore_cleanup_errors
        self._closed = False

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} {self.name!r}>"

    def __enter__(self) -> str:
        return self.name

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.cleanup()

    def cleanup(self) -> None:
        if not self._closed:
            self._closed = True
            if _os.path.exists(self.name):
                _shutil.rmtree(self.name, ignore_errors=self._ignore_cleanup_errors)

    def __del__(self) -> None:
        try:
            self.cleanup()
        except Exception:
            pass


class SpooledTemporaryFile:
    """Temporary file that rolls over from memory to disk once max_size is exceeded."""

    def __init__(
        self,
        max_size: int = 0,
        mode: str = "w+b",
        buffering: int = -1,
        encoding: Optional[str] = None,
        newline: Optional[str] = None,
        suffix: Optional[str] = None,
        prefix: Optional[str] = None,
        dir: Optional[PathLike] = None,
    ) -> None:
        from .io import BytesIO, StringIO

        self._max_size = max_size
        self._mode = mode
        self._buffering = buffering
        self._encoding = encoding
        self._newline = newline
        self._suffix = suffix
        self._prefix = prefix
        self._dir = dir
        self._rolled = False
        self._file: Any = BytesIO() if "b" in mode else StringIO()

    def _check(self) -> None:
        if self._rolled:
            return
        if self._max_size > 0:
            pos = self._file.tell()
            self._file.seek(0, 2)
            size = self._file.tell()
            self._file.seek(pos)
            if size > self._max_size:
                self.rollover()

    def rollover(self) -> None:
        if self._rolled:
            return
        old = self._file
        pos = old.tell()
        data = old.getvalue()
        new_file = NamedTemporaryFile(
            mode=self._mode,
            buffering=self._buffering,
            encoding=self._encoding,
            newline=self._newline,
            suffix=self._suffix,
            prefix=self._prefix,
            dir=self._dir,
            delete=True,
        )
        new_file.write(data)
        new_file.seek(pos)
        self._file = new_file
        self._rolled = True
        old.close()

    def write(self, s: Any) -> int:
        rv = self._file.write(s)
        self._check()
        return rv

    def writelines(self, iterable: Any) -> None:
        self._file.writelines(iterable)
        self._check()

    def __getattr__(self, name: str) -> Any:
        return getattr(self._file, name)

    def __enter__(self) -> "SpooledTemporaryFile":
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self._file.close()

    def close(self) -> None:
        self._file.close()


__all__ = [
    "NamedTemporaryFile",
    "TemporaryDirectory",
    "SpooledTemporaryFile",
    "mkstemp",
    "mkdtemp",
    "gettempdir",
    "tempdir",
]
