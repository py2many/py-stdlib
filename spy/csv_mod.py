# Verified RFC 4180 / Python csv state-machine row parser and field formatter.

from ctypes import c_int64
from typing import Annotated, List

from py2many.theorem import by, lemma

QuoteStyle = Annotated[int, q -> 0 <= q <= 3]
FieldLimit = Annotated[int, n -> n > 0]
ByteVal = Annotated[int, b -> 0 <= b <= 255]


def csv_is_ws(b: c_int64) -> bool:
    return match b:
        32: True
        9: True
        13: True
        10: True
        11: True
        12: True
        _: False


def _contains_code(xs: List[c_int64], target: c_int64) -> bool:
    for x in xs:
        if x == target:
            return True
    return False


def csv_needs_quote(
    field_bytes: List[c_int64],
    delim: c_int64,
    quote: c_int64,
    lineterminator_bytes: List[c_int64],
) -> bool:
    for c in field_bytes:
        if c == delim:
            return True
        if quote >= 0 and c == quote:
            return True
        if _contains_code(lineterminator_bytes, c):
            return True
    return False


def _list_len_i64(xs: List[c_int64]) -> c_int64:
    total: c_int64 = 0
    one: c_int64 = 1
    for _x in xs:
        total = total + one
    return total


def _flush_field(
    out: List[c_int64], field: List[c_int64], flen: c_int64
) -> List[c_int64]:
    res: List[c_int64] = []
    for x in out:
        res.append(x)
    res.append(flen)
    for y in field:
        res.append(y)
    return res


def _err_result(code: c_int64, detail: c_int64) -> List[c_int64]:
    return [code, detail]


def _quote_enabled(quoting: c_int64) -> bool:
    return match quoting:
        3: False
        _: True


def _esc_without_quote(quoting: c_int64, has_quote: bool) -> bool:
    return match quoting:
        3: True
        _: not has_quote


def _end_error_code(state: int) -> c_int64:
    return match state:
        2: 4
        4: 5
        _: 0


def _csv_start_action(
    ch: c_int64,
    delim: c_int64,
    quote: c_int64,
    escape: c_int64,
    has_quote: bool,
    has_escape: bool,
    quote_enabled: bool,
    skipinitialspace: bool,
) -> int:
    if skipinitialspace and csv_is_ws(ch):
        return 5
    if has_quote and quote_enabled and ch == quote:
        return 2
    if has_escape and ch == escape:
        return 3
    if ch == delim:
        return 4
    return 1


def _csv_in_field_action(
    ch: c_int64,
    delim: c_int64,
    escape: c_int64,
    has_escape: bool,
    esc_without_quote: bool,
) -> int:
    if has_escape and ch == escape and esc_without_quote:
        return 3
    if ch == delim:
        return 4
    return 0


def _csv_quoted_action(
    ch: c_int64,
    is_dq: bool,
    quote: c_int64,
    escape: c_int64,
    has_quote: bool,
    has_escape: bool,
) -> int:
    if has_escape and ch == escape:
        return 3
    if is_dq:
        return 6
    if has_quote and ch == quote:
        return 7
    return 0


def _csv_after_quote_action(ch: c_int64, delim: c_int64, strict: bool) -> int:
    if ch == delim:
        return 4
    if csv_is_ws(ch):
        return 5
    if strict:
        return 8
    return 9


def _csv_step_action(
    state: int,
    ch: c_int64,
    is_dq: bool,
    delim: c_int64,
    quote: c_int64,
    escape: c_int64,
    has_quote: bool,
    has_escape: bool,
    quote_enabled: bool,
    esc_without_quote: bool,
    skipinitialspace: bool,
    strict: bool,
) -> int:
    return match state:
        0: _csv_start_action(ch, delim, quote, escape, has_quote, has_escape, quote_enabled, skipinitialspace)
        1: _csv_in_field_action(ch, delim, escape, has_escape, esc_without_quote)
        2: _csv_quoted_action(ch, is_dq, quote, escape, has_quote, has_escape)
        3: _csv_after_quote_action(ch, delim, strict)
        _: 10


