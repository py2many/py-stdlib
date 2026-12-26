"""SHA-256 hashing backed by Static Python (Lean 4 verified) transpiled to Rust."""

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
"""

_ffi, _lib = load_rust_ffi(_CDEF)


def _as_bytes(data) -> bytes:
    if isinstance(data, bytes):
        return data
    if isinstance(data, (bytearray, memoryview)):
        return bytes(data)
    raise TypeError(
        f"Strings must be encoded before hashing (expected bytes-like object, got {type(data).__name__})"
    )


class _Sha256Hash:
    """Streaming FIPS 180-4 SHA-256 hash object."""

    __slots__ = ("_ctx", "_free", "name", "digest_size", "block_size")

    def __init__(self, ctx=None) -> None:
        self._free = _lib.py_sha256_free
        self._ctx = _lib.py_sha256_new() if ctx is None else ctx
        self.name = "sha256"
        self.digest_size = 32
        self.block_size = 64

    def __del__(self) -> None:
        ctx = getattr(self, "_ctx", None)
        free = getattr(self, "_free", None)
        if ctx is not None and ctx != _ffi.NULL and free is not None:
            self._ctx = _ffi.NULL
            free(ctx)

    def update(self, data: Any) -> None:
        raw = _as_bytes(data)
        if raw:
            _lib.py_sha256_update(self._ctx, raw, len(raw))

    def digest(self) -> bytes:
        out = _ffi.new("uint8_t[32]")
        rc = _lib.py_sha256_digest(self._ctx, out)
        if rc != 0:
            raise RuntimeError("py_sha256_digest failed")
        return bytes(_ffi.buffer(out, 32))

    def hexdigest(self) -> str:
        buf = _lib.py_sha256_hexdigest(self._ctx)
        s, err = take_str(_ffi, _lib, buf)
        if err != 0:
            raise RuntimeError(f"py_sha256_hexdigest failed: {s}")
        return s

    def copy(self) -> "_Sha256Hash":
        cloned = _lib.py_sha256_copy(self._ctx)
        if cloned == _ffi.NULL:
            raise RuntimeError("py_sha256_copy failed")
        return _Sha256Hash(cloned)

    def __repr__(self) -> str:
        return f"<sha256 _hashlib.HASH object @ {id(self):#x}>"


def sha256(data: Any = b"") -> _Sha256Hash:
    """Return a new SHA-256 hash object; optionally initialized with bytes-like data."""
    h = _Sha256Hash()
    if data:
        h.update(data)
    return h


algorithms_guaranteed = frozenset({"sha256"})
algorithms_available = frozenset({"sha256"})

__all__ = ["sha256", "algorithms_guaranteed", "algorithms_available"]
