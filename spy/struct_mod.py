# Verified struct format parser, alignment calculator, and integer byte codecs.

from ctypes import c_int64, c_uint64
from typing import Annotated, List

from py2many.theorem import by, lemma

ByteVal = Annotated[int, b -> 0 <= b <= 255]
AlignVal = Annotated[int, a -> a >= 1]
EndianMode = Annotated[int, m -> 0 <= m <= 4]


def is_struct_ws(ch: c_uint64) -> bool:
    # ASCII whitespace: ' ' (32), '\t' (9), '\n' (10), '\v' (11), '\f' (12), '\r' (13)
    return match ch:
        32: True
        9: True
        10: True
        11: True
        12: True
        13: True
        _: False


def parse_endian_mode(ch: c_uint64) -> c_int64:
    # 0='@', 1='=', 2='<', 3='>', 4='!', -1=not a byte-order prefix
    zero: c_int64 = 0
    one: c_int64 = 1
    two: c_int64 = 2
    three: c_int64 = 3
    four: c_int64 = 4
    neg1: c_int64 = zero - one
    return match ch:
        64: zero
        61: one
        60: two
        62: three
        33: four
        _: neg1


def field_size(ch: c_uint64, native_long: c_int64) -> c_int64:
    # Returns byte size of a single format character, or 0 if invalid.
    z: c_int64 = 0
    s1: c_int64 = 1
    s2: c_int64 = 2
    s4: c_int64 = 4
    s8: c_int64 = 8
    return match ch:
        120: s1
        99: s1
        98: s1
        66: s1
        63: s1
        104: s2
        72: s2
        105: s4
        73: s4
        108: native_long
        76: native_long
        113: s8
        81: s8
        102: s4
        100: s8
        115: s1
        112: s1
        _: z


def field_align(ch: c_uint64, native_mode: bool, native_long: c_int64) -> c_int64:
    z: c_int64 = 0
    s1: c_int64 = 1
    s2: c_int64 = 2
    s4: c_int64 = 4
    s8: c_int64 = 8
    if not native_mode:
        return s1
    return match ch:
        120: s1
        99: s1
        98: s1
        66: s1
        63: s1
        115: s1
        112: s1
        104: s2
        72: s2
        105: s4
        73: s4
        108: native_long
        76: native_long
        113: s8
        81: s8
        102: s4
        100: s8
        _: z


