"""Cryptographic hashing backed by Static Python (Lean 4 verified) transpiled to Rust."""

from __future__ import annotations

from typing import Any

from ._cffi_util import load_rust_ffi, take_str

_CDEF = """
    typedef struct PySha256 PySha256;
    PySha256* py_sha256_new(void);
    void py_sha256_free(PySha256* ctx);
    PySha256* py_sha256_copy(const PySha256* ctx);
    void py_sha256_update(PySha256* ctx, const uint8_t* data, size_t len);
    int py_sha256_digest(const PySha256* ctx, uint8_t* out);
    ByteBuf py_sha256_hexdigest(const PySha256* ctx);
    int py_sha256_oneshot_digest(const uint8_t* data, size_t len, uint8_t* out);
    ByteBuf py_sha256_oneshot_hexdigest(const uint8_t* data, size_t len);

    typedef struct PyMd5 PyMd5;
    PyMd5* py_md5_new(void);
    void py_md5_free(PyMd5* ctx);
    PyMd5* py_md5_copy(const PyMd5* ctx);
    void py_md5_update(PyMd5* ctx, const uint8_t* data, size_t len);
    int py_md5_digest(const PyMd5* ctx, uint8_t* out);
    ByteBuf py_md5_hexdigest(const PyMd5* ctx);

    typedef struct PySha1 PySha1;
    PySha1* py_sha1_new(void);
    void py_sha1_free(PySha1* ctx);
    PySha1* py_sha1_copy(const PySha1* ctx);
    void py_sha1_update(PySha1* ctx, const uint8_t* data, size_t len);
    int py_sha1_digest(const PySha1* ctx, uint8_t* out);
    ByteBuf py_sha1_hexdigest(const PySha1* ctx);

    typedef struct PySha512 PySha512;
    PySha512* py_sha512_new(void);
    void py_sha512_free(PySha512* ctx);
    PySha512* py_sha512_copy(const PySha512* ctx);
    void py_sha512_update(PySha512* ctx, const uint8_t* data, size_t len);
    int py_sha512_digest(const PySha512* ctx, uint8_t* out);
    ByteBuf py_sha512_hexdigest(const PySha512* ctx);
"""

_ffi, _lib = load_rust_ffi(_CDEF)


def _as_bytes(data: Any) -> bytes:
    if isinstance(data, bytes):
        return data
    if isinstance(data, (bytearray, memoryview)):
        return bytes(data)
    raise TypeError(
        f"Strings must be encoded before hashing (expected bytes-like object, got {type(data).__name__})"
    )


class _RustHash:
    """Generic streaming hash object backed by Rust FFI."""

    __slots__ = (
        "_ctx",
        "_free",
        "_copy_fn",
        "_update_fn",
        "_digest_fn",
        "_hexdigest_fn",
        "name",
        "digest_size",
        "block_size",
    )

    def __init__(
        self,
        name: str,
        digest_size: int,
        block_size: int,
        new_fn: Any,
        free_fn: Any,
        copy_fn: Any,
        update_fn: Any,
        digest_fn: Any,
        hexdigest_fn: Any,
        ctx: Any = None,
    ) -> None:
        self.name = name
        self.digest_size = digest_size
        self.block_size = block_size
        self._free = free_fn
        self._copy_fn = copy_fn
        self._update_fn = update_fn
        self._digest_fn = digest_fn
        self._hexdigest_fn = hexdigest_fn
        self._ctx = new_fn() if ctx is None else ctx

    def __del__(self) -> None:
        ctx = getattr(self, "_ctx", None)
        free = getattr(self, "_free", None)
        if ctx is not None and ctx != _ffi.NULL and free is not None:
            self._ctx = _ffi.NULL
            free(ctx)

    def update(self, data: Any) -> None:
        raw = _as_bytes(data)
        if raw:
            self._update_fn(self._ctx, raw, len(raw))

    def digest(self) -> bytes:
        out = _ffi.new(f"uint8_t[{self.digest_size}]")
        rc = self._digest_fn(self._ctx, out)
        if rc != 0:
            raise RuntimeError(f"py_{self.name}_digest failed")
        return bytes(_ffi.buffer(out, self.digest_size))

    def hexdigest(self) -> str:
        buf = self._hexdigest_fn(self._ctx)
        s, err = take_str(_ffi, _lib, buf)
        if err != 0:
            raise RuntimeError(f"py_{self.name}_hexdigest failed: {s}")
        return s

    def copy(self) -> "_RustHash":
        cloned = self._copy_fn(self._ctx)
        if cloned == _ffi.NULL:
            raise RuntimeError(f"py_{self.name}_copy failed")
        return _RustHash(
            self.name,
            self.digest_size,
            self.block_size,
            lambda: cloned,
            self._free,
            self._copy_fn,
            self._update_fn,
            self._digest_fn,
            self._hexdigest_fn,
            ctx=cloned,
        )

    def __repr__(self) -> str:
        return f"<{self.name} _hashlib.HASH object @ {id(self):#x}>"