def _is_doublequote_at(
    line_bytes: List[c_int64],
    idx: int,
    quote: c_int64,
    has_quote: bool,
    doublequote: bool,
) -> bool:
    if not has_quote or not doublequote:
        return False
    if line_bytes[idx] != quote:
        return False
    if idx + 1 >= len(line_bytes):
        return False
    return line_bytes[idx + 1] == quote


def csv_parse_row(
    line_bytes: List[c_int64],
    delim: c_int64,
    quote: c_int64,
    escape: c_int64,
    doublequote: bool,
    skipinitialspace: bool,
    quoting: c_int64,
    strict: bool,
    field_limit: c_int64,
) -> List[c_int64]:
    """Parse a single CSV row into a flat encoded buffer.

    Return format:
      - On success: [0, len0, f0_0, ..., len1, f1_0, ...]
      - On error: [err_code, detail]
        err_code 1: field larger than field limit
        err_code 2: delimiter expected after quotechar (strict=True)
        err_code 3: unexpected character after quoted field (detail = char code)
        err_code 4: unclosed quote
        err_code 5: incomplete escape sequence
    """
    none_val: c_int64 = 0 - 1
    has_quote: bool = quote != none_val
    has_escape: bool = escape != none_val
    quote_enabled: bool = _quote_enabled(quoting)
    esc_without_quote: bool = _esc_without_quote(quoting, has_quote)

    len_row: int = len(line_bytes)
    row_len_i64: c_int64 = _list_len_i64(line_bytes)
    if row_len_i64 > field_limit:
        return _err_result(1, field_limit)

    # States:
    # 0 = START_FIELD
    # 1 = IN_FIELD
    # 2 = IN_QUOTED_FIELD
    # 3 = AFTER_QUOTED_FIELD
    # 4 = ESCAPE
    state: int = 0
    prev_state: int = 1
    out: List[c_int64] = [0]
    cur: List[c_int64] = []
    cur_start: int = 0
    cur_len: c_int64 = 0
    idx: int = 0

    while idx < len_row:
        ch: c_int64 = line_bytes[idx]
        if state == 0:
            cur_start = len(cur)
            cur_len = 0
        is_dq: bool = _is_doublequote_at(line_bytes, idx, quote, has_quote, doublequote)
        action: int = _csv_step_action(
            state,
            ch,
            is_dq,
            delim,
            quote,
            escape,
            has_quote,
            has_escape,
            quote_enabled,
            esc_without_quote,
            skipinitialspace,
            strict,
        )
        if action == 8:
            return _err_result(2, quote)
        if action == 9:
            return _err_result(3, ch)
        if action == 5:
            idx = idx + 1
            continue
        if action == 0:
            cur.append(ch)
            cur_len = cur_len + 1
        if action == 1:
            cur.append(ch)
            cur_len = cur_len + 1
            state = 1
            prev_state = 1
        if action == 2:
            state = 2
            prev_state = 2
        if action == 3:
            prev_state = state
            state = 4
        if action == 6:
            cur.append(quote)
            cur_len = cur_len + 1
        if action == 7:
            state = 3
        if action == 10:
            cur.append(ch)
            cur_len = cur_len + 1
            state = prev_state
        if action == 4:
            out.append(cur_len)
            fj: int = cur_start
            while fj < len(cur):
                f_elem: c_int64 = cur[fj]
                out.append(f_elem)
                fj = fj + 1
            if cur_len > field_limit:
                return _err_result(1, field_limit)
            cur_start = len(cur)
            cur_len = 0
            state = 0
        if cur_len > field_limit:
            return _err_result(1, field_limit)
        step: int = match action:
            6: 2
            _: 1
        idx = idx + step

    end_err: c_int64 = _end_error_code(state)
    if end_err == 5:
        return _err_result(5, 0)
    if end_err == 4:
        if strict:
            return _err_result(4, 0)
        ends_with_esc: bool = has_escape and len_row > 0 and line_bytes[len_row - 1] == escape
        if not ends_with_esc:
            return _err_result(4, 0)

    out.append(cur_len)
    tj: int = cur_start
    while tj < len(cur):
        tail_elem: c_int64 = cur[tj]
        out.append(tail_elem)
        tj = tj + 1
    if cur_len > field_limit:
        return _err_result(1, field_limit)
    return out


