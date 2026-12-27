"""A collection of string constants, Template, and capwords backed by Rust FFI."""

from __future__ import annotations

import re as _re
from collections import ChainMap as _ChainMap
from typing import Any, ClassVar, Mapping, Optional, cast

from ._cffi_util import load_rust_ffi, take_str

__all__ = [
    "ascii_letters",
    "ascii_lowercase",
    "ascii_uppercase",
    "capwords",
    "digits",
    "hexdigits",
    "octdigits",
    "printable",
    "punctuation",
    "whitespace",
    "Template",
]

whitespace = " \t\n\r\v\f"
ascii_lowercase = "abcdefghijklmnopqrstuvwxyz"
ascii_uppercase = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ascii_letters = ascii_lowercase + ascii_uppercase
digits = "0123456789"
hexdigits = digits + "abcdef" + "ABCDEF"
octdigits = "01234567"
punctuation = r"""!"#$%&'()*+,-./:;<=>?@[\]^_`{|}~"""
printable = digits + ascii_letters + punctuation + whitespace

_CDEF = """
    ByteBuf py_string_capwords(const uint8_t* s, size_t s_len);
    int32_t py_is_ascii_ident_start(uint8_t b);
    int32_t py_is_ascii_ident_cont(uint8_t b);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_SENTINEL_DICT: dict[str, Any] = {}


def capwords(s: str, sep: Optional[str] = None) -> str:
    """Split the argument into words using split, capitalize each word, and join."""
    if sep is None and s.isascii():
        raw = s.encode("ascii")
        buf = _lib.py_string_capwords(raw, len(raw))
        out, err = take_str(_ffi, _lib, buf)
        if err == 0:
            return out
    return (sep or " ").join(x.capitalize() for x in s.split(sep))


_TEMPLATE_PATTERN_TMPL: str = r"""
    %(delim)s(?:
      (?P<escaped>%(delim)s)  |   # Escape sequence of two delimiters
      (?P<named>%(id)s)       |   # delimiter and a Python identifier
      {(?P<braced>%(bid)s)}   |   # delimiter and a braced identifier
      (?P<invalid>)               # Other ill-formed delimiter exprs
    )
    """


class _TemplateMetaclass(type):
    pattern: Any = _TEMPLATE_PATTERN_TMPL

    def __init__(cls, name, bases, dct):
        super().__init__(name, bases, dct)
        cls_any: Any = cls
        if "pattern" in dct:
            pattern = cls_any.pattern
        else:
            pattern = _TEMPLATE_PATTERN_TMPL % {
                "delim": _re.escape(cls_any.delimiter),
                "id": cls_any.idpattern,
                "bid": cls_any.braceidpattern or cls_any.idpattern,
            }
        cls_any.pattern = _re.compile(pattern, cls_any.flags | _re.VERBOSE)


class Template(metaclass=_TemplateMetaclass):
    """A string class for supporting $-substitutions."""

    pattern: ClassVar[_re.Pattern[str]]
    delimiter = "$"
    # r'[a-z]' matches to non-ASCII letters when used with IGNORECASE unless (?a:)
    idpattern = r"(?a:[_a-z][_a-z0-9]*)"
    braceidpattern = None
    flags = _re.IGNORECASE

    def __init__(self, template: str) -> None:
        self.template = template

    def _is_default_syntax(self) -> bool:
        cls = type(self)
        return (
            cls.delimiter == "$"
            and cls.idpattern == r"(?a:[_a-z][_a-z0-9]*)"
            and cls.braceidpattern is None
            and cls.flags == _re.IGNORECASE
            and cls.pattern is Template.pattern
        )

    def _invalid_at(self, pos: int) -> None:
        lines = self.template[:pos].splitlines(True)
        if not lines:
            colno = 1
            lineno = 1
        else:
            colno = pos - len("".join(lines[:-1]))
            lineno = len(lines)
        raise ValueError(
            "Invalid placeholder in string: line %d, col %d" % (lineno, colno)
        )

    def _invalid(self, mo: _re.Match[str]) -> None:
        i = mo.start("invalid")
        lines = self.template[:i].splitlines(True)
        if not lines:
            colno = 1
            lineno = 1
        else:
            colno = i - len("".join(lines[:-1]))
            lineno = len(lines)
        raise ValueError(
            "Invalid placeholder in string: line %d, col %d" % (lineno, colno)
        )

    def _subst_fast(self, mapping: Mapping[str, Any], safe: bool) -> str:
        s = self.template
        n = len(s)
        if "$" not in s:
            return s
        out: list[str] = []
        i = 0
        start_fn = _lib.py_is_ascii_ident_start
        cont_fn = _lib.py_is_ascii_ident_cont
        while i < n:
            dollar = s.find("$", i)
            if dollar == -1:
                out.append(s[i:])
                break
            if dollar > i:
                out.append(s[i:dollar])
            if dollar + 1 >= n:
                if safe:
                    out.append("$")
                    break
                self._invalid_at(dollar)
            nxt = s[dollar + 1]
            if nxt == "$":
                out.append("$")
                i = dollar + 2
                continue
            code = ord(nxt)
            if code < 128 and start_fn(code):
                j = dollar + 2
                while j < n:
                    c = ord(s[j])
                    if c < 128 and cont_fn(c):
                        j += 1
                    else:
                        break
                key = s[dollar + 1 : j]
                if key in mapping:
                    out.append(str(mapping[key]))
                elif safe:
                    out.append(s[dollar:j])
                else:
                    raise KeyError(key)
                i = j
                continue
            if nxt == "{":
                j = dollar + 2
                if j < n and ord(s[j]) < 128 and start_fn(ord(s[j])):
                    j += 1
                    while j < n:
                        c = ord(s[j])
                        if c < 128 and cont_fn(c):
                            j += 1
                        else:
                            break
                    if j < n and s[j] == "}":
                        key = s[dollar + 2 : j]
                        if key in mapping:
                            out.append(str(mapping[key]))
                        elif safe:
                            out.append(s[dollar : j + 1])
                        else:
                            raise KeyError(key)
                        i = j + 1
                        continue
                if safe:
                    out.append("$")
                    i = dollar + 1
                    continue
                self._invalid_at(dollar)
            if safe:
                out.append("$")
                i = dollar + 1
                continue
            self._invalid_at(dollar)
        return "".join(out)

    def substitute(
        self, mapping: Mapping[str, Any] = _SENTINEL_DICT, /, **kws: Any
    ) -> str:
        if mapping is _SENTINEL_DICT:
            mapping = kws
        elif kws:
            mapping = _ChainMap(kws, cast(Any, mapping))
        if self._is_default_syntax():
            return self._subst_fast(mapping, safe=False)

        def convert(mo: _re.Match[str]) -> str:
            named = mo.group("named") or mo.group("braced")
            if named is not None:
                return str(mapping[named])
            if mo.group("escaped") is not None:
                return self.delimiter
            if mo.group("invalid") is not None:
                self._invalid(mo)
            raise ValueError("Unrecognized named group in pattern", self.pattern)

        return self.pattern.sub(convert, self.template)

    def safe_substitute(
        self, mapping: Mapping[str, Any] = _SENTINEL_DICT, /, **kws: Any
    ) -> str:
        if mapping is _SENTINEL_DICT:
            mapping = kws
        elif kws:
            mapping = _ChainMap(kws, cast(Any, mapping))
        if self._is_default_syntax():
            return self._subst_fast(mapping, safe=True)

        def convert(mo: _re.Match[str]) -> str:
            named = mo.group("named") or mo.group("braced")
            if named is not None:
                try:
                    return str(mapping[named])
                except KeyError:
                    return mo.group()
            if mo.group("escaped") is not None:
                return self.delimiter
            if mo.group("invalid") is not None:
                return mo.group()
            raise ValueError("Unrecognized named group in pattern", self.pattern)

        return self.pattern.sub(convert, self.template)

    def is_valid(self) -> bool:
        for mo in self.pattern.finditer(self.template):
            if mo.group("invalid") is not None:
                return False
            if (
                mo.group("named") is None
                and mo.group("braced") is None
                and mo.group("escaped") is None
            ):
                raise ValueError("Unrecognized named group in pattern", self.pattern)
        return True

    def get_identifiers(self) -> list[str]:
        ids: list[str] = []
        for mo in self.pattern.finditer(self.template):
            named = mo.group("named") or mo.group("braced")
            if named is not None and named not in ids:
                ids.append(named)
            elif (
                named is None
                and mo.group("invalid") is None
                and mo.group("escaped") is None
            ):
                raise ValueError("Unrecognized named group in pattern", self.pattern)
        return ids
