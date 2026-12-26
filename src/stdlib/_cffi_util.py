import os
import sys
from pathlib import Path
from typing import Any, Tuple

import cffi

COMMON_CDEF = """
    typedef struct {
        uint8_t* ptr;
        size_t len;
        size_t cap;
        int err;
    } ByteBuf;

    void py_stdlib_free_str(char* ptr);
    void py_stdlib_free_buf(ByteBuf buf);
    int32_t py_stdlib_abi_version(void);
"""


def _lib_filename(lib_name: str) -> str:
    if sys.platform == "linux":
        lib_ext = ".so"
    elif sys.platform == "darwin":
        lib_ext = ".dylib"
    elif sys.platform == "win32":
        lib_ext = ".dll"
    else:
        raise OSError(f"Unsupported platform: {sys.platform}")
    return (
        f"lib{lib_name}{lib_ext}" if sys.platform != "win32" else f"{lib_name}{lib_ext}"
    )


def find_rust_library(lib_name: str = "py_stdlib") -> Path:
    """Locate the compiled Rust cdylib (`libpy_stdlib.so`).

    Checks `PY_STDLIB_LIB` env override first (used by isolated FFI slice tests),
    then development Cargo output paths, then installed site-packages `lib/`.
    """
    override = os.environ.get("PY_STDLIB_LIB")
    if override:
        p = Path(override)
        if p.exists():
            return p

    fname = _lib_filename(lib_name)
    here = Path(__file__).resolve()
    repo_root = here.parent.parent.parent
    candidates = [
        repo_root / "rust" / "target" / "release" / fname,
        repo_root / "rust" / "target" / "debug" / fname,
        Path.cwd() / "rust" / "target" / "release" / fname,
        Path.cwd() / "rust" / "target" / "debug" / fname,
        here.parent.parent / "lib" / fname,
        here.parent / "lib" / fname,
    ]
    for cand in candidates:
        if cand.exists():
            return cand

    searched = ", ".join(str(c) for c in candidates)
    raise OSError(
        f"Could not locate Rust shared library '{fname}'. Searched: {searched}"
    )


def load_library(lib_name: str, interface: str = ""):
    """Load a shared library by base name via cffi."""
    fname = _lib_filename(lib_name)
    ffi = cffi.FFI()
    if interface:
        ffi.cdef(interface)
    here = Path(__file__).resolve()
    candidates = [
        here.parent.parent / "lib" / fname,
        here.parent.parent.parent / "rust" / "target" / "release" / fname,
        here.parent.parent.parent / "rust" / "target" / "debug" / fname,
    ]
    # Also check .venv site-packages/lib for legacy regex_wrapper.so if present
    venv_lib = here.parent.parent.parent / ".venv" / "lib"
    if venv_lib.exists():
        for p in venv_lib.glob(f"python*/site-packages/lib/{fname}"):
            candidates.append(p)
    for cand in candidates:
        if cand.exists():
            return ffi.dlopen(str(cand))
    return ffi.dlopen(str(candidates[0]))


def load_rust_ffi(extra_cdef: str = "") -> Tuple[cffi.FFI, Any]:
    """Load the Rust `py_stdlib` cdylib with `COMMON_CDEF` + `extra_cdef`."""
    ffi = cffi.FFI()
    ffi.cdef(COMMON_CDEF)
    if extra_cdef:
        ffi.cdef(extra_cdef)
    lib_path = find_rust_library("py_stdlib")
    lib = ffi.dlopen(str(lib_path))
    return ffi, lib


def take_buf(ffi: cffi.FFI, lib: Any, buf: Any) -> Tuple[bytes, int]:
    """Copy bytes out of a Rust `ByteBuf` and immediately free it."""
    try:
        err = int(buf.err)
        if buf.ptr == ffi.NULL or buf.len == 0:
            return b"", err
        data = bytes(ffi.buffer(buf.ptr, buf.len))
        return data, err
    finally:
        lib.py_stdlib_free_buf(buf)  # type: ignore[attr-defined]


def take_str(ffi: cffi.FFI, lib: Any, buf: Any) -> Tuple[str, int]:
    """Decode UTF-8 string out of a Rust `ByteBuf` and immediately free it."""
    data, err = take_buf(ffi, lib, buf)
    return data.decode("utf-8"), err