def _list_eq(a: List[c_int64], b: List[c_int64]) -> bool:
    if len(a) != len(b):
        return False
    i: int = 0
    while i < len(a):
        if a[i] != b[i]:
            return False
        i = i + 1
    return True


def check_basic_row() -> bool:
    # a,b,c -> [0, 1, 97, 1, 98, 1, 99]
    res: List[c_int64] = csv_parse_row(
        [97, 44, 98, 44, 99], 44, 34, 0 - 1, True, False, 0, False, 1024
    )
    return _list_eq(res, [0, 1, 97, 1, 98, 1, 99])


def check_quoted_delim_and_doublequote() -> bool:
    # "a,b","c""d" -> ["a,b", "c\"d"]
    row: List[c_int64] = [34, 97, 44, 98, 34, 44, 34, 99, 34, 34, 100, 34]
    res: List[c_int64] = csv_parse_row(
        row, 44, 34, 0 - 1, True, False, 0, False, 1024
    )
    expected: List[c_int64] = [0, 3, 97, 44, 98, 3, 99, 34, 100]
    return _list_eq(res, expected)


def check_skipinitialspace() -> bool:
    # "a, b,  c" with skipinitialspace=True -> ["a", "b", "c"]
    row: List[c_int64] = [97, 44, 32, 98, 44, 32, 32, 99]
    res: List[c_int64] = csv_parse_row(
        row, 44, 34, 0 - 1, True, True, 0, False, 1024
    )
    return _list_eq(res, [0, 1, 97, 1, 98, 1, 99])


def check_quote_none_escapechar() -> bool:
    # a,b\,c,d with quoting=3, escape='\\' -> ["a", "b,c", "d"]
    row: List[c_int64] = [97, 44, 98, 92, 44, 99, 44, 100]
    res: List[c_int64] = csv_parse_row(
        row, 44, 34, 92, True, False, 3, False, 1024
    )
    return _list_eq(res, [0, 1, 97, 3, 98, 44, 99, 1, 100])


def check_unclosed_quote_and_field_limit() -> bool:
    # a,"b -> error 4 (unclosed quote)
    r1: List[c_int64] = csv_parse_row(
        [97, 44, 34, 98], 44, 34, 0 - 1, True, False, 0, False, 1024
    )
    # "abcd" with field_limit=3 -> error 1
    r2: List[c_int64] = csv_parse_row(
        [34, 97, 98, 99, 100, 34], 44, 34, 0 - 1, True, False, 0, False, 3
    )
    # "a"b with strict=True -> error 2
    r3: List[c_int64] = csv_parse_row(
        [34, 97, 34, 98], 44, 34, 0 - 1, True, False, 0, True, 1024
    )
    if len(r1) == 0 or len(r2) == 0 or len(r3) == 0:
        return False
    return r1[0] == 4 and r2[0] == 1 and r3[0] == 2


@lemma
@by("native_decide")
def lemma_csv_basic_row() -> bool:
    return check_basic_row()


@lemma
@by("native_decide")
def lemma_csv_quoted_delim_and_doublequote() -> bool:
    return check_quoted_delim_and_doublequote()


@lemma
@by("native_decide")
def lemma_csv_skipinitialspace() -> bool:
    return check_skipinitialspace()


@lemma
@by("native_decide")
def lemma_csv_quote_none_escapechar() -> bool:
    return check_quote_none_escapechar()


@lemma
@by("native_decide")
def lemma_csv_errors() -> bool:
    return check_unclosed_quote_and_field_limit()


@lemma
@by("native_decide")
def lemma_csv_needs_quote() -> bool:
    return (
        csv_needs_quote([97, 44, 98], 44, 34, [13, 10])
        and not csv_needs_quote([97, 98, 99], 44, 34, [13, 10])
    )
