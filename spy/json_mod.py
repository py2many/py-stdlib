# Verified RFC 8259 JSON lexer, validator, and string escaper cores.

from ctypes import c_int64
from typing import Annotated, List

from py2many.theorem import by, lemma

ByteVal = Annotated[int, b -> 0 <= b <= 255]
Depth = Annotated[int, d -> 0 <= d <= 512]


def is_json_ws(b: c_int64) -> bool:
    return match b:
        32: True
        9: True
        10: True
        13: True
        _: False


def is_ascii_digit(b: c_int64) -> bool:
    return b >= 48 and b <= 57


def is_hex_digit(b: c_int64) -> bool:
    if b >= 48 and b <= 57:
        return True
    if b >= 65 and b <= 70:
        return True
    if b >= 97 and b <= 102:
        return True
    return False


def hex_digit_val(b: c_int64) -> c_int64:
    err: c_int64 = 0 - 1
    if b >= 48 and b <= 57:
        return b - 48
    if b >= 65 and b <= 70:
        return b - 55
    if b >= 97 and b <= 102:
        return b - 87
    return err


def to_hex_byte(n: c_int64) -> c_int64:
    v: c_int64 = n % 16
    if v < 0:
        v = v + 16
    if v < 10:
        return 48 + v
    return 87 + v


def skip_ws(data: List[c_int64], pos: int) -> int:
    n: int = len(data)
    i: int = pos
    while i < n and is_json_ws(data[i]):
        i = i + 1
    return i


