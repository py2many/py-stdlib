import struct

from stdlib._cffi_util import load_rust_ffi, take_buf, take_str

_CDEF = """
    int32_t py_re_compile(const uint8_t* pat_ptr, size_t pat_len);
    void py_re_free(int32_t id);
    int32_t py_re_match(int32_t id, const uint8_t* text_ptr, size_t text_len);
    int32_t py_re_fullmatch(int32_t id, const uint8_t* text_ptr, size_t text_len);
    ByteBuf py_re_search(int32_t id, const uint8_t* text_ptr, size_t text_len);
    ByteBuf py_re_findall(int32_t id, const uint8_t* text_ptr, size_t text_len);
    ByteBuf py_re_sub(
        int32_t id,
        const uint8_t* repl_ptr,
        size_t repl_len,
        const uint8_t* text_ptr,
        size_t text_len
    );
    int32_t py_re_match_oneshot(
        const uint8_t* pat_ptr,
        size_t pat_len,
        const uint8_t* text_ptr,
        size_t text_len
    );
"""

_ffi, _lib = load_rust_ffi(_CDEF)

__all__ = [
    "CompiledRegex",
    "compile",
    "match",
    "fullmatch",
    "search",
    "findall",
    "sub",
]


def _ptr_len(data: bytes):
    if not data:
        return _ffi.NULL, 0
    return data, len(data)


def _decode_findall(raw: bytes) -> list[str]:
    if len(raw) < 4:
        return []
    (count,) = struct.unpack_from("<I", raw, 0)
    pos = 4
    matches: list[str] = []
    for _ in range(count):
        if pos + 4 > len(raw):
            break
        (mlen,) = struct.unpack_from("<I", raw, pos)
        pos += 4
        end = pos + mlen
        if end > len(raw):
            break
        matches.append(raw[pos:end].decode("utf-8"))
        pos = end
    return matches


class CompiledRegex:
    def __init__(self, pattern: str):
        self.id = -1
        self.pattern = pattern
        pat_bytes = pattern.encode("utf-8")
        p_ptr, p_len = _ptr_len(pat_bytes)
        rid = int(_lib.py_re_compile(p_ptr, p_len))  # type: ignore[attr-defined]
        if rid < 0:
            raise ValueError("Invalid regex pattern")
        self.id = rid

    def __del__(self):
        rid = getattr(self, "id", -1)
        lib = globals().get("_lib")
        if rid >= 0 and lib is not None:
            lib.py_re_free(rid)  # type: ignore[attr-defined]
            self.id = -1

    def match(self, text: str) -> bool:
        t_bytes = text.encode("utf-8")
        t_ptr, t_len = _ptr_len(t_bytes)
        return bool(_lib.py_re_match(self.id, t_ptr, t_len))  # type: ignore[attr-defined]

    def fullmatch(self, text: str) -> bool:
        t_bytes = text.encode("utf-8")
        t_ptr, t_len = _ptr_len(t_bytes)
        return bool(_lib.py_re_fullmatch(self.id, t_ptr, t_len))  # type: ignore[attr-defined]

    def search(self, text: str) -> str | None:
        t_bytes = text.encode("utf-8")
        t_ptr, t_len = _ptr_len(t_bytes)
        buf = _lib.py_re_search(self.id, t_ptr, t_len)  # type: ignore[attr-defined]
        data, err = take_str(_ffi, _lib, buf)
        if err != 0:
            return None
        return data

    def findall(self, text: str) -> list[str]:
        t_bytes = text.encode("utf-8")
        t_ptr, t_len = _ptr_len(t_bytes)
        buf = _lib.py_re_findall(self.id, t_ptr, t_len)  # type: ignore[attr-defined]
        raw, err = take_buf(_ffi, _lib, buf)
        if err != 0:
            return []
        return _decode_findall(raw)

    def sub(self, replacement: str, text: str) -> str:
        r_bytes = replacement.encode("utf-8")
        t_bytes = text.encode("utf-8")
        r_ptr, r_len = _ptr_len(r_bytes)
        t_ptr, t_len = _ptr_len(t_bytes)
        buf = _lib.py_re_sub(self.id, r_ptr, r_len, t_ptr, t_len)  # type: ignore[attr-defined]
        data, err = take_str(_ffi, _lib, buf)
        if err != 0:
            return text
        return data


def compile(pattern: str) -> CompiledRegex:
    return CompiledRegex(pattern)


def match(pattern: str, text: str) -> bool:
    p_bytes = pattern.encode("utf-8")
    t_bytes = text.encode("utf-8")
    p_ptr, p_len = _ptr_len(p_bytes)
    t_ptr, t_len = _ptr_len(t_bytes)
    return bool(_lib.py_re_match_oneshot(p_ptr, p_len, t_ptr, t_len))  # type: ignore[attr-defined]


def fullmatch(pattern: str, text: str) -> bool:
    return CompiledRegex(pattern).fullmatch(text)


def search(pattern: str, text: str) -> str | None:
    return CompiledRegex(pattern).search(text)


def findall(pattern: str, text: str) -> list[str]:
    return CompiledRegex(pattern).findall(text)


def sub(pattern: str, replacement: str, text: str) -> str:
    return CompiledRegex(pattern).sub(replacement, text)
