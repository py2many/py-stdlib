# Verified CSV field quoting/escaping, INI line classification, and TOML key/escape helpers.

from ctypes import c_uint64
from typing import Annotated, List

from py2many.theorem import by, lemma

ByteVal = Annotated[int, b -> 0 <= b <= 255]
QuoteStyle = Annotated[int, q -> 0 <= q <= 3]


def mask_byte(x: c_uint64) -> c_uint64:
    return x & 255


def _bytes_eq(a: List[c_uint64], b: List[c_uint64]) -> bool:
    if len(a) != len(b):
        return False
    for i in range(len(a)):
        if a[i] != b[i]:
            return False
    return True


def _contains_u64(xs: List[c_uint64], target: c_uint64) -> bool:
    for i in range(len(xs)):
        if xs[i] == target:
            return True
    return False


# ---------------------------------------------------------------------------
# CSV Field Quoting / Escaping State Machine
# ---------------------------------------------------------------------------


def csv_needs_quoting(
    field_bytes: List[c_uint64],
    delim: c_uint64,
    quote: c_uint64,
    term_bytes: List[c_uint64],
) -> bool:
    has_quote: bool = quote < 256
    for i in range(len(field_bytes)):
        c: c_uint64 = mask_byte(field_bytes[i])
        if c == delim:
            return True
        if has_quote and c == quote:
            return True
        if _contains_u64(term_bytes, c):
            return True
    return False


def _csv_escape_none(
    field_bytes: List[c_uint64],
    delim: c_uint64,
    quote: c_uint64,
    escape: c_uint64,
    term_bytes: List[c_uint64],
) -> List[c_uint64]:
    has_quote: bool = quote < 256
    has_escape: bool = escape < 256
    if not has_escape:
        if csv_needs_quoting(field_bytes, delim, quote, term_bytes):
            return [2]
        out_plain: List[c_uint64] = [0]
        for i in range(len(field_bytes)):
            out_plain.append(mask_byte(field_bytes[i]))
        return out_plain

    out: List[c_uint64] = [0]
    for i in range(len(field_bytes)):
        c: c_uint64 = mask_byte(field_bytes[i])
        is_special: bool = c == escape or c == delim
        if not is_special and has_quote and c == quote:
            is_special = True
        if not is_special and _contains_u64(term_bytes, c):
            is_special = True
        if is_special:
            out.append(mask_byte(escape))
        out.append(c)
    return out


def csv_escape_field_bytes(
    field_bytes: List[c_uint64],
    delim: c_uint64,
    quote: c_uint64,
    escape: c_uint64,
    doublequote: bool,
    quoting: c_uint64,
    is_numeric: bool,
    term_bytes: List[c_uint64],
) -> List[c_uint64]:
    """Format a single CSV field byte slice according to quoting/escape rules.

    Sentinel 256 means None for `quote` or `escape`.
    Return format: [err_code, ...formatted_bytes]
      err_code 0: success
      err_code 2: QUOTE_NONE needs escaping but escapechar is not set
      err_code 3: quotechar must be set for QUOTE_ALL / QUOTE_NONNUMERIC
      err_code 4: quotechar in field with doublequote=False and no escapechar
    """
    has_quote: bool = quote < 256
    has_escape: bool = escape < 256

    if quoting == 3:
        return _csv_escape_none(field_bytes, delim, quote, escape, term_bytes)

    needs_q: bool = False
    if quoting == 1:
        if not has_quote:
            return [3]
        needs_q = True
    elif quoting == 0:
        if has_quote and csv_needs_quoting(field_bytes, delim, quote, term_bytes):
            needs_q = True
    elif quoting == 2:
        if not has_quote:
            return [3]
        if not is_numeric:
            needs_q = True
        elif csv_needs_quoting(field_bytes, delim, quote, term_bytes):
            needs_q = True

    if not needs_q:
        out_plain: List[c_uint64] = [0]
        for i in range(len(field_bytes)):
            out_plain.append(mask_byte(field_bytes[i]))
        return out_plain

    qc: c_uint64 = mask_byte(quote)
    ec: c_uint64 = mask_byte(escape)
    out: List[c_uint64] = [0, qc]
    if doublequote:
        for i in range(len(field_bytes)):
            c: c_uint64 = mask_byte(field_bytes[i])
            if c == qc:
                out.append(qc)
            out.append(c)
    elif has_escape:
        for i in range(len(field_bytes)):
            c2: c_uint64 = mask_byte(field_bytes[i])
            if c2 == ec or c2 == qc:
                out.append(ec)
            out.append(c2)
    else:
        for i in range(len(field_bytes)):
            c3: c_uint64 = mask_byte(field_bytes[i])
            if c3 == qc:
                return [4]
            out.append(c3)
    out.append(qc)
    return out


