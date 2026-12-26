# Verified parsing and UTF-8 validation cores for Python core built-ins.

from ctypes import c_int64
from typing import Annotated, List

from py2many.theorem import by, lemma

Radix = Annotated[int, r -> 2 <= r <= 36]
ByteVal = Annotated[int, b -> 0 <= b <= 255]


def is_ascii_ws(code: c_int64) -> bool:
    return (
        code == 32
        or code == 9
        or code == 10
        or code == 13
        or code == 11
        or code == 12
    )


def char_to_digit(code: c_int64, radix: c_int64) -> c_int64:
    err: c_int64 = 0 - 1
    d: c_int64 = err
    if code >= 48 and code <= 57:
        d = code - 48
    else:
        if code >= 65 and code <= 90:
            d = code - 55
        else:
            if code >= 97 and code <= 122:
                d = code - 87
            else:
                return err
    if d < radix:
        return d
    else:
        return err


def _is_prefix_pair(b0: c_int64, b1: c_int64, radix: c_int64) -> bool:
    if b0 != 48:
        return False
    if radix == 16:
        if b1 == 120:
            return True
        if b1 == 88:
            return True
        return False
    if radix == 2:
        if b1 == 98:
            return True
        if b1 == 66:
            return True
        return False
    if radix == 8:
        if b1 == 111:
            return True
        if b1 == 79:
            return True
        return False
    return False


def _is_prefix_char(ch: c_int64) -> bool:
    if ch == 120:
        return True
    if ch == 88:
        return True
    if ch == 98:
        return True
    if ch == 66:
        return True
    if ch == 111:
        return True
    if ch == 79:
        return True
    return False


def parse_int_valid(codes: List[c_int64], radix: c_int64) -> bool:
    n: int = len(codes)
    i: int = 0
    while i < n and is_ascii_ws(codes[i]):
        i = i + 1
    end: int = n
    while end > i and is_ascii_ws(codes[end - 1]):
        end = end - 1
    if i >= end:
        return False
    if codes[i] == 43 or codes[i] == 45:
        i = i + 1
        if i >= end:
            return False
    if i + 1 < end:
        if _is_prefix_pair(codes[i], codes[i + 1], radix):
            i = i + 2
            if i >= end:
                return False
    if codes[i] == 95:
        if i >= 2:
            if codes[i - 2] == 48 and _is_prefix_char(codes[i - 1]):
                i = i + 1
                if i >= end:
                    return False
            else:
                return False
        else:
            return False
    saw_digit: bool = False
    prev_us: bool = False
    while i < end:
        c: c_int64 = codes[i]
        if c == 95:
            if prev_us:
                return False
            prev_us = True
        else:
            d: c_int64 = char_to_digit(c, radix)
            if d < 0:
                return False
            saw_digit = True
            prev_us = False
        i = i + 1
    return saw_digit and not prev_us


def parse_int_radix(codes: List[c_int64], radix: c_int64) -> c_int64:
    n: int = len(codes)
    i: int = 0
    while i < n and is_ascii_ws(codes[i]):
        i = i + 1
    end: int = n
    while end > i and is_ascii_ws(codes[end - 1]):
        end = end - 1
    neg: bool = False
    if i < end and codes[i] == 45:
        neg = True
        i = i + 1
    else:
        if i < end and codes[i] == 43:
            i = i + 1
    if i + 1 < end:
        if _is_prefix_pair(codes[i], codes[i + 1], radix):
            i = i + 2
    acc: c_int64 = 0
    while i < end:
        c: c_int64 = codes[i]
        if c != 95:
            d: c_int64 = char_to_digit(c, radix)
            if d >= 0:
                acc = acc * radix + d
        i = i + 1
    if neg:
        return -acc
    else:
        return acc


def _is_cont(b: c_int64) -> bool:
    return b >= 128 and b <= 191


