# Verified character, UTF-8, base conversion, and ASCII escape cores.

from ctypes import c_int64
from typing import Annotated, List

from py2many.theorem import by, lemma

UnicodeScalar = Annotated[int, c -> 0 <= c <= 1114111]
ByteVal = Annotated[int, b -> 0 <= b <= 255]
BaseRadix = Annotated[int, r -> r == 2 or r == 8 or r == 16]


def is_valid_unicode(c: c_int64) -> bool:
    return c >= 0 and c <= 1114111


def is_surrogate(c: c_int64) -> bool:
    return c >= 55296 and c <= 57343


def chr_utf8_len(c: UnicodeScalar) -> int:
    if c <= 127:
        return 1
    if c <= 2047:
        return 2
    if c <= 65535:
        return 3
    return 4


def _utf8_tier(c: c_int64) -> int:
    if c <= 127:
        return 1
    if c <= 2047:
        return 2
    if c <= 65535:
        return 3
    return 4


def utf8_encode_scalar(c: c_int64) -> List[c_int64]:
    return match _utf8_tier(c):
        1: [c]
        2: [192 + (c // 64), 128 + (c % 64)]
        3: [224 + (c // 4096), 128 + ((c // 64) % 64), 128 + (c % 64)]
        _: [240 + (c // 262144), 128 + ((c // 4096) % 64), 128 + ((c // 64) % 64), 128 + (c % 64)]


def _is_cont(b: c_int64) -> bool:
    return b >= 128 and b <= 191


def _utf8_dec1(a0: c_int64) -> c_int64:
    return a0 if a0 >= 0 and a0 <= 127 else 0 - 1


def _utf8_dec2(b0: c_int64, b1: c_int64) -> c_int64:
    err: c_int64 = 0 - 1
    if b0 >= 194 and b0 <= 223 and _is_cont(b1):
        cp: c_int64 = (b0 - 192) * 64 + (b1 - 128)
        return cp
    return err


def _utf8_dec3(c0: c_int64, c1: c_int64, c2: c_int64) -> c_int64:
    err: c_int64 = 0 - 1
    if not (c0 >= 224 and c0 <= 239 and _is_cont(c1) and _is_cont(c2)):
        return err
    cp: c_int64 = (c0 - 224) * 4096 + (c1 - 128) * 64 + (c2 - 128)
    if cp < 2048:
        return err
    if cp >= 55296 and cp <= 57343:
        return err
    return cp


def _utf8_dec4(d0: c_int64, d1: c_int64, d2: c_int64, d3: c_int64) -> c_int64:
    err: c_int64 = 0 - 1
    if not (d0 >= 240 and d0 <= 244 and _is_cont(d1) and _is_cont(d2) and _is_cont(d3)):
        return err
    cp: c_int64 = (d0 - 240) * 262144 + (d1 - 128) * 4096 + (d2 - 128) * 64 + (d3 - 128)
    if cp >= 65536 and cp <= 1114111:
        return cp
    return err


def utf8_to_ord(bs: List[c_int64]) -> c_int64:
    return match len(bs):
        1: _utf8_dec1(bs[0])
        2: _utf8_dec2(bs[0], bs[1])
        3: _utf8_dec3(bs[0], bs[1], bs[2])
        4: _utf8_dec4(bs[0], bs[1], bs[2], bs[3])
        _: 0 - 1


def hex_digit_lower(d: c_int64) -> c_int64:
    return 48 + d if d < 10 else 87 + d


def int_to_base_bytes(n: c_int64, radix: c_int64) -> List[c_int64]:
    out: List[c_int64] = []
    mag: c_int64 = n
    if n < 0:
        out.append(45)
        mag = -n
    out.append(48)
    base_ch: c_int64 = match radix:
        2: 98
        8: 111
        _: 120
    out.append(base_ch)
    if mag == 0:
        out.append(48)
        return out
    digits: List[c_int64] = []
    while mag > 0:
        d: c_int64 = mag % radix
        digits.append(hex_digit_lower(d))
        mag = mag // radix
    i: int = len(digits)
    while i > 0:
        i = i - 1
        out.append(digits[i])
    return out


def hex_padded_digits(val: c_int64, width: int) -> List[c_int64]:
    res: List[c_int64] = []
    shift: int = width
    while shift > 0:
        shift = shift - 1
        div: c_int64 = 1
        k: int = 0
        while k < shift:
            div = div * 16
            k = k + 1
        d: c_int64 = (val // div) % 16
        res.append(hex_digit_lower(d))
    return res


def _hex_tier(c: c_int64) -> int:
    if c >= 0 and c <= 255:
        return 1
    if c >= 256 and c <= 65535:
        return 2
    return 3


def _hex_escape(c: c_int64) -> List[c_int64]:
    tier: int = _hex_tier(c)
    esc_ch: c_int64 = match tier:
        1: 120
        2: 117
        _: 85
    width: int = match tier:
        1: 2
        2: 4
        _: 8
    out: List[c_int64] = [92, esc_ch]
    for d in hex_padded_digits(c, width):
        out.append(d)
    return out


def ascii_escape_codepoint(c: c_int64) -> List[c_int64]:
    return match c:
        '\\': [92, 92]
        '\t': [92, 116]
        '\n': [92, 110]
        13: [92, 114]
        _: [c] if c >= 32 and c <= 126 else _hex_escape(c)


def ascii_escape_codepoints(cps: List[c_int64]) -> List[c_int64]:
    out: List[c_int64] = []
    for c in cps:
        for b in ascii_escape_codepoint(c):
            out.append(b)
    return out


# ── Lean 4 verification lemmas ──────────────────────────────────


@lemma
@by("native_decide")
def unicode_bounds_check() -> bool:
    return (
        is_valid_unicode(0)
        and is_valid_unicode(65)
        and is_valid_unicode(1114111)
        and not is_valid_unicode(0 - 1)
        and not is_valid_unicode(1114112)
        and is_surrogate(55296)
        and is_surrogate(57343)
        and not is_surrogate(65)
    )


@lemma
@by("native_decide")
def utf8_len_tiers() -> bool:
    return (
        chr_utf8_len(65) == 1
        and chr_utf8_len(233) == 2
        and chr_utf8_len(8364) == 3
        and chr_utf8_len(128512) == 4
    )


@lemma
@by("native_decide")
def utf8_roundtrip_all_tiers() -> bool:
    return (
        utf8_to_ord(utf8_encode_scalar(65)) == 65
        and utf8_to_ord(utf8_encode_scalar(233)) == 233
        and utf8_to_ord(utf8_encode_scalar(8364)) == 8364
        and utf8_to_ord(utf8_encode_scalar(128512)) == 128512
        and utf8_to_ord([237, 160, 128]) == (0 - 1)
    )


@lemma
@by("native_decide")
def int_to_base_examples() -> bool:
    return (
        int_to_base_bytes(0, 2) == [48, 98, 48]
        and int_to_base_bytes(42, 8) == [48, 111, 53, 50]
        and int_to_base_bytes(0 - 255, 16) == [45, 48, 120, 102, 102]
    )


@lemma
@by("native_decide")
def ascii_escape_examples() -> bool:
    return (
        ascii_escape_codepoints([10]) == [92, 110]
        and ascii_escape_codepoints([233]) == [92, 120, 101, 57]
        and ascii_escape_codepoints([65, 66]) == [65, 66]
    )