# ---------------------------------------------------------------------------
# INI Line Classifier & Key/Value Splitter
# ---------------------------------------------------------------------------


def ini_is_ws(b: c_uint64) -> bool:
    c: c_uint64 = mask_byte(b)
    return match c:
        32: True
        9: True
        13: True
        10: True
        11: True
        12: True
        _: False


def ini_classify_line(line_bytes: List[c_uint64]) -> c_uint64:
    """Classify a single INI line:
      0 = blank / whitespace-only
      1 = comment ('#' or ';' after optional whitespace)
      2 = continuation (starts with whitespace, non-comment)
      3 = section header (first non-ws char is '[')
      4 = option / key-value line
    """
    n: int = len(line_bytes)
    first_non_ws: int = n
    for i in range(n):
        if not ini_is_ws(line_bytes[i]):
            first_non_ws = i
            break
    res: c_uint64 = 4
    if first_non_ws >= n:
        res = 0
    else:
        ch: c_uint64 = mask_byte(line_bytes[first_non_ws])
        if ch == 35 or ch == 59:  # '#' or ';'
            res = 1
        elif first_non_ws > 0:
            res = 2
        elif ch == 91:  # '['
            res = 3
    return res


def _u32_max() -> c_uint64:
    hi: c_uint64 = 0xFFFF
    lo: c_uint64 = 0xFFFF
    return (hi << 16) | lo


def ini_split_kv_pos(line_bytes: List[c_uint64]) -> c_uint64:
    """Return index of first '=' (61) or ':' (58), or 0xFFFFFFFF if not found."""
    n: int = len(line_bytes)
    i: int = 0
    pos: c_uint64 = 0
    res: c_uint64 = _u32_max()
    found: bool = False
    while i < n and not found:
        ch: c_uint64 = mask_byte(line_bytes[i])
        if ch == 61 or ch == 58:
            res = pos
            found = True
        i = i + 1
        pos = pos + 1
    return res


# ---------------------------------------------------------------------------
# TOML Bare-Key & Basic-String Escape Helpers
# ---------------------------------------------------------------------------


def toml_is_bare_key_byte(b: c_uint64) -> bool:
    c: c_uint64 = mask_byte(b)
    if c >= 65 and c <= 90:  # 'A'..'Z'
        return True
    if c >= 97 and c <= 122:  # 'a'..'z'
        return True
    if c >= 48 and c <= 57:  # '0'..'9'
        return True
    if c == 45 or c == 95:  # '-' or '_'
        return True
    return False


def toml_is_bare_key(data: List[c_uint64]) -> bool:
    if len(data) == 0:
        return False
    for i in range(len(data)):
        if not toml_is_bare_key_byte(data[i]):
            return False
    return True


def toml_unescape_basic_char(b: c_uint64) -> c_uint64:
    """Map single-character TOML basic-string escape code to byte value, or 256 if invalid."""
    c: c_uint64 = mask_byte(b)
    res: c_uint64 = match c:
        98: 8  # \b
        116: 9  # \t
        110: 10  # \n
        102: 12  # \f
        114: 13  # \r
        34: 34  # \"
        92: 92  # \\
        _: 256
    return res


# ---------------------------------------------------------------------------
# Lean 4 Theorems
# ---------------------------------------------------------------------------


@lemma
@by("native_decide")
def lemma_csv_needs_quoting() -> bool:
    return (
        csv_needs_quoting([97, 44, 98], 44, 34, [13, 10])
        and csv_needs_quoting([97, 34, 98], 44, 34, [13, 10])
        and csv_needs_quoting([97, 10, 98], 44, 34, [13, 10])
        and not csv_needs_quoting([97, 98, 99], 44, 34, [13, 10])
    )