def validate_utf8(bs: List[c_int64]) -> bool:
    n: int = len(bs)
    i: int = 0
    while i < n:
        b0: c_int64 = bs[i]
        if b0 < 0 or b0 > 255:
            return False
        if b0 <= 127:
            i = i + 1
        else:
            if b0 >= 194 and b0 <= 223:
                if i + 1 >= n or not _is_cont(bs[i + 1]):
                    return False
                i = i + 2
            else:
                if b0 >= 224 and b0 <= 239:
                    if i + 2 >= n:
                        return False
                    c1: c_int64 = bs[i + 1]
                    c2: c_int64 = bs[i + 2]
                    if not _is_cont(c1) or not _is_cont(c2):
                        return False
                    if b0 == 224 and c1 < 160:
                        return False
                    if b0 == 237 and c1 >= 160:
                        return False
                    i = i + 3
                else:
                    if b0 >= 240 and b0 <= 244:
                        if i + 3 >= n:
                            return False
                        d1: c_int64 = bs[i + 1]
                        d2: c_int64 = bs[i + 2]
                        d3: c_int64 = bs[i + 3]
                        if not _is_cont(d1) or not _is_cont(d2) or not _is_cont(d3):
                            return False
                        if b0 == 240 and d1 < 144:
                            return False
                        if b0 == 244 and d1 >= 144:
                            return False
                        i = i + 4
                    else:
                        return False
    return True


def complex_add_re(ar: c_int64, ai: c_int64, br: c_int64, bi: c_int64) -> c_int64:
    return ar + br


def complex_add_im(ar: c_int64, ai: c_int64, br: c_int64, bi: c_int64) -> c_int64:
    return ai + bi


def complex_mul_re(ar: c_int64, ai: c_int64, br: c_int64, bi: c_int64) -> c_int64:
    return ar * br - ai * bi


def complex_mul_im(ar: c_int64, ai: c_int64, br: c_int64, bi: c_int64) -> c_int64:
    return ar * bi + ai * br


# ── Lean 4 verification lemmas ──────────────────────────────────


@lemma
@by("native_decide")
def digit_parsing_cases() -> bool:
    return (
        char_to_digit(48, 10) == 0
        and char_to_digit(57, 10) == 9
        and char_to_digit(65, 16) == 10
        and char_to_digit(102, 16) == 15
        and char_to_digit(103, 16) == (0 - 1)
        and char_to_digit(50, 2) == (0 - 1)
    )


@lemma
@by("native_decide")
def parse_int_examples() -> bool:
    return (
        parse_int_valid([32, 45, 52, 50, 32], 10)
        and parse_int_radix([32, 45, 52, 50, 32], 10) == (0 - 42)
        and parse_int_radix([48, 120, 102, 102], 16) == 255
        and parse_int_radix([49, 95, 48, 48, 48], 10) == 1000
        and parse_int_radix([48, 98, 49, 48, 49, 48], 2) == 10
        and not parse_int_valid([49, 95], 10)
        and not parse_int_valid([95, 49], 10)
        and not parse_int_valid([49, 95, 95, 48], 10)
    )


@lemma
@by("native_decide")
def validate_utf8_cases() -> bool:
    return (
        validate_utf8([65, 66, 67])
        and validate_utf8([195, 169])
        and validate_utf8([226, 130, 172])
        and validate_utf8([240, 159, 152, 128])
        and not validate_utf8([192, 175])
        and not validate_utf8([237, 160, 128])
        and not validate_utf8([244, 144, 128, 128])
        and not validate_utf8([195])
    )


@lemma
@by("native_decide")
def complex_mul_i_squared() -> bool:
    return (
        complex_mul_re(0, 1, 0, 1) == (0 - 1)
        and complex_mul_im(0, 1, 0, 1) == 0
        and complex_add_re(2, 3, 4, 0 - 1) == 6
        and complex_add_im(2, 3, 4, 0 - 1) == 2
    )