def align_offset(offset: c_int64, align: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    if align <= one:
        return offset
    rem: c_int64 = offset % align
    if rem == zero:
        return offset
    return offset + (align - rem)


def is_ascii_digit(ch: c_uint64) -> bool:
    return ch >= 48 and ch <= 57


def struct_calcsize_bytes(fmt: List[c_uint64], native_long: c_int64) -> c_int64:
    zero: c_int64 = 0
    one: c_int64 = 1
    four: c_int64 = 4
    eight: c_int64 = 8
    ten: c_int64 = 10
    neg1: c_int64 = zero - one
    n: int = len(fmt)
    if n == 0:
        return zero
    if native_long != four and native_long != eight:
        return neg1
    i: int = 0
    mode: c_int64 = zero
    first_ch: c_uint64 = fmt[i]
    parsed_mode: c_int64 = parse_endian_mode(first_ch)
    if parsed_mode >= zero:
        mode = parsed_mode
        i = i + 1
    native_mode: bool = mode == zero
    long_sz: c_int64 = native_long if native_mode else four
    total: c_int64 = zero
    count: c_int64 = zero
    has_count: bool = False
    while i < n:
        ch: c_uint64 = fmt[i]
        if is_struct_ws(ch):
            i = i + 1
            continue
        if is_ascii_digit(ch):
            d: c_int64 = zero
            # Convert digit byte via match so signed/unsigned types stay clean.
            d = match ch:
                48: 0
                49: 1
                50: 2
                51: 3
                52: 4
                53: 5
                54: 6
                55: 7
                56: 8
                _: 9
            count = count * ten + d
            has_count = True
            i = i + 1
            continue
        sz: c_int64 = field_size(ch, long_sz)
        if sz == zero:
            return neg1
        al: c_int64 = field_align(ch, native_mode, long_sz)
        if al <= zero:
            return neg1
        rep: c_int64 = count if has_count else one
        count = zero
        has_count = False
        total = align_offset(total, al)
        total = total + rep * sz
        i = i + 1
    if has_count:
        return neg1
    return total


def _mask_u8(x: c_uint64) -> c_uint64:
    return x & 255


def pack_u16_le(v: c_uint64) -> List[c_uint64]:
    return [_mask_u8(v), _mask_u8(v >> 8)]


def pack_u16_be(v: c_uint64) -> List[c_uint64]:
    return [_mask_u8(v >> 8), _mask_u8(v)]


def unpack_u16_le(bs: List[c_uint64], offset: int) -> c_uint64:
    b0: c_uint64 = _mask_u8(bs[offset])
    b1: c_uint64 = _mask_u8(bs[offset + 1])
    return b0 | (b1 << 8)


def unpack_u16_be(bs: List[c_uint64], offset: int) -> c_uint64:
    b0: c_uint64 = _mask_u8(bs[offset])
    b1: c_uint64 = _mask_u8(bs[offset + 1])
    return (b0 << 8) | b1


def pack_u32_le(v: c_uint64) -> List[c_uint64]:
    return [
        _mask_u8(v),
        _mask_u8(v >> 8),
        _mask_u8(v >> 16),
        _mask_u8(v >> 24),
    ]


def pack_u32_be(v: c_uint64) -> List[c_uint64]:
    return [
        _mask_u8(v >> 24),
        _mask_u8(v >> 16),
        _mask_u8(v >> 8),
        _mask_u8(v),
    ]


def unpack_u32_le(bs: List[c_uint64], offset: int) -> c_uint64:
    b0: c_uint64 = _mask_u8(bs[offset])
    b1: c_uint64 = _mask_u8(bs[offset + 1])
    b2: c_uint64 = _mask_u8(bs[offset + 2])
    b3: c_uint64 = _mask_u8(bs[offset + 3])
    return b0 | (b1 << 8) | (b2 << 16) | (b3 << 24)


def unpack_u32_be(bs: List[c_uint64], offset: int) -> c_uint64:
    b0: c_uint64 = _mask_u8(bs[offset])
    b1: c_uint64 = _mask_u8(bs[offset + 1])
    b2: c_uint64 = _mask_u8(bs[offset + 2])
    b3: c_uint64 = _mask_u8(bs[offset + 3])
    return (b0 << 24) | (b1 << 16) | (b2 << 8) | b3


def pack_u64_le(v: c_uint64) -> List[c_uint64]:
    return [
        _mask_u8(v),
        _mask_u8(v >> 8),
        _mask_u8(v >> 16),
        _mask_u8(v >> 24),
        _mask_u8(v >> 32),
        _mask_u8(v >> 40),
        _mask_u8(v >> 48),
        _mask_u8(v >> 56),
    ]


def pack_u64_be(v: c_uint64) -> List[c_uint64]:
    return [
        _mask_u8(v >> 56),
        _mask_u8(v >> 48),
        _mask_u8(v >> 40),
        _mask_u8(v >> 32),
        _mask_u8(v >> 24),
        _mask_u8(v >> 16),
        _mask_u8(v >> 8),
        _mask_u8(v),
    ]


def unpack_u64_le(bs: List[c_uint64], offset: int) -> c_uint64:
    b0: c_uint64 = _mask_u8(bs[offset])
    b1: c_uint64 = _mask_u8(bs[offset + 1])
    b2: c_uint64 = _mask_u8(bs[offset + 2])
    b3: c_uint64 = _mask_u8(bs[offset + 3])
    b4: c_uint64 = _mask_u8(bs[offset + 4])
    b5: c_uint64 = _mask_u8(bs[offset + 5])
    b6: c_uint64 = _mask_u8(bs[offset + 6])
    b7: c_uint64 = _mask_u8(bs[offset + 7])
    return (
        b0
        | (b1 << 8)
        | (b2 << 16)
        | (b3 << 24)
        | (b4 << 32)
        | (b5 << 40)
        | (b6 << 48)
        | (b7 << 56)
    )


def unpack_u64_be(bs: List[c_uint64], offset: int) -> c_uint64:
    b0: c_uint64 = _mask_u8(bs[offset])
    b1: c_uint64 = _mask_u8(bs[offset + 1])
    b2: c_uint64 = _mask_u8(bs[offset + 2])
    b3: c_uint64 = _mask_u8(bs[offset + 3])
    b4: c_uint64 = _mask_u8(bs[offset + 4])
    b5: c_uint64 = _mask_u8(bs[offset + 5])
    b6: c_uint64 = _mask_u8(bs[offset + 6])
    b7: c_uint64 = _mask_u8(bs[offset + 7])
    return (
        (b0 << 56)
        | (b1 << 48)
        | (b2 << 40)
        | (b3 << 32)
        | (b4 << 24)
        | (b5 << 16)
        | (b6 << 8)
        | b7
    )


def u8_to_i8(v: c_int64) -> c_int64:
    m: c_int64 = v & 255
    half: c_int64 = 128
    full: c_int64 = 256
    return m - full if m >= half else m


def u16_to_i16(v: c_int64) -> c_int64:
    half: c_int64 = 32768
    full: c_int64 = 65536
    m: c_int64 = v % full
    return m - full if m >= half else m


def u32_to_i32(v: c_int64) -> c_int64:
    one: c_int64 = 1
    half: c_int64 = one << 31
    full: c_int64 = one << 32
    m: c_int64 = v % full
    return m - full if m >= half else m


# ── Lean 4 verification lemmas ──────────────────────────────────


@lemma
@by("native_decide")
def lemma_calcsize_native_alignment() -> bool:
    # 'bhi' -> b(0), pad(1), h(2..4), i(4..8) = 8
    # 'bqi' -> b(0), pad(1..8), q(8..16), i(16..20) = 20
    # 'ib'  -> i(0..4), b(4..5) = 5 (no trailing padding)
    # 'bd'  -> b(0), pad(1..8), d(8..16) = 16
    # 'l'   -> 8 on LP64, 4 on LLP64
    return (
        struct_calcsize_bytes([], 8) == 0
        and struct_calcsize_bytes([98, 104, 105], 8) == 8
        and struct_calcsize_bytes([98, 113, 105], 8) == 20
        and struct_calcsize_bytes([105, 98], 8) == 5
        and struct_calcsize_bytes([98, 100], 8) == 16
        and struct_calcsize_bytes([108], 8) == 8
        and struct_calcsize_bytes([108], 4) == 4
        and struct_calcsize_bytes([64, 32, 51, 104], 8) == 6
        and struct_calcsize_bytes([49, 48, 112], 8) == 10
        and struct_calcsize_bytes([48, 105], 8) == 0
        and struct_calcsize_bytes([98, 48, 105], 8) == 4
        and struct_calcsize_bytes([98, 48, 104], 8) == 2
        and struct_calcsize_bytes([98, 48, 115], 8) == 1
    )


@lemma
@by("native_decide")
def lemma_calcsize_standard_packed() -> bool:
    # '<bhi' -> 1 + 2 + 4 = 7
    # '>bqi' -> 1 + 8 + 4 = 13
    # '!lL'  -> 4 + 4 = 8 (even when native_long == 8)
    # '=2s f' -> 2 + 4 = 6
    return (
        struct_calcsize_bytes([60, 98, 104, 105], 8) == 7
        and struct_calcsize_bytes([62, 98, 113, 105], 8) == 13
        and struct_calcsize_bytes([33, 108, 76], 8) == 8
        and struct_calcsize_bytes([61, 50, 115, 32, 102], 8) == 6
        and struct_calcsize_bytes([60, 63, 99, 120, 66], 8) == 4
    )


@lemma
@by("native_decide")
def lemma_calcsize_invalid_formats() -> bool:
    return (
        struct_calcsize_bytes([122], 8) == (0 - 1)
        and struct_calcsize_bytes([51], 8) == (0 - 1)
        and struct_calcsize_bytes([51, 60, 105], 8) == (0 - 1)
        and struct_calcsize_bytes([32, 60, 105], 8) == (0 - 1)
        and struct_calcsize_bytes([105], 5) == (0 - 1)
    )


@lemma
@by("native_decide")
def lemma_align_offset_rules() -> bool:
    return (
        align_offset(0, 8) == 0
        and align_offset(1, 4) == 4
        and align_offset(4, 4) == 4
        and align_offset(5, 4) == 8
        and align_offset(5, 1) == 5
        and align_offset(align_offset(3, 8), 8) == 8
    )


def _check_u16_roundtrip() -> bool:
    v: c_uint64 = 4660
    le: List[c_uint64] = pack_u16_le(v)
    be: List[c_uint64] = pack_u16_be(v)
    return (
        unpack_u16_le(le, 0) == v
        and unpack_u16_be(be, 0) == v
        and le[0] == 52
        and le[1] == 18
        and be[0] == 18
        and be[1] == 52
    )


def _check_u32_roundtrip() -> bool:
    a: c_uint64 = 305419
    b: c_uint64 = 123
    v: c_uint64 = (a << 10) | b
    le: List[c_uint64] = pack_u32_le(v)
    be: List[c_uint64] = pack_u32_be(v)
    return (
        unpack_u32_le(le, 0) == v
        and unpack_u32_be(be, 0) == v
        and len(le) == 4
        and len(be) == 4
    )


def _check_u64_roundtrip() -> bool:
    h1: c_uint64 = 1000
    h2: c_uint64 = 2000
    l1: c_uint64 = 3000
    l2: c_uint64 = 4000
    hi: c_uint64 = (h1 << 16) | h2
    lo: c_uint64 = (l1 << 16) | l2
    v: c_uint64 = (hi << 32) | lo
    le: List[c_uint64] = pack_u64_le(v)
    be: List[c_uint64] = pack_u64_be(v)
    return (
        unpack_u64_le(le, 0) == v
        and unpack_u64_be(be, 0) == v
        and len(le) == 8
        and len(be) == 8
    )


def _check_signed_conversions() -> bool:
    one: c_int64 = 1
    max_i32: c_int64 = (one << 31) - one
    min_i32_u: c_int64 = one << 31
    return (
        u8_to_i8(0) == 0
        and u8_to_i8(127) == 127
        and u8_to_i8(128) == (0 - 128)
        and u8_to_i8(255) == (0 - 1)
        and u16_to_i16(32767) == 32767
        and u16_to_i16(32768) == (0 - 32768)
        and u16_to_i16(65535) == (0 - 1)
        and u32_to_i32(max_i32) == max_i32
        and u32_to_i32(min_i32_u) == (0 - min_i32_u)
    )


@lemma
@by("native_decide")
def lemma_u16_roundtrip() -> bool:
    return _check_u16_roundtrip()


@lemma
@by("native_decide")
def lemma_u32_roundtrip() -> bool:
    return _check_u32_roundtrip()


@lemma
@by("native_decide")
def lemma_u64_roundtrip() -> bool:
    return _check_u64_roundtrip()


@lemma
@by("native_decide")
def lemma_signed_conversions() -> bool:
    return _check_signed_conversions()
