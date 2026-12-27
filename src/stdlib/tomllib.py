"""TOML v1.0 parser backed by Lean 4 verified `config_mod` helpers."""

from __future__ import annotations

import datetime as _dt
from typing import Any, BinaryIO, Callable, Dict, List, Optional, Set, Tuple

from ._cffi_util import load_rust_ffi

_TOML_CDEF = """
    bool py_toml_is_bare_key(const uint8_t* data, size_t len);
    int32_t py_toml_unescape_char(uint8_t b);
"""

_ffi, _lib = load_rust_ffi(_TOML_CDEF)

_WHITESPACE = frozenset(" \t")
_DIGITS = frozenset("0123456789")
_HEX_DIGITS = frozenset("0123456789abcdefABCDEF")
_OCT_DIGITS = frozenset("01234567")
_BIN_DIGITS = frozenset("01")
_KEY_TERMINATORS = frozenset(" \t.=]\r\n#,}")


class TOMLDecodeError(ValueError):
    """An error raised if a document is not valid TOML."""


class _Parser:
    def __init__(self, src: str, parse_float: Callable[[str], Any]) -> None:
        self.src = src
        self.n = len(src)
        self.pos = 0
        self.parse_float = parse_float
        self.root: Dict[str, Any] = {}
        self.current_table: Dict[str, Any] = self.root
        self.current_path: Tuple[str, ...] = ()
        # Track table states for duplicate/redefinition checks
        self.explicit_tables: Set[Tuple[str, ...]] = set()
        self.implicit_tables: Set[Tuple[str, ...]] = set()
        self.dotted_defined: Set[Tuple[str, ...]] = set()
        self.aot_paths: Set[Tuple[str, ...]] = set()
        self.inline_tables: Set[int] = set()
        self.static_arrays: Set[int] = set()
        self.out_of_order_keys: Set[Tuple[str, ...]] = set()

    def _error(self, msg: str, pos: Optional[int] = None) -> TOMLDecodeError:
        p = self.pos if pos is None else pos
        line = self.src.count("\n", 0, p) + 1
        last_nl = self.src.rfind("\n", 0, p)
        col = p - last_nl
        return TOMLDecodeError(f"{msg} (at line {line}, column {col})")

    def _peek(self) -> str:
        return self.src[self.pos] if self.pos < self.n else ""

    def _skip_ws(self) -> None:
        src = self.src
        n = self.n
        p = self.pos
        while p < n and src[p] in _WHITESPACE:
            p += 1
        self.pos = p

    def _skip_comment(self) -> None:
        if self.pos < self.n and self.src[self.pos] == "#":
            self.pos += 1
            while self.pos < self.n and self.src[self.pos] != "\n":
                ch = ord(self.src[self.pos])
                if (
                    (0 <= ch <= 0x08)
                    or (0x0A <= ch <= 0x1F and ch != 0x0D)
                    or ch == 0x7F
                ):
                    raise self._error("Illegal character in comment")
                self.pos += 1

    def _skip_ws_and_comments_and_nl(self) -> None:
        while self.pos < self.n:
            ch = self.src[self.pos]
            if ch in _WHITESPACE or ch == "\n":
                self.pos += 1
            elif ch == "\r":
                if self.pos + 1 >= self.n or self.src[self.pos + 1] != "\n":
                    raise self._error("Bare carriage return is not allowed")
                self.pos += 2
            elif ch == "#":
                self._skip_comment()
            else:
                break

    def _expect_eol_or_eof(self) -> None:
        self._skip_ws()
        self._skip_comment()
        if self.pos >= self.n:
            return
        ch = self.src[self.pos]
        if ch == "\n":
            self.pos += 1
        elif ch == "\r":
            if self.pos + 1 >= self.n or self.src[self.pos + 1] != "\n":
                raise self._error("Bare carriage return is not allowed")
            self.pos += 2
        else:
            raise self._error(f"Expected newline or EOF, found {ch!r}")

    def _parse_hex_escape(self, length: int) -> str:
        start = self.pos
        hx = self.src[start : start + length]
        if len(hx) != length or not all(c in _HEX_DIGITS for c in hx):
            raise self._error(f"Invalid unicode escape sequence '\\u{hx}'")
        cp = int(hx, 16)
        if (0xD800 <= cp <= 0xDFFF) or cp > 0x10FFFF:
            raise self._error(f"Invalid unicode scalar value {cp:#x}")
        self.pos += length
        return chr(cp)

    def _parse_basic_string(self, multiline: bool = False) -> str:
        if multiline:
            self.pos += 3
            # Trim single immediately following newline
            if self.pos < self.n and self.src[self.pos] == "\n":
                self.pos += 1
            elif self.pos + 1 < self.n and self.src[self.pos : self.pos + 2] == "\r\n":
                self.pos += 2
        else:
            self.pos += 1

        out: List[str] = []
        src = self.src
        n = self.n
        while self.pos < n:
            ch = src[self.pos]
            if ch == '"':
                if not multiline:
                    self.pos += 1
                    return "".join(out)
                # Count consecutive quotes
                qcount = 0
                while self.pos + qcount < n and src[self.pos + qcount] == '"':
                    qcount += 1
                if qcount < 3:
                    out.append('"' * qcount)
                    self.pos += qcount
                    continue
                if qcount > 5:
                    raise self._error("Too many consecutive quotes in multiline string")
                out.append('"' * (qcount - 3))
                self.pos += qcount
                return "".join(out)

            if ch == "\\":
                self.pos += 1
                if self.pos >= n:
                    raise self._error("Unterminated escape sequence")
                esc = src[self.pos]
                if multiline and esc in (" ", "\t", "\r", "\n"):
                    # Line-ending backslash: skip ws and newline(s)
                    seen_nl = False
                    while self.pos < n and src[self.pos] in (" ", "\t", "\r", "\n"):
                        if src[self.pos] == "\n":
                            seen_nl = True
                            self.pos += 1
                        elif src[self.pos] == "\r":
                            if self.pos + 1 >= n or src[self.pos + 1] != "\n":
                                raise self._error("Bare CR in multiline string")
                            seen_nl = True
                            self.pos += 2
                        else:
                            self.pos += 1
                    if not seen_nl:
                        raise self._error("Invalid line-ending backslash escape")
                    continue
                self.pos += 1
                if esc == "u":
                    out.append(self._parse_hex_escape(4))
                elif esc == "U":
                    out.append(self._parse_hex_escape(8))
                else:
                    eb = ord(esc)
                    if eb < 128:
                        mapped = int(_lib.py_toml_unescape_char(eb))
                    else:
                        mapped = -1
                    if mapped < 0:
                        raise self._error(f"Invalid escape sequence '\\{esc}'")
                    out.append(chr(mapped))
                continue

            if ch == "\n":
                if not multiline:
                    raise self._error("Unterminated basic string")
                out.append("\n")
                self.pos += 1
                continue
            if ch == "\r":
                if not multiline:
                    raise self._error("Unterminated basic string")
                if self.pos + 1 >= n or src[self.pos + 1] != "\n":
                    raise self._error("Bare CR in multiline string")
                out.append("\n")
                self.pos += 2
                continue

            code = ord(ch)
            if (0 <= code <= 0x08) or (0x0A <= code <= 0x1F) or code == 0x7F:
                raise self._error(f"Illegal control character {ch!r} in string")
            out.append(ch)
            self.pos += 1

        raise self._error("Unterminated string")

    def _parse_literal_string(self, multiline: bool = False) -> str:
        if multiline:
            self.pos += 3
            if self.pos < self.n and self.src[self.pos] == "\n":
                self.pos += 1
            elif self.pos + 1 < self.n and self.src[self.pos : self.pos + 2] == "\r\n":
                self.pos += 2
        else:
            self.pos += 1

        out: List[str] = []
        src = self.src
        n = self.n
        while self.pos < n:
            ch = src[self.pos]
            if ch == "'":
                if not multiline:
                    self.pos += 1
                    return "".join(out)
                qcount = 0
                while self.pos + qcount < n and src[self.pos + qcount] == "'":
                    qcount += 1
                if qcount < 3:
                    out.append("'" * qcount)
                    self.pos += qcount
                    continue
                if qcount > 5:
                    raise self._error(
                        "Too many consecutive quotes in multiline literal string"
                    )
                out.append("'" * (qcount - 3))
                self.pos += qcount
                return "".join(out)
            if ch == "\n":
                if not multiline:
                    raise self._error("Unterminated literal string")
                out.append("\n")
                self.pos += 1
                continue
            if ch == "\r":
                if not multiline:
                    raise self._error("Unterminated literal string")
                if self.pos + 1 >= n or src[self.pos + 1] != "\n":
                    raise self._error("Bare CR in multiline literal string")
                out.append("\n")
                self.pos += 2
                continue
            code = ord(ch)
            if (0 <= code <= 0x08) or (0x0A <= code <= 0x1F) or code == 0x7F:
                raise self._error(f"Illegal control character {ch!r} in literal string")
            out.append(ch)
            self.pos += 1
        raise self._error("Unterminated literal string")

    def _parse_single_key(self) -> str:
        self._skip_ws()
        ch = self._peek()
        if ch == '"':
            if self.src[self.pos : self.pos + 3] == '"""':
                raise self._error("Multiline strings are not allowed as keys")
            return self._parse_basic_string(multiline=False)
        if ch == "'":
            if self.src[self.pos : self.pos + 3] == "'''":
                raise self._error("Multiline strings are not allowed as keys")
            return self._parse_literal_string(multiline=False)
        start = self.pos
        while self.pos < self.n and self.src[self.pos] not in _KEY_TERMINATORS:
            self.pos += 1
        raw = self.src[start : self.pos]
        if not raw:
            raise self._error("Expected key")
        raw_b = raw.encode("utf-8")
        if not bool(_lib.py_toml_is_bare_key(raw_b, len(raw_b))):
            raise self._error(f"Invalid bare key {raw!r}")
        return raw

    def _parse_key_path(self) -> Tuple[str, ...]:
        parts = [self._parse_single_key()]
        while True:
            self._skip_ws()
            if self._peek() == ".":
                self.pos += 1
                parts.append(self._parse_single_key())
            else:
                break
        return tuple(parts)

    def _parse_table_header(self) -> None:
        self.pos += 1
        is_aot = self._peek() == "["
        if is_aot:
            self.pos += 1
        path = self._parse_key_path()
        self._skip_ws()
        if is_aot:
            if self.src[self.pos : self.pos + 2] != "]]":
                raise self._error("Expected ']]' to close array of tables header")
            self.pos += 2
        else:
            if self._peek() != "]":
                raise self._error("Expected ']' to close table header")
            self.pos += 1
        self._expect_eol_or_eof()

        if is_aot:
            cur = self.root
            cur_path: Tuple[str, ...] = ()
            for seg in path[:-1]:
                cur_path = cur_path + (seg,)
                if seg not in cur:
                    new_tbl: Dict[str, Any] = {}
                    cur[seg] = new_tbl
                    self.implicit_tables.add(cur_path)
                    cur = new_tbl
                else:
                    val = cur[seg]
                    if isinstance(val, list):
                        if id(val) in self.static_arrays:
                            raise self._error(
                                f"Cannot append to static array {cur_path}"
                            )
                        cur = val[-1]
                    elif isinstance(val, dict):
                        if id(val) in self.inline_tables:
                            raise self._error(f"Cannot extend inline table {cur_path}")
                        cur = val
                    else:
                        raise self._error(f"Key {seg!r} is already defined as scalar")
            last = path[-1]
            if last in cur:
                existing = cur[last]
                if not isinstance(existing, list) or id(existing) in self.static_arrays:
                    raise self._error(f"Cannot redefine {path} as array of tables")
                new_elem: Dict[str, Any] = {}
                existing.append(new_elem)
                cur = new_elem
            else:
                new_elem = {}
                cur[last] = [new_elem]
                self.aot_paths.add(path)
                cur = new_elem
            self.current_table = cur
            self.current_path = path
            # Clear sub-path tracking inside the new array-of-tables element
            self.explicit_tables = {
                p
                for p in self.explicit_tables
                if not (len(p) > len(path) and p[: len(path)] == path)
            }
            self.implicit_tables = {
                p
                for p in self.implicit_tables
                if not (len(p) > len(path) and p[: len(path)] == path)
            }
            self.dotted_defined = {
                p
                for p in self.dotted_defined
                if not (len(p) > len(path) and p[: len(path)] == path)
            }
            self.out_of_order_keys = {
                p
                for p in self.out_of_order_keys
                if not (len(p) > len(path) and p[: len(path)] == path)
            }
        else:
            if path in self.explicit_tables or path in self.dotted_defined:
                raise self._error(f"Cannot declare table {path} twice")
            cur = self.root
            cur_path = ()
            for seg in path[:-1]:
                cur_path = cur_path + (seg,)
                if seg not in cur:
                    new_tbl = {}
                    cur[seg] = new_tbl
                    self.implicit_tables.add(cur_path)
                    cur = new_tbl
                else:
                    val = cur[seg]
                    if isinstance(val, list):
                        if id(val) in self.static_arrays:
                            raise self._error(f"Cannot index static array {cur_path}")
                        cur = val[-1]
                    elif isinstance(val, dict):
                        if id(val) in self.inline_tables:
                            raise self._error(f"Cannot extend inline table {cur_path}")
                        cur = val
                    else:
                        raise self._error(
                            f"Cannot define table under scalar key {seg!r}"
                        )
            last = path[-1]
            if last in cur:
                val = cur[last]
                if not isinstance(val, dict) or id(val) in self.inline_tables:
                    raise self._error(f"Cannot redefine {path} as table")
                if path in self.out_of_order_keys:
                    raise self._error(f"Cannot extend dotted key table {path}")
                cur = val
            else:
                new_tbl = {}
                cur[last] = new_tbl
                cur = new_tbl
            self.explicit_tables.add(path)
            self.current_table = cur
            self.current_path = path

    def _assign_dotted(
        self,
        target: Dict[str, Any],
        base_path: Tuple[str, ...],
        key_path: Tuple[str, ...],
        value: Any,
    ) -> None:
        cur = target
        cur_path = base_path
        for seg in key_path[:-1]:
            cur_path = cur_path + (seg,)
            if seg not in cur:
                new_tbl: Dict[str, Any] = {}
                cur[seg] = new_tbl
                self.dotted_defined.add(cur_path)
                self.out_of_order_keys.add(cur_path)
                cur = new_tbl
            else:
                val = cur[seg]
                if not isinstance(val, dict) or id(val) in self.inline_tables:
                    raise self._error(f"Cannot assign dotted key under {cur_path}")
                if cur_path in self.explicit_tables:
                    raise self._error(
                        f"Cannot extend explicitly defined table {cur_path}"
                    )
                cur = val
        last = key_path[-1]
        if last in cur:
            raise self._error(f"Cannot overwrite duplicate key {last!r}")
        cur[last] = value

    def _parse_value(self) -> Any:
        self._skip_ws()
        ch = self._peek()
        if not ch:
            raise self._error("Expected value")
        if ch == '"':
            if self.src[self.pos : self.pos + 3] == '"""':
                return self._parse_basic_string(multiline=True)
            return self._parse_basic_string(multiline=False)
        if ch == "'":
            if self.src[self.pos : self.pos + 3] == "'''":
                return self._parse_literal_string(multiline=True)
            return self._parse_literal_string(multiline=False)
        if ch == "[":
            return self._parse_array()
        if ch == "{":
            return self._parse_inline_table()
        if ch == "t":
            if self.src[self.pos : self.pos + 4] == "true":
                self.pos += 4
                return True
            raise self._error("Invalid value starting with 't'")
        if ch == "f":
            if self.src[self.pos : self.pos + 5] == "false":
                self.pos += 5
                return False
            raise self._error("Invalid value starting with 'f'")
        return self._parse_number_or_datetime()

    def _parse_array(self) -> List[Any]:
        self.pos += 1  # '['
        arr: List[Any] = []
        self._skip_ws_and_comments_and_nl()
        if self._peek() == "]":
            self.pos += 1
            self.static_arrays.add(id(arr))
            return arr
        while True:
            self._skip_ws_and_comments_and_nl()
            if self._peek() == "]":
                self.pos += 1
                break
            val = self._parse_value()
            arr.append(val)
            self._skip_ws_and_comments_and_nl()
            ch = self._peek()
            if ch == ",":
                self.pos += 1
            elif ch == "]":
                self.pos += 1
                break
            else:
                raise self._error(f"Expected ',' or ']' in array, found {ch!r}")
        self.static_arrays.add(id(arr))
        return arr

    def _parse_inline_table(self) -> Dict[str, Any]:
        self.pos += 1  # '{'
        tbl: Dict[str, Any] = {}
        local_defined: Set[Tuple[str, ...]] = set()
        self._skip_ws()
        if self._peek() == "}":
            self.pos += 1
            self.inline_tables.add(id(tbl))
            return tbl
        while True:
            self._skip_ws()
            if self._peek() in ("\n", "\r"):
                raise self._error("Newlines are not allowed inside inline tables")
            key_path = self._parse_key_path()
            self._skip_ws()
            if self._peek() != "=":
                raise self._error("Expected '=' in inline table")
            self.pos += 1
            val = self._parse_value()
            # Insert into local inline table
            cur = tbl
            cur_p: Tuple[str, ...] = ()
            for seg in key_path[:-1]:
                cur_p = cur_p + (seg,)
                if seg not in cur:
                    sub: Dict[str, Any] = {}
                    cur[seg] = sub
                    local_defined.add(cur_p)
                    cur = sub
                else:
                    existing = cur[seg]
                    if (
                        not isinstance(existing, dict)
                        or id(existing) in self.inline_tables
                    ):
                        raise self._error(f"Cannot overwrite inline key {seg!r}")
                    cur = existing
            last = key_path[-1]
            if last in cur:
                raise self._error(f"Duplicate key {last!r} in inline table")
            cur[last] = val
            self._skip_ws()
            ch = self._peek()
            if ch == ",":
                self.pos += 1
                self._skip_ws()
                if self._peek() == "}":
                    raise self._error("Trailing comma not allowed in inline table")
            elif ch == "}":
                self.pos += 1
                break
            else:
                raise self._error(f"Expected ',' or '}}' in inline table, found {ch!r}")
        self.inline_tables.add(id(tbl))
        return tbl

    def _validate_underscores(self, s: str, allowed_digits: frozenset[str]) -> str:
        if not s:
            raise self._error("Empty numeric token")
        if s.startswith("_") or s.endswith("_"):
            raise self._error(f"Invalid underscore placement in {s!r}")
        if "__" in s:
            raise self._error(f"Consecutive underscores in {s!r}")
        for i, ch in enumerate(s):
            if ch == "_":
                if s[i - 1] not in allowed_digits or s[i + 1] not in allowed_digits:
                    raise self._error(f"Invalid underscore in {s!r}")
            elif ch not in allowed_digits:
                raise self._error(f"Invalid digit {ch!r} in {s!r}")
        return s.replace("_", "")

    def _parse_number_or_datetime(self) -> Any:
        start = self.pos
        src = self.src
        n = self.n
        # Scan until value terminator (allow space only for date time separator)
        while self.pos < n and src[self.pos] not in ",]}#\r\n":
            ch = src[self.pos]
            if ch in _WHITESPACE:
                # Could be RFC 3339 date-time with space separator: YYYY-MM-DD HH:MM...
                so_far = src[start : self.pos]
                if (
                    len(so_far) == 10
                    and so_far[4] == "-"
                    and so_far[7] == "-"
                    and self.pos + 1 < n
                    and src[self.pos + 1] in _DIGITS
                ):
                    self.pos += 1
                    continue
                break
            self.pos += 1
        token = src[start : self.pos]
        if not token:
            raise self._error("Expected value")

        # Special float literals
        if token in ("inf", "+inf"):
            return self.parse_float("inf")
        if token == "-inf":
            return self.parse_float("-inf")
        if token in ("nan", "+nan"):
            return self.parse_float("nan")
        if token == "-nan":
            return self.parse_float("-nan")

        # Date / DateTime / Time
        if len(token) >= 5 and token[2] == ":" and token[:2].isdigit():
            return self._parse_time(token)
        if len(token) >= 10 and token[4] == "-" and token[7] == "-":
            return self._parse_date_or_datetime(token)

        # Prefixed integers: 0x, 0o, 0b
        if len(token) >= 2 and token[0] == "0" and token[1] in ("x", "o", "b"):
            base_map = {
                "x": (16, _HEX_DIGITS),
                "o": (8, _OCT_DIGITS),
                "b": (2, _BIN_DIGITS),
            }
            base, dset = base_map[token[1]]
            digits = self._validate_underscores(token[2:], dset)
            return int(digits, base)

        if (
            len(token) >= 3
            and token[0] in ("+", "-")
            and token[1] == "0"
            and token[2] in ("x", "o", "b")
        ):
            raise self._error(f"Sign not allowed for non-decimal integer {token!r}")

        # Decimal float or int
        is_float = "." in token or "e" in token or "E" in token
        body = token
        sign = ""
        if body[0] in ("+", "-"):
            sign = body[0]
            body = body[1:]
        if not body:
            raise self._error(f"Invalid number {token!r}")

        if not is_float:
            cleaned = self._validate_underscores(body, _DIGITS)
            if len(cleaned) > 1 and cleaned[0] == "0":
                raise self._error(f"Leading zeros are not allowed in {token!r}")
            return int(sign + cleaned, 10)

        # Validate float format per TOML v1.0
        exp_part = ""
        mantissa = body
        e_idx = -1
        for idx, ch in enumerate(body):
            if ch in ("e", "E"):
                if e_idx != -1:
                    raise self._error(f"Invalid float {token!r}")
                e_idx = idx
        if e_idx != -1:
            mantissa = body[:e_idx]
            exp_part = body[e_idx + 1 :]
            if not exp_part:
                raise self._error(f"Missing exponent in {token!r}")
            if exp_part[0] in ("+", "-"):
                exp_part = exp_part[0] + self._validate_underscores(
                    exp_part[1:], _DIGITS
                )
            else:
                exp_part = self._validate_underscores(exp_part, _DIGITS)

        if "." in mantissa:
            parts = mantissa.split(".")
            if len(parts) != 2 or not parts[0] or not parts[1]:
                raise self._error(f"Invalid float {token!r}")
            int_p = self._validate_underscores(parts[0], _DIGITS)
            if len(int_p) > 1 and int_p[0] == "0":
                raise self._error(f"Leading zeros not allowed in {token!r}")
            frac_p = self._validate_underscores(parts[1], _DIGITS)
            float_str = f"{sign}{int_p}.{frac_p}"
        else:
            int_p = self._validate_underscores(mantissa, _DIGITS)
            if len(int_p) > 1 and int_p[0] == "0":
                raise self._error(f"Leading zeros not allowed in {token!r}")
            float_str = f"{sign}{int_p}"
        if e_idx != -1:
            float_str = f"{float_str}e{exp_part}"
        return self.parse_float(float_str)

    def _parse_time(self, s: str) -> _dt.time:
        try:
            parts = s.split(":")
            if len(parts) not in (2, 3):
                raise ValueError
            hour = int(parts[0])
            minute = int(parts[1])
            second = 0
            micro = 0
            if len(parts) == 3:
                sec_str = parts[2]
                if "." in sec_str:
                    s_int, s_frac = sec_str.split(".", 1)
                    if not s_frac or not s_frac.isdigit():
                        raise ValueError
                    second = int(s_int)
                    micro = int((s_frac + "000000")[:6])
                else:
                    second = int(sec_str)
            return _dt.time(hour, minute, second, micro)
        except ValueError as exc:
            raise self._error(f"Invalid time {s!r}") from exc

    def _parse_date_or_datetime(self, s: str) -> Any:
        if len(s) == 10:
            try:
                return _dt.date(int(s[0:4]), int(s[5:7]), int(s[8:10]))
            except ValueError as exc:
                raise self._error(f"Invalid date {s!r}") from exc
        if len(s) < 16 or s[10] not in ("T", "t", " "):
            raise self._error(f"Invalid datetime {s!r}")
        date_s = s[:10]
        rest = s[11:]
        tz: Optional[_dt.timezone] = None
        if rest.endswith(("Z", "z")):
            tz = _dt.timezone.utc
            time_s = rest[:-1]
        else:
            plus_idx = rest.find("+")
            minus_idx = rest.find("-")
            off_idx = plus_idx if plus_idx != -1 else minus_idx
            if off_idx != -1:
                time_s = rest[:off_idx]
                off_s = rest[off_idx:]
                sign = 1 if off_s[0] == "+" else -1
                if len(off_s) != 6 or off_s[3] != ":":
                    raise self._error(f"Invalid timezone offset in {s!r}")
                oh = int(off_s[1:3])
                om = int(off_s[4:6])
                if oh > 23 or om > 59:
                    raise self._error(f"Timezone offset out of range in {s!r}")
                tz = _dt.timezone(_dt.timedelta(hours=sign * oh, minutes=sign * om))
            else:
                time_s = rest
        try:
            d = _dt.date(int(date_s[0:4]), int(date_s[5:7]), int(date_s[8:10]))
            t = self._parse_time(time_s)
            return _dt.datetime(
                d.year,
                d.month,
                d.day,
                t.hour,
                t.minute,
                t.second,
                t.microsecond,
                tzinfo=tz,
            )
        except ValueError as exc:
            raise self._error(f"Invalid datetime {s!r}") from exc

    def parse(self) -> Dict[str, Any]:
        while self.pos < self.n:
            self._skip_ws_and_comments_and_nl()
            if self.pos >= self.n:
                break
            if self._peek() == "[":
                self._parse_table_header()
            else:
                key_path = self._parse_key_path()
                self._skip_ws()
                if self._peek() != "=":
                    raise self._error("Expected '=' after key")
                self.pos += 1
                val = self._parse_value()
                self._expect_eol_or_eof()
                self._assign_dotted(
                    self.current_table, self.current_path, key_path, val
                )
        return self.root


def loads(s: str, *, parse_float: Callable[[str], Any] = float) -> Dict[str, Any]:
    """Parse TOML from a string."""
    if not isinstance(s, str):
        raise TypeError(f"Expected str object, not '{type(s).__name__}'")
    return _Parser(s, parse_float=parse_float).parse()


def load(fp: BinaryIO, *, parse_float: Callable[[str], Any] = float) -> Dict[str, Any]:
    """Parse TOML from a binary file-like object."""
    b = fp.read()
    if not isinstance(b, bytes):
        raise TypeError(
            "File must be opened in binary mode, e.g. use `open('foo.toml', 'rb')`"
        )
    s = b.decode("utf-8")
    return loads(s, parse_float=parse_float)


__all__ = ["TOMLDecodeError", "load", "loads"]
