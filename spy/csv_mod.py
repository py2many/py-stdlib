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
    n: int = len(xs)
    i: int = 0
    while i < n:
        if xs[i] == target:
            return True
        i = i + 1
    return False


def csv_needs_quote(
    field_bytes: List[c_int64],
    delim: c_int64,
    quote: c_int64,
    lineterminator_bytes: List[c_int64],
) -> bool:
    n: int = len(field_bytes)
    i: int = 0
    while i < n:
        c: c_int64 = field_bytes[i]
        if c == delim:
            return True
        if quote >= 0 and c == quote:
            return True
        if _contains_code(lineterminator_bytes, c):
            return True
        i = i + 1
    return False


def _list_len_i64(xs: List[c_int64]) -> c_int64:
    total: c_int64 = 0
    one: c_int64 = 1
    i: int = 0
    n: int = len(xs)
    while i < n:
        total = total + one
        i = i + 1
    return total


def _flush_field(
    out: List[c_int64], field: List[c_int64], flen: c_int64
) -> List[c_int64]:
    res: List[c_int64] = []
    i: int = 0
    olen: int = len(out)
    while i < olen:
        res.append(out[i])
        i = i + 1
    res.append(flen)
    j: int = 0
    n: int = len(field)
    while j < n:
        res.append(field[j])
        j = j + 1
    return res


def _err_result(code: c_int64, detail: c_int64) -> List[c_int64]:
    res: List[c_int64] = []
    res.append(code)
    res.append(detail)
    return res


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
    quote_enabled: bool = match quoting:
        3: False
        _: True
    esc_without_quote: bool = match quoting:
        3: True
        _: not has_quote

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
    fj: int = 0

    while idx < len_row:
        ch: c_int64 = line_bytes[idx]
        do_flush: bool = False
        step: int = 1
        match state:
            0:
                cur_start = len(cur)
                cur_len = 0
                if skipinitialspace and csv_is_ws(ch):
                    idx = idx + 1
                    continue
                if has_quote and ch == quote:
                    match quoting:
                        3:
                            if has_escape and ch == escape:
                                prev_state = 1
                                state = 4
                            elif ch == delim:
                                do_flush = True
                            else:
                                cur.append(ch)
                                cur_len = cur_len + 1
                                state = 1
                                prev_state = 1
                        _:
                            if quote_enabled:
                                state = 2
                                prev_state = 2
                elif has_escape and ch == escape:
                    prev_state = 1
                    state = 4
                elif ch == delim:
                    do_flush = True
                else:
                    cur.append(ch)
                    cur_len = cur_len + 1
                    state = 1
                    prev_state = 1
            1:
                is_esc_in_field: bool = False
                if has_escape and ch == escape:
                    is_esc_in_field = esc_without_quote
                if is_esc_in_field:
                    prev_state = 1
                    state = 4
                elif ch == delim:
                    do_flush = True
                else:
                    cur.append(ch)
                    cur_len = cur_len + 1
            2:
                if has_escape and ch == escape:
                    prev_state = 2
                    state = 4
                else:
                    is_dq: bool = False
                    if has_quote and ch == quote:
                        if doublequote and idx + 1 < len_row:
                            if line_bytes[idx + 1] == quote:
                                is_dq = True
                    if is_dq:
                        cur.append(quote)
                        cur_len += 1
                        step = 2
                    elif has_quote and ch == quote:
                        state = 3
                    else:
                        cur.append(ch)
                        cur_len = cur_len + 1
            3:
                if ch == delim:
                    do_flush = True
                elif csv_is_ws(ch):
                    step = 1
                else:
                    if strict:
                        return _err_result(2, quote)
                    return _err_result(3, ch)
            _:
                # ESCAPE state
                cur.append(ch)
                cur_len = cur_len + 1
                state = prev_state

        if do_flush:
            out.append(cur_len)
            fj = cur_start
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
        idx = idx + step

    end_err: c_int64 = match state:
        2: 4
        4: 5
        _: 0
    match end_err:
        4:
            if strict:
                return _err_result(4, 0)
            ends_with_esc: bool = False
            if has_escape and len_row > 0:
                if line_bytes[len_row - 1] == escape:
                    ends_with_esc = True
            if not ends_with_esc:
                return _err_result(4, 0)
        5:
            return _err_result(5, 0)
        _:
            pass

    out.append(cur_len)
    fj = cur_start
    while fj < len(cur):
        tail_elem: c_int64 = cur[fj]
        out.append(tail_elem)
        fj = fj + 1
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
    if len(r1) == 0:
        return False
    if len(r2) == 0:
        return False
    if len(r3) == 0:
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