def _check_csv_escape_minimal_and_all() -> bool:
    # plain "abc" -> [0, 'a', 'b', 'c']
    r_plain: List[c_uint64] = csv_escape_field_bytes(
        [97, 98, 99], 44, 34, 256, True, 0, False, [13, 10]
    )
    # "a,b" -> [0, '"', 'a', ',', 'b', '"']
    r_comma: List[c_uint64] = csv_escape_field_bytes(
        [97, 44, 98], 44, 34, 256, True, 0, False, [13, 10]
    )
    # 'a"b' with doublequote -> [0, '"', 'a', '"', '"', 'b', '"']
    r_dq: List[c_uint64] = csv_escape_field_bytes(
        [97, 34, 98], 44, 34, 256, True, 0, False, [13, 10]
    )
    # numeric "42" with QUOTE_NONNUMERIC -> unquoted [0, '4', '2']
    r_num: List[c_uint64] = csv_escape_field_bytes(
        [52, 50], 44, 34, 256, True, 2, True, [13, 10]
    )
    # string "hi" with QUOTE_ALL -> [0, '"', 'h', 'i', '"']
    r_all: List[c_uint64] = csv_escape_field_bytes(
        [104, 105], 44, 34, 256, True, 1, True, [13, 10]
    )
    return (
        _bytes_eq(r_plain, [0, 97, 98, 99])
        and _bytes_eq(r_comma, [0, 34, 97, 44, 98, 34])
        and _bytes_eq(r_dq, [0, 34, 97, 34, 34, 98, 34])
        and _bytes_eq(r_num, [0, 52, 50])
        and _bytes_eq(r_all, [0, 34, 104, 105, 34])
    )


def _check_csv_escape_none_and_errors() -> bool:
    # QUOTE_NONE with escapechar '\\' on "a,b" -> [0, 'a', '\\', ',', 'b']
    r_esc: List[c_uint64] = csv_escape_field_bytes(
        [97, 44, 98], 44, 34, 92, True, 3, False, [13, 10]
    )
    # QUOTE_NONE without escapechar on "a,b" -> [2]
    r_err2: List[c_uint64] = csv_escape_field_bytes(
        [97, 44, 98], 44, 34, 256, True, 3, False, [13, 10]
    )
    # QUOTE_ALL without quotechar -> [3]
    r_err3: List[c_uint64] = csv_escape_field_bytes(
        [97], 44, 256, 256, True, 1, False, [13, 10]
    )
    # doublequote=False, no escapechar on 'a"b' -> [4]
    r_err4: List[c_uint64] = csv_escape_field_bytes(
        [97, 34, 98], 44, 34, 256, False, 1, False, [13, 10]
    )
    return (
        _bytes_eq(r_esc, [0, 97, 92, 44, 98])
        and _bytes_eq(r_err2, [2])
        and _bytes_eq(r_err3, [3])
        and _bytes_eq(r_err4, [4])
    )


@lemma
@by("native_decide")
def lemma_csv_escape_minimal_and_all() -> bool:
    return _check_csv_escape_minimal_and_all()


@lemma
@by("native_decide")
def lemma_csv_escape_none_and_errors() -> bool:
    return _check_csv_escape_none_and_errors()


@lemma
@by("native_decide")
def lemma_ini_classify_lines() -> bool:
    return (
        ini_classify_line([32, 9]) == 0
        and ini_classify_line([32, 35, 97]) == 1
        and ini_classify_line([59, 98]) == 1
        and ini_classify_line([32, 97, 98]) == 2
        and ini_classify_line([91, 97, 93]) == 3
        and ini_classify_line([107, 61, 118]) == 4
    )


@lemma
@by("native_decide")
def lemma_ini_split_kv_pos() -> bool:
    return (
        ini_split_kv_pos([107, 61, 118]) == 1
        and ini_split_kv_pos([107, 58, 118]) == 1
        and ini_split_kv_pos([97, 98, 99]) == _u32_max()
    )


@lemma
@by("native_decide")
def lemma_toml_bare_key_and_escape() -> bool:
    return (
        toml_is_bare_key([97, 95, 48, 45, 90])
        and not toml_is_bare_key([])
        and not toml_is_bare_key([97, 46, 98])
        and not toml_is_bare_key([97, 32, 98])
        and toml_unescape_basic_char(110) == 10
        and toml_unescape_basic_char(116) == 9
        and toml_unescape_basic_char(114) == 13
        and toml_unescape_basic_char(98) == 8
        and toml_unescape_basic_char(102) == 12
        and toml_unescape_basic_char(34) == 34
        and toml_unescape_basic_char(92) == 92
        and toml_unescape_basic_char(120) == 256
    )