def _utf8_bytes(cp: c_int64) -> List[c_int64]:
    if cp < 0x80:
        return [cp]
    if cp < 0x800:
        return [0xC0 + (cp // 64), 0x80 + (cp % 64)]
    if cp < 0x10000:
        return [0xE0 + (cp // 4096), 0x80 + ((cp // 64) % 64), 0x80 + (cp % 64)]
    return [0xF0 + (cp // 262144), 0x80 + ((cp // 4096) % 64), 0x80 + ((cp // 64) % 64), 0x80 + (cp % 64)]


def _escape_control_byte(b: c_int64) -> List[c_int64]:
    if b >= 0 and b < 32:
        return [92, 117, 48, 48, to_hex_byte(b // 16), to_hex_byte(b % 16)]
    return [b]


def escape_json_byte(b: c_int64) -> List[c_int64]:
    return match b:
        '"': [92, 34]
        '\\': [92, 92]
        8: [92, 98]
        12: [92, 102]
        10: [92, 110]
        13: [92, 114]
        9: [92, 116]
        _: _escape_control_byte(b)


def escape_json_bytes(data: List[c_int64]) -> List[c_int64]:
    out: List[c_int64] = []
    for b in data:
        for e in escape_json_byte(b):
            out.append(e)
    return out


def _parse_hex4(data: List[c_int64], pos: int) -> c_int64:
    err: c_int64 = 0 - 1
    if pos + 4 > len(data):
        return err
    d0: c_int64 = hex_digit_val(data[pos])
    d1: c_int64 = hex_digit_val(data[pos + 1])
    d2: c_int64 = hex_digit_val(data[pos + 2])
    d3: c_int64 = hex_digit_val(data[pos + 3])
    if d0 < 0 or d1 < 0 or d2 < 0 or d3 < 0:
        return err
    return d0 * 4096 + d1 * 256 + d2 * 16 + d3


def _simple_escape_byte(nxt: c_int64) -> c_int64:
    err: c_int64 = 0 - 1
    return match nxt:
        '"': 34
        '\\': 92
        '/': 47
        'b': 8
        'f': 12
        'n': 10
        'r': 13
        't': 9
        _: err


def _is_u_byte(b: c_int64) -> bool:
    return match b:
        'u': True
        _: False


def _surrogate_codepoint(data: List[c_int64], pos: int, high: c_int64) -> c_int64:
    err: c_int64 = 0 - 1
    if high < 0xD800 or high > 0xDBFF:
        return err
    if pos + 12 > len(data):
        return err
    if data[pos + 6] != 92 or data[pos + 7] != 117:
        return err
    low: c_int64 = _parse_hex4(data, pos + 8)
    if low < 0xDC00 or low > 0xDFFF:
        return err
    return 0x10000 + (high - 0xD800) * 1024 + (low - 0xDC00)


def unescape_json_bytes(data: List[c_int64]) -> List[c_int64]:
    out: List[c_int64] = []
    n: int = len(data)
    i: int = 0
    while i < n:
        b: c_int64 = data[i]
        if b != 92 or i + 1 >= n:
            out.append(b)
            i = i + 1
            continue
        nxt: c_int64 = data[i + 1]
        simple: c_int64 = _simple_escape_byte(nxt)
        if simple >= 0:
            out.append(simple)
            i = i + 2
            continue
        if not _is_u_byte(nxt):
            out.append(b)
            i = i + 1
            continue
        cp: c_int64 = _parse_hex4(data, i + 2)
        if cp < 0:
            out.append(b)
            i = i + 1
            continue
        pair_cp: c_int64 = _surrogate_codepoint(data, i, cp)
        step: int = 6
        full_cp: c_int64 = cp
        if pair_cp >= 0:
            full_cp = pair_cp
            step = 12
        for ub in _utf8_bytes(full_cp):
            out.append(ub)
        i = i + step
    return out


def _scan_digits(data: List[c_int64], start: int) -> int:
    n: int = len(data)
    i: int = start
    while i < n and is_ascii_digit(data[i]):
        i = i + 1
    return i


def _is_minus(b: c_int64) -> bool:
    return match b:
        '-': True
        _: False


def _is_zero(b: c_int64) -> bool:
    return match b:
        '0': True
        _: False


def _is_dot(b: c_int64) -> bool:
    return match b:
        '.': True
        _: False


def _is_exp(b: c_int64) -> bool:
    return match b:
        'e': True
        'E': True
        _: False


def _is_sign(b: c_int64) -> bool:
    return match b:
        '+': True
        '-': True
        _: False


def validate_json_number(data: List[c_int64], start: int) -> int:
    """Validate an RFC 8259 JSON number starting at `start`.

    Returns the exclusive end index (>= start + 1 >= 1) on success, or 0 on error.
    """
    err: int = 0
    n: int = len(data)
    i: int = start
    if i >= n:
        return err
    if _is_minus(data[i]):
        i = i + 1
        if i >= n:
            return err
    d_int: c_int64 = data[i]
    lead_zero: bool = _is_zero(d_int)
    if lead_zero:
        i = i + 1
        if i < n and is_ascii_digit(data[i]):
            return err
    if not lead_zero:
        if d_int < 49 or d_int > 57:
            return err
        i = _scan_digits(data, i + 1)
    if i < n and _is_dot(data[i]):
        i = i + 1
        if i >= n or not is_ascii_digit(data[i]):
            return err
        i = _scan_digits(data, i)
    if i < n and _is_exp(data[i]):
        i = i + 1
        if i >= n:
            return err
        if _is_sign(data[i]):
            i = i + 1
            if i >= n:
                return err
        if not is_ascii_digit(data[i]):
            return err
        i = _scan_digits(data, i)
    return i


def _is_valid_escape(b: c_int64) -> bool:
    return match b:
        '"': True
        '\\': True
        '/': True
        'b': True
        'f': True
        'n': True
        'r': True
        't': True
        _: False


def _validate_escape_len(data: List[c_int64], pos: int) -> int:
    if pos + 1 >= len(data):
        return 0
    nxt: c_int64 = data[pos + 1]
    if _is_valid_escape(nxt):
        return 2
    if not _is_u_byte(nxt):
        return 0
    if _parse_hex4(data, pos + 2) < 0:
        return 0
    return 6


def validate_json_string(data: List[c_int64], start: int) -> int:
    """Validate an RFC 8259 JSON string starting at opening quote `start`.

    Returns the exclusive end index (>= start + 2 >= 2) on success, or 0 on error.
    """
    err: int = 0
    n: int = len(data)
    if start >= n or data[start] != 34:
        return err
    i: int = start + 1
    while i < n:
        b: c_int64 = data[i]
        if b == 34:
            return i + 1
        if b == 92:
            esc_len: int = _validate_escape_len(data, i)
            if esc_len == 0:
                return err
            i = i + esc_len
            continue
        if b >= 0 and b < 32:
            return err
        i = i + 1
    return err


def _match_literal4(
    data: List[c_int64], pos: int, c0: c_int64, c1: c_int64, c2: c_int64, c3: c_int64
) -> bool:
    if pos + 4 > len(data):
        return False
    if data[pos] != c0:
        return False
    if data[pos + 1] != c1:
        return False
    if data[pos + 2] != c2:
        return False
    if data[pos + 3] != c3:
        return False
    return True


def _match_false(data: List[c_int64], pos: int) -> bool:
    if pos + 5 > len(data):
        return False
    if data[pos] != 102:
        return False
    if data[pos + 1] != 97:
        return False
    if data[pos + 2] != 108:
        return False
    if data[pos + 3] != 115:
        return False
    if data[pos + 4] != 101:
        return False
    return True


def _stack_push(xs: List[c_int64], val: c_int64) -> List[c_int64]:
    out: List[c_int64] = []
    for x in xs:
        out.append(x)
    out.append(val)
    return out


def _stack_drop_last(xs: List[c_int64]) -> List[c_int64]:
    out: List[c_int64] = []
    n: int = len(xs)
    i: int = 0
    while i + 1 < n:
        out.append(xs[i])
        i = i + 1
    return out


def _json_value_kind(b: c_int64) -> int:
    return match b:
        '{': 1
        '[': 2
        '"': 3
        't': 4
        'f': 5
        'n': 6
        '-': 7
        _: 0


def _after_value_state(stack: List[c_int64]) -> int:
    if len(stack) == 0:
        return 8
    top_k: c_int64 = stack[len(stack) - 1]
    return match top_k:
        1: 5
        _: 7


def _scalar_value_end(data: List[c_int64], pos: int, b: c_int64, vkind: int) -> int:
    if vkind == 3:
        return validate_json_string(data, pos)
    if vkind == 4:
        if _match_literal4(data, pos, 116, 114, 117, 101):
            return pos + 4
        return 0
    if vkind == 5:
        if _match_false(data, pos):
            return pos + 5
        return 0
    if vkind == 6:
        if _match_literal4(data, pos, 110, 117, 108, 108):
            return pos + 4
        return 0
    if vkind == 7 or is_ascii_digit(b):
        return validate_json_number(data, pos)
    return 0


def _container_open_state(vkind: int) -> int:
    return match vkind:
        1: 1
        _: 6


def json_validate(data: List[c_int64]) -> bool:
    n: int = len(data)
    pos: int = skip_ws(data, 0)
    if pos >= n:
        return False
    # Frame stack holds container kinds: 1 = object, 2 = array
    stack: List[c_int64] = []
    # State codes:
    # 0 = expect value (top-level or inside array after comma)
    # 1 = expect key or '}' (empty object)
    # 2 = expect key (object after comma)
    # 3 = expect ':'
    # 4 = expect value (object after ':')
    # 5 = expect ',' or '}'
    # 6 = expect value or ']' (empty array)
    # 7 = expect ',' or ']'
    # 8 = expect EOF
    state: int = 0
    while pos < n:
        pos = skip_ws(data, pos)
        if pos >= n:
            return state == 8
        b: c_int64 = data[pos]
        if state == 8:
            return False
        do_pop: bool = False
        if state == 1:
            if b == 125:
                do_pop = True
            if b != 125:
                if b != 34:
                    return False
                end_s: int = validate_json_string(data, pos)
                if end_s == 0:
                    return False
                pos = end_s
                state = 3
                continue
        if state == 2:
            if b != 34:
                return False
            end_k: int = validate_json_string(data, pos)
            if end_k == 0:
                return False
            pos = end_k
            state = 3
            continue
        if state == 3:
            if b != 58:
                return False
            pos = pos + 1
            state = 4
            continue
        if state == 5:
            if b == 44:
                pos = pos + 1
                state = 2
                continue
            if b != 125:
                return False
            do_pop = True
        if state == 7:
            if b == 44:
                pos = pos + 1
                state = 0
                continue
            if b != 93:
                return False
            do_pop = True
        if state == 6 and b == 93:
            do_pop = True
        if do_pop:
            next_stack: List[c_int64] = []
            slen: int = len(stack)
            si: int = 0
            while si + 1 < slen:
                next_stack.append(stack[si])
                si = si + 1
            stack = next_stack
            if len(stack) == 0:
                state = 8
            if len(stack) > 0:
                pop_top: c_int64 = stack[len(stack) - 1]
                state = match pop_top:
                    1: 5
                    _: 7
            pos = pos + 1
            continue
        # Expecting a JSON value (state 0, 4, or 6)
        vkind: int = _json_value_kind(b)
        if vkind == 1 or vkind == 2:
            if len(stack) >= 512:
                return False
            push_k: c_int64 = match vkind:
                1: 1
                _: 2
            stack.append(push_k)
            pos = pos + 1
            state = _container_open_state(vkind)
            continue
        end_v: int = _scalar_value_end(data, pos, b, vkind)
        if end_v == 0:
            return False
        pos = end_v
        state = _after_value_state(stack)
    return state == 8


def _list_eq(a: List[c_int64], b: List[c_int64]) -> bool:
    if len(a) != len(b):
        return False
    i: int = 0
    while i < len(a):
        if a[i] != b[i]:
            return False
        i = i + 1
    return True


def check_escape_unescape_roundtrip() -> bool:
    # "a\"b\\c\n\t\r\b\f\x01"
    raw: List[c_int64] = [97, 34, 98, 92, 99, 10, 9, 13, 8, 12, 1]
    esc: List[c_int64] = escape_json_bytes(raw)
    rt: List[c_int64] = unescape_json_bytes(esc)
    return _list_eq(raw, rt)


def check_valid_json_docs() -> bool:
    # {}
    if not json_validate([123, 125]):
        return False
    # []
    if not json_validate([91, 93]):
        return False
    # {"a": [1, true, null, "hi\n"]}
    doc: List[c_int64] = [
        123, 34, 97, 34, 58, 32, 91, 49, 44, 32,
        116, 114, 117, 101, 44, 32,
        110, 117, 108, 108, 44, 32,
        34, 104, 105, 92, 110, 34, 93, 125,
    ]
    return json_validate(doc)


def check_invalid_json_docs() -> bool:
    # Trailing comma: [1,]
    if json_validate([91, 49, 44, 93]):
        return False
    # Unquoted key: {a:1}
    if json_validate([123, 97, 58, 49, 125]):
        return False
    # Bad number: 01
    if json_validate([48, 49]):
        return False
    # Bad number: 1.
    if json_validate([49, 46]):
        return False
    # Trailing comma in object: {"a":1,}
    if json_validate([123, 34, 97, 34, 58, 49, 44, 125]):
        return False
    # Empty
    if json_validate([]):
        return False
    return True


@lemma
@by("native_decide")
def lemma_skip_ws() -> bool:
    # " \t\r\n42" -> index 4
    return skip_ws([32, 9, 13, 10, 52, 50], 0) == 4


@lemma
@by("native_decide")
def lemma_escape_unescape_roundtrip() -> bool:
    return check_escape_unescape_roundtrip()


@lemma
@by("native_decide")
def lemma_valid_json_docs() -> bool:
    return check_valid_json_docs()


@lemma
@by("native_decide")
def lemma_invalid_json_docs() -> bool:
    return check_invalid_json_docs()


@lemma
@by("native_decide")
def lemma_validate_number() -> bool:
    # "-12.34e+5" -> 9, "01" -> 0 (invalid)
    return (
        validate_json_number([45, 49, 50, 46, 51, 52, 101, 43, 53], 0) == 9
        and validate_json_number([48, 49], 0) == 0
    )