class _Sha256Hash(_RustHash):
    """Streaming FIPS 180-4 SHA-256 hash object."""

    __slots__ = ()

    def __init__(self, ctx: Any = None) -> None:
        super().__init__(
            "sha256",
            32,
            64,
            _lib.py_sha256_new,
            _lib.py_sha256_free,
            _lib.py_sha256_copy,
            _lib.py_sha256_update,
            _lib.py_sha256_digest,
            _lib.py_sha256_hexdigest,
            ctx=ctx,
        )


def sha256(data: Any = b"") -> _Sha256Hash:
    """Return a new SHA-256 hash object; optionally initialized with bytes-like data."""
    h = _Sha256Hash()
    if data:
        h.update(data)
    return h


def md5(data: Any = b"") -> _RustHash:
    """Return a new MD5 hash object; optionally initialized with bytes-like data."""
    h = _RustHash(
        "md5",
        16,
        64,
        _lib.py_md5_new,
        _lib.py_md5_free,
        _lib.py_md5_copy,
        _lib.py_md5_update,
        _lib.py_md5_digest,
        _lib.py_md5_hexdigest,
    )
    if data:
        h.update(data)
    return h


def sha1(data: Any = b"") -> _RustHash:
    """Return a new SHA-1 hash object; optionally initialized with bytes-like data."""
    h = _RustHash(
        "sha1",
        20,
        64,
        _lib.py_sha1_new,
        _lib.py_sha1_free,
        _lib.py_sha1_copy,
        _lib.py_sha1_update,
        _lib.py_sha1_digest,
        _lib.py_sha1_hexdigest,
    )
    if data:
        h.update(data)
    return h


def sha512(data: Any = b"") -> _RustHash:
    """Return a new SHA-512 hash object; optionally initialized with bytes-like data."""
    h = _RustHash(
        "sha512",
        64,
        128,
        _lib.py_sha512_new,
        _lib.py_sha512_free,
        _lib.py_sha512_copy,
        _lib.py_sha512_update,
        _lib.py_sha512_digest,
        _lib.py_sha512_hexdigest,
    )
    if data:
        h.update(data)
    return h


_CONSTRUCTORS = {
    "md5": md5,
    "sha1": sha1,
    "sha256": sha256,
    "sha512": sha512,
}


def new(name: str, data: Any = b"") -> _RustHash:
    """Return a new hash object by algorithm name."""
    key = name.lower()
    ctor = _CONSTRUCTORS.get(key)
    if ctor is None:
        raise ValueError(f"unsupported hash type {name}")
    return ctor(data)


algorithms_guaranteed = frozenset({"md5", "sha1", "sha256", "sha512"})
algorithms_available = frozenset({"md5", "sha1", "sha256", "sha512"})

__all__ = [
    "md5",
    "sha1",
    "sha256",
    "sha512",
    "new",
    "algorithms_guaranteed",
    "algorithms_available",
]
