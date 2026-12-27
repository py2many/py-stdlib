"""RFC 4122 UUIDs backed by Static Python (Lean 4 verified) transpiled to Rust."""

from __future__ import annotations

from typing import Any, Optional, Tuple

from ._cffi_util import load_rust_ffi, take_buf, take_str

_CDEF = """
    ByteBuf py_uuid_set_version_variant(const uint8_t* raw16, uint8_t version);
    ByteBuf py_uuid_format(const uint8_t* raw16);
    ByteBuf py_uuid4_bytes(void);
    ByteBuf py_uuid5_bytes(const uint8_t* ns16, const uint8_t* name, size_t name_len);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

RESERVED_NCS = "reserved for NCS compatibility"
RFC_4122 = "specified in RFC 4122"
RESERVED_MICROSOFT = "reserved for Microsoft compatibility"
RESERVED_FUTURE = "reserved for future definition"


class UUID:
    """Instances of the UUID class represent UUIDs as specified in RFC 4122."""

    __slots__ = ("_bytes",)

    def __init__(
        self,
        hex: Optional[str] = None,
        bytes: Optional[builtins_bytes_like] = None,
        bytes_le: Optional[builtins_bytes_like] = None,
        fields: Optional[Tuple[int, int, int, int, int, int]] = None,
        int: Optional[builtins_int] = None,
        version: Optional[builtins_int] = None,
    ) -> None:
        raw: Optional[builtins_bytes] = None
        if [hex, bytes, bytes_le, fields, int].count(None) != 4:
            raise TypeError(
                "one of the hex, bytes, bytes_le, fields, or int arguments must be given"
            )
        if hex is not None:
            cleaned = (
                hex.replace("urn:", "")
                .replace("uuid:", "")
                .strip("{}")
                .replace("-", "")
            )
            if len(cleaned) != 32:
                raise ValueError("badly formed hexadecimal UUID string")
            raw = builtins_bytes.fromhex(cleaned)
        elif bytes is not None:
            b = builtins_bytes(bytes)
            if len(b) != 16:
                raise ValueError("bytes is not a 16-char string")
            raw = b
        elif bytes_le is not None:
            b = builtins_bytes(bytes_le)
            if len(b) != 16:
                raise ValueError("bytes_le is not a 16-char string")
            raw = b[3::-1] + b[5:3:-1] + b[7:5:-1] + b[8:]
        elif fields is not None:
            if len(fields) != 6:
                raise ValueError("fields is not a 6-tuple")
            tl, tm, thv, csh, csl, node = fields
            if not (0 <= tl < 1 << 32):
                raise ValueError("field 1 out of range (need a 32-bit value)")
            if not (0 <= tm < 1 << 16):
                raise ValueError("field 2 out of range (need a 16-bit value)")
            if not (0 <= thv < 1 << 16):
                raise ValueError("field 3 out of range (need a 16-bit value)")
            if not (0 <= csh < 1 << 8):
                raise ValueError("field 4 out of range (need an 8-bit value)")
            if not (0 <= csl < 1 << 8):
                raise ValueError("field 5 out of range (need an 8-bit value)")
            if not (0 <= node < 1 << 48):
                raise ValueError("field 6 out of range (need a 48-bit value)")
            val = (
                (tl << 96) | (tm << 80) | (thv << 64) | (csh << 56) | (csl << 48) | node
            )
            raw = val.to_bytes(16, "big")
        elif int is not None:
            if not (0 <= int < 1 << 128):
                raise ValueError("int is out of range (need a 128-bit value)")
            raw = int.to_bytes(16, "big")

        assert raw is not None
        if version is not None:
            if not (1 <= version <= 5):
                raise ValueError("illegal version number")
            buf = _lib.py_uuid_set_version_variant(raw, version)
            raw, err = take_buf(_ffi, _lib, buf)
            if err != 0:
                raise RuntimeError("py_uuid_set_version_variant failed")
        self._bytes = raw

    @property
    def bytes(self) -> builtins_bytes:
        return self._bytes

    @property
    def bytes_le(self) -> builtins_bytes:
        b = self._bytes
        return b[3::-1] + b[5:3:-1] + b[7:5:-1] + b[8:]

    @property
    def int(self) -> builtins_int:
        return builtins_int.from_bytes(self._bytes, "big")

    @property
    def hex(self) -> str:
        return self._bytes.hex()

    @property
    def fields(
        self,
    ) -> Tuple[
        builtins_int,
        builtins_int,
        builtins_int,
        builtins_int,
        builtins_int,
        builtins_int,
    ]:
        v = self.int
        return (
            (v >> 96) & 0xFFFFFFFF,
            (v >> 80) & 0xFFFF,
            (v >> 64) & 0xFFFF,
            (v >> 56) & 0xFF,
            (v >> 48) & 0xFF,
            v & 0xFFFFFFFFFFFF,
        )

    @property
    def variant(self) -> str:
        b8 = self._bytes[8]
        if not (b8 & 0x80):
            return RESERVED_NCS
        if not (b8 & 0x40):
            return RFC_4122
        if not (b8 & 0x20):
            return RESERVED_MICROSOFT
        return RESERVED_FUTURE

    @property
    def version(self) -> Optional[builtins_int]:
        if self.variant == RFC_4122:
            return (self._bytes[6] >> 4) & 0x0F
        return None

    def __str__(self) -> str:
        buf = _lib.py_uuid_format(self._bytes)
        s, err = take_str(_ffi, _lib, buf)
        if err != 0:
            raise RuntimeError("py_uuid_format failed")
        return s

    def __repr__(self) -> str:
        return f"UUID('{self}')"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, UUID):
            return self._bytes == other._bytes
        return NotImplemented

    def __lt__(self, other: object) -> bool:
        if isinstance(other, UUID):
            return self._bytes < other._bytes
        return NotImplemented

    def __le__(self, other: object) -> bool:
        if isinstance(other, UUID):
            return self._bytes <= other._bytes
        return NotImplemented

    def __gt__(self, other: object) -> bool:
        if isinstance(other, UUID):
            return self._bytes > other._bytes
        return NotImplemented

    def __ge__(self, other: object) -> bool:
        if isinstance(other, UUID):
            return self._bytes >= other._bytes
        return NotImplemented

    def __hash__(self) -> builtins_int:
        return hash(self._bytes)


# Aliases so constructor parameters named `bytes` and `int` don't shadow builtins
builtins_bytes = bytes
builtins_int = int
builtins_bytes_like = Any


def uuid4() -> UUID:
    """Generate a random RFC 4122 version 4 UUID."""
    buf = _lib.py_uuid4_bytes()
    raw, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise OSError(raw.decode("utf-8", errors="replace"))
    return UUID(bytes=raw)


def uuid5(namespace: UUID, name: str | bytes) -> UUID:
    """Generate a UUID from the SHA-1 hash of a namespace UUID and a name."""
    name_bytes = name.encode("utf-8") if isinstance(name, str) else bytes(name)
    buf = _lib.py_uuid5_bytes(namespace.bytes, name_bytes, len(name_bytes))
    raw, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise RuntimeError(raw.decode("utf-8", errors="replace"))
    return UUID(bytes=raw)


NAMESPACE_DNS = UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")
NAMESPACE_URL = UUID("6ba7b811-9dad-11d1-80b4-00c04fd430c8")
NAMESPACE_OID = UUID("6ba7b812-9dad-11d1-80b4-00c04fd430c8")
NAMESPACE_X500 = UUID("6ba7b814-9dad-11d1-80b4-00c04fd430c8")

__all__ = [
    "UUID",
    "uuid4",
    "uuid5",
    "NAMESPACE_DNS",
    "NAMESPACE_URL",
    "NAMESPACE_OID",
    "NAMESPACE_X500",
    "RESERVED_NCS",
    "RFC_4122",
    "RESERVED_MICROSOFT",
    "RESERVED_FUTURE",
]
