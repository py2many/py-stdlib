"""JSON encoder and decoder backed by Static Python (Lean 4 verified) + Rust FFI."""

from __future__ import annotations

import math
import struct
from typing import Any, Callable, Dict, List, Optional, Tuple

from ._cffi_util import load_rust_ffi, take_buf

_CDEF = """
    ByteBuf py_json_escape_str(const uint8_t* ptr, size_t len);
    ByteBuf py_json_unescape_str(const uint8_t* ptr, size_t len);
    bool py_json_validate(const uint8_t* ptr, size_t len);
    ByteBuf py_json_parse_to_wire(const uint8_t* ptr, size_t len);
    ByteBuf py_json_format_from_wire(
        const uint8_t* wire_ptr,
        size_t wire_len,
        bool ensure_ascii,
        bool allow_nan,
        bool sort_keys,
        bool has_indent,
        const uint8_t* indent_ptr,
        size_t indent_len,
        const uint8_t* item_sep_ptr,
        size_t item_sep_len,
        const uint8_t* key_sep_ptr,
        size_t key_sep_len
    );
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_WIRE_NULL = 0x00
_WIRE_FALSE = 0x01
_WIRE_TRUE = 0x02
_WIRE_INT = 0x03
_WIRE_FLOAT = 0x04
_WIRE_STR = 0x05
_WIRE_ARRAY = 0x06
_WIRE_OBJECT = 0x07
_WIRE_CONST = 0x08

_CONST_NAMES = ("NaN", "Infinity", "-Infinity")
_CONST_FLOATS = (float("nan"), float("inf"), float("-inf"))

_UNPACK_U32 = struct.Struct("<I").unpack_from
_PACK_U32 = struct.Struct("<I").pack


class JSONDecodeError(ValueError):
    """Subclass of ValueError with the following additional properties:

    msg: The unformatted error message
    doc: The JSON document being parsed
    pos: The start index of doc where parsing failed
    lineno: The line corresponding to pos
    colno: The column corresponding to pos
    """

    def __init__(self, msg: str, doc: str, pos: int) -> None:
        lineno = doc.count("\n", 0, pos) + 1
        colno = pos - doc.rfind("\n", 0, pos)
        errmsg = f"{msg}: line {lineno} column {colno} (char {pos})"
        ValueError.__init__(self, errmsg)
        self.msg = msg
        self.doc = doc
        self.pos = pos
        self.lineno = lineno
        self.colno = colno

    def __reduce__(self):
        return self.__class__, (self.msg, self.doc, self.pos)


def _decode_wire(
    buf: bytes,
    parse_float: Optional[Callable[[str], Any]],
    parse_int: Optional[Callable[[str], Any]],
    parse_constant: Optional[Callable[[str], Any]],
    object_hook: Optional[Callable[[Dict[str, Any]], Any]],
    object_pairs_hook: Optional[Callable[[List[Tuple[str, Any]]], Any]],
) -> Any:
    pos = 0
    n = len(buf)

    # Iterative stack-based decoder? Recursive is fast and depth is capped at 512 in Rust.
    def read_val() -> Any:
        nonlocal pos
        if pos >= n:
            raise ValueError("truncated JSON wire buffer")
        tag = buf[pos]
        pos += 1
        if tag == _WIRE_NULL:
            return None
        if tag == _WIRE_FALSE:
            return False
        if tag == _WIRE_TRUE:
            return True
        if tag == _WIRE_INT:
            (slen,) = _UNPACK_U32(buf, pos)
            pos += 4
            lit = buf[pos : pos + slen].decode("ascii")
            pos += slen
            return parse_int(lit) if parse_int is not None else int(lit)
        if tag == _WIRE_FLOAT:
            (slen,) = _UNPACK_U32(buf, pos)
            pos += 4
            lit = buf[pos : pos + slen].decode("ascii")
            pos += slen
            return parse_float(lit) if parse_float is not None else float(lit)
        if tag == _WIRE_STR:
            (slen,) = _UNPACK_U32(buf, pos)
            pos += 4
            val = buf[pos : pos + slen].decode("utf-8", "surrogatepass")
            pos += slen
            return val
        if tag == _WIRE_CONST:
            kind = buf[pos]
            pos += 1
            if parse_constant is not None:
                return parse_constant(_CONST_NAMES[kind])
            return _CONST_FLOATS[kind]
        if tag == _WIRE_ARRAY:
            (count,) = _UNPACK_U32(buf, pos)
            pos += 4
            return [read_val() for _ in range(count)]
        if tag == _WIRE_OBJECT:
            (count,) = _UNPACK_U32(buf, pos)
            pos += 4
            if object_pairs_hook is not None:
                pairs: List[Tuple[str, Any]] = []
                for _ in range(count):
                    (klen,) = _UNPACK_U32(buf, pos)
                    pos += 4
                    k = buf[pos : pos + klen].decode("utf-8", "surrogatepass")
                    pos += klen
                    pairs.append((k, read_val()))
                return object_pairs_hook(pairs)
            d: Dict[str, Any] = {}
            for _ in range(count):
                (klen,) = _UNPACK_U32(buf, pos)
                pos += 4
                k = buf[pos : pos + klen].decode("utf-8", "surrogatepass")
                pos += klen
                d[k] = read_val()
            if object_hook is not None:
                return object_hook(d)
            return d
        raise ValueError(f"unknown JSON wire tag: {tag}")

    return read_val()


def _detect_encoding(b: bytes) -> str:
    bstartswith = b.startswith
    if bstartswith((b"\x00\x00\xfe\xff", b"\xff\xfe\x00\x00")):
        return "utf-32"
    if bstartswith((b"\xfe\xff", b"\xff\xfe")):
        return "utf-16"
    if len(b) >= 4:
        if not b[0]:
            if b[1]:
                return "utf-16-be"
            return "utf-32-be"
        if not b[1]:
            if b[2] or b[3]:
                return "utf-16-le"
            return "utf-32-le"
    elif len(b) == 2:
        if not b[0]:
            return "utf-16-be"
        if not b[1]:
            return "utf-16-le"
    return "utf-8"


def loads(
    s: Any,
    *,
    object_hook: Optional[Callable[[Dict[str, Any]], Any]] = None,
    parse_float: Optional[Callable[[str], Any]] = None,
    parse_int: Optional[Callable[[str], Any]] = None,
    parse_constant: Optional[Callable[[str], Any]] = None,
    object_pairs_hook: Optional[Callable[[List[Tuple[str, Any]]], Any]] = None,
) -> Any:
    """Deserialize ``s`` (a ``str``, ``bytes`` or ``bytearray`` instance
    containing a JSON document) to a Python object.
    """
    if isinstance(s, str):
        if s.startswith("\ufeff"):
            raise JSONDecodeError("Unexpected UTF-8 BOM (decode using utf-8-sig)", s, 0)
        doc = s
    else:
        if not isinstance(s, (bytes, bytearray)):
            raise TypeError(
                f"the JSON object must be str, bytes or bytearray, not {type(s).__name__}"
            )
        doc = bytes(s).decode(_detect_encoding(bytes(s)), "surrogatepass")

    raw = doc.encode("utf-8", "surrogatepass")
    buf = _lib.py_json_parse_to_wire(raw, len(raw))  # type: ignore[attr-defined]
    data, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        err_text = data.decode("utf-8", "replace")
        sep = err_text.find("|")
        if sep >= 0:
            byte_pos = int(err_text[:sep])
            msg = err_text[sep + 1 :]
        else:
            byte_pos = 0
            msg = err_text
        char_pos = len(raw[:byte_pos].decode("utf-8", "surrogatepass"))
        raise JSONDecodeError(msg, doc, char_pos)

    return _decode_wire(
        data,
        parse_float=parse_float,
        parse_int=parse_int,
        parse_constant=parse_constant,
        object_hook=object_hook,
        object_pairs_hook=object_pairs_hook,
    )


def _encode_wire(
    obj: Any,
    skipkeys: bool,
    check_circular: bool,
    allow_nan: bool,
    default: Optional[Callable[[Any], Any]],
) -> bytes:
    out = bytearray()
    markers: Optional[Dict[int, Any]] = {} if check_circular else None

    def write_bytes_str(s: str) -> None:
        b = s.encode("utf-8", "surrogatepass")
        out.extend(_PACK_U32(len(b)))
        out.extend(b)

    def encode_key(k: Any) -> Optional[str]:
        if isinstance(k, str):
            return str.__str__(k) if type(k) is not str else k
        if isinstance(k, bool):
            return "true" if k else "false"
        if isinstance(k, int):
            return str(int(k))
        if isinstance(k, float):
            fv = float(k)
            if math.isnan(fv):
                if not allow_nan:
                    raise ValueError("Out of range float values are not JSON compliant")
                return "NaN"
            if math.isinf(fv):
                if not allow_nan:
                    raise ValueError("Out of range float values are not JSON compliant")
                return "Infinity" if fv > 0 else "-Infinity"
            return repr(fv)
        if k is None:
            return "null"
        if skipkeys:
            return None
        raise TypeError(
            f"keys must be str, int, float, bool or None, not {type(k).__name__}"
        )

    def encode_val(o: Any) -> None:
        if o is None:
            out.append(_WIRE_NULL)
            return
        if isinstance(o, bool):
            out.append(_WIRE_TRUE if o else _WIRE_FALSE)
            return
        if isinstance(o, int):
            lit = str(int(o)).encode("ascii")
            out.append(_WIRE_INT)
            out.extend(_PACK_U32(len(lit)))
            out.extend(lit)
            return
        if isinstance(o, float):
            fv = float(o)
            if math.isnan(fv):
                if not allow_nan:
                    raise ValueError("Out of range float values are not JSON compliant")
                out.append(_WIRE_CONST)
                out.append(0)
                return
            if math.isinf(fv):
                if not allow_nan:
                    raise ValueError("Out of range float values are not JSON compliant")
                out.append(_WIRE_CONST)
                out.append(1 if fv > 0 else 2)
                return
            lit = repr(fv).encode("ascii")
            out.append(_WIRE_FLOAT)
            out.extend(_PACK_U32(len(lit)))
            out.extend(lit)
            return
        if isinstance(o, str):
            s = str.__str__(o) if type(o) is not str else o
            out.append(_WIRE_STR)
            write_bytes_str(s)
            return
        if isinstance(o, (list, tuple)):
            if not o:
                out.append(_WIRE_ARRAY)
                out.extend(_PACK_U32(0))
                return
            mid = id(o)
            if markers is not None:
                if mid in markers:
                    raise ValueError("Circular reference detected")
                markers[mid] = o
            try:
                out.append(_WIRE_ARRAY)
                out.extend(_PACK_U32(len(o)))
                for item in o:
                    encode_val(item)
            finally:
                if markers is not None:
                    del markers[mid]
            return
        if isinstance(o, dict):
            if not o:
                out.append(_WIRE_OBJECT)
                out.extend(_PACK_U32(0))
                return
            mid = id(o)
            if markers is not None:
                if mid in markers:
                    raise ValueError("Circular reference detected")
                markers[mid] = o
            try:
                out.append(_WIRE_OBJECT)
                count_pos = len(out)
                out.extend(_PACK_U32(0))
                count = 0
                for k, v in o.items():
                    ks = encode_key(k)
                    if ks is None:
                        continue
                    write_bytes_str(ks)
                    encode_val(v)
                    count += 1
                out[count_pos : count_pos + 4] = _PACK_U32(count)
            finally:
                if markers is not None:
                    del markers[mid]
            return
        if default is not None:
            mid = id(o)
            if markers is not None:
                if mid in markers:
                    raise ValueError("Circular reference detected")
                markers[mid] = o
            try:
                converted = default(o)
                encode_val(converted)
            finally:
                if markers is not None:
                    del markers[mid]
            return
        raise TypeError(f"Object of type {type(o).__name__} is not JSON serializable")

    encode_val(obj)
    return bytes(out)


def dumps(
    obj: Any,
    *,
    skipkeys: bool = False,
    ensure_ascii: bool = True,
    check_circular: bool = True,
    allow_nan: bool = True,
    indent: Any = None,
    separators: Optional[Tuple[str, str]] = None,
    default: Optional[Callable[[Any], Any]] = None,
    sort_keys: bool = False,
) -> str:
    """Serialize ``obj`` to a JSON formatted ``str``."""
    if separators is None:
        item_sep, key_sep = (", ", ": ") if indent is None else (",", ": ")
    else:
        item_sep, key_sep = separators

    if indent is None:
        has_indent = False
        indent_bytes = b""
    elif isinstance(indent, bool):
        has_indent = True
        indent_bytes = b" " if indent else b""
    elif isinstance(indent, int):
        has_indent = True
        indent_bytes = b" " * max(indent, 0)
    elif isinstance(indent, str):
        has_indent = True
        indent_bytes = indent.encode("utf-8", "surrogatepass")
    else:
        raise TypeError(
            f"indent must be None, int, or str, not {type(indent).__name__}"
        )

    item_sep_bytes = item_sep.encode("utf-8", "surrogatepass")
    key_sep_bytes = key_sep.encode("utf-8", "surrogatepass")

    wire = _encode_wire(
        obj,
        skipkeys=skipkeys,
        check_circular=check_circular,
        allow_nan=allow_nan,
        default=default,
    )
    buf = _lib.py_json_format_from_wire(  # type: ignore[attr-defined]
        wire,
        len(wire),
        bool(ensure_ascii),
        bool(allow_nan),
        bool(sort_keys),
        has_indent,
        indent_bytes,
        len(indent_bytes),
        item_sep_bytes,
        len(item_sep_bytes),
        key_sep_bytes,
        len(key_sep_bytes),
    )
    data, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise ValueError(data.decode("utf-8", "replace"))
    return data.decode("utf-8", "surrogatepass")


def load(fp: Any, **kw: Any) -> Any:
    """Deserialize ``fp`` (a ``.read()``-supporting text/binary file) to Python."""
    return loads(fp.read(), **kw)


def dump(obj: Any, fp: Any, **kw: Any) -> None:
    """Serialize ``obj`` as a JSON formatted stream to ``fp``."""
    fp.write(dumps(obj, **kw))


__all__ = ["JSONDecodeError", "loads", "dumps", "load", "dump"]
