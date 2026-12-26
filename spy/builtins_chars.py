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
    else:
        if c <= 2047:
            return 2
        else:
            if c <= 65535:
                return 3
            else:
                return 4


def utf8_encode_scalar(c: c_int64) -> List[c_int64]:
    out: List[c_int64] = []
    if c <= 127:
        out.append(c)
        return out
    else:
        if c <= 2047:
            out.append(192 + (c // 64))
            out.append(128 + (c % 64))
            return out
        else:
            if c <= 65535:
                out.append(224 + (c // 4096))
                out.append(128 + ((c // 64) % 64))
                out.append(128 + (c % 64))
                return out
            else:
                out.append(240 + (c // 262144))
                out.append(128 + ((c // 4096) % 64))
                out.append(128 + ((c // 64) % 64))
                out.append(128 + (c % 64))
                return out


def utf8_to_ord(bs: List[c_int64]) -> c_int64:
    err: c_int64 = 0 - 1
    n: int = len(bs)
    if n == 1:
        a0: c_int64 = bs[0]
        if a0 >= 0 and a0 <= 127:
            return a0
        else:
            return err
    else:
        if n == 2:
            b0: c_int64 = bs[0]
            b1: c_int64 = bs[1]
            if b0 >= 194 and b0 <= 223 and b1 >= 128 and b1 <= 191:
                cp2: c_int64 = (b0 - 192) * 64 + (b1 - 128)
                return cp2
            else:
                return err
        else:
            if n == 3:
                c0: c_int64 = bs[0]
                c1: c_int64 = bs[1]
                c2: c_int64 = bs[2]
                if (
                    c0 >= 224
                    and c0 <= 239
                    and c1 >= 128
                    and c1 <= 191
                    and c2 >= 128
                    and c2 <= 191
                ):
                    cp3: c_int64 = (c0 - 224) * 4096 + (c1 - 128) * 64 + (c2 - 128)
                    if cp3 >= 2048:
                        if cp3 < 55296 or cp3 > 57343:
                            return cp3
                        else:
                            return err
                    else:
                        return err
                else:
                    return err
            else:
                if n == 4:
                    d0: c_int64 = bs[0]
                    d1: c_int64 = bs[1]
                    d2: c_int64 = bs[2]
                    d3: c_int64 = bs[3]
                    if (
                        d0 >= 240
                        and d0 <= 244
                        and d1 >= 128
                        and d1 <= 191
                        and d2 >= 128
                        and d2 <= 191
                        and d3 >= 128
                        and d3 <= 191
                    ):
                        cp4: c_int64 = (
                            (d0 - 240) * 262144
                            + (d1 - 128) * 4096
                            + (d2 - 128) * 64
                            + (d3 - 128)
                        )
                        if cp4 >= 65536 and cp4 <= 1114111:
                            return cp4
                        else:
                            return err
                    else:
                        return err
                else:
                    return err


def hex_digit_lower(d: c_int64) -> c_int64:
    ten: c_int64 = 10
    forty8: c_int64 = 48
    eighty7: c_int64 = 87
    if d < ten:
        r1: c_int64 = forty8 + d
        return r1
    else:
        r2: c_int64 = eighty7 + d
        return r2


def int_to_base_bytes(n: c_int64, radix: c_int64) -> List[c_int64]:
    out: List[c_int64] = []
    mag: c_int64 = n
    if n < 0:
        out.append(45)
        mag = -n
    out.append(48)
    if radix == 2:
        out.append(98)
    else:
        if radix == 8:
            out.append(111)
        else:
            out.append(120)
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


def ascii_escape_codepoints(cps: List[c_int64]) -> List[c_int64]:
    out: List[c_int64] = []
    i: int = 0
    while i < len(cps):
        c: c_int64 = cps[i]
        if c == 92:
            out.append(92)
            out.append(92)
        else:
            if c == 9:
                out.append(92)
                out.append(116)
            else:
                if c == 10:
                    out.append(92)
                    out.append(110)
                else:
                    if c == 13:
                        out.append(92)
                        out.append(114)
                    else:
                        if c >= 32 and c <= 126:
                            out.append(c)
                        else:
                            if c >= 0 and c <= 255:
                                out.append(92)
                                out.append(120)
                                hx2: List[c_int64] = hex_padded_digits(c, 2)
                                j2: int = 0
                                while j2 < len(hx2):
                                    out.append(hx2[j2])
                                    j2 = j2 + 1
                            else:
                                if c >= 256 and c <= 65535:
                                    out.append(92)
                                    out.append(117)
                                    hx4: List[c_int64] = hex_padded_digits(c, 4)
                                    j4: int = 0
                                    while j4 < len(hx4):
                                        out.append(hx4[j4])
                                        j4 = j4 + 1
                                else:
                                    out.append(92)
                                    out.append(85)
                                    hx8: List[c_int64] = hex_padded_digits(c, 8)
                                    j8: int = 0
                                    while j8 < len(hx8):
                                        out.append(hx8[j8])
                                        j8 = j8 + 1
        i = i + 1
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
