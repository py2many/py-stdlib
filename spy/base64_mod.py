from ctypes import c_uint64
from typing import Annotated, List

from py2many.theorem import by, lemma

ByteVal = Annotated[int, b -> 0 <= b <= 255]
B64Idx = Annotated[int, i -> 0 <= i < 64]
B32Idx = Annotated[int, i -> 0 <= i < 32]


def word32(hi: c_uint64, lo: c_uint64) -> c_uint64:
    return (hi << 16) | lo


def mask32_val() -> c_uint64:
    return word32(0xFFFF, 0xFFFF)


def mask_byte(x: c_uint64) -> c_uint64:
    return x & 255


def mask32(x: c_uint64) -> c_uint64:
    return x & mask32_val()


def _bytes_eq(a: List[c_uint64], b: List[c_uint64]) -> bool:
    if len(a) != len(b):
        return False
    for i in range(len(a)):
        if a[i] != b[i]:
            return False
    return True


# ---------------------------------------------------------------------------
# RFC 4648 Base64 (standard and URL-safe)
# ---------------------------------------------------------------------------


def b64_encode_char(idx: c_uint64, urlsafe: bool) -> c_uint64:
    v: c_uint64 = idx & 63
    res: c_uint64 = 47  # '/'
    if v < 26:
        res = 65 + v  # 'A'..'Z'
    elif v < 52:
        res = 97 + (v - 26)  # 'a'..'z'
    elif v < 62:
        res = 48 + (v - 52)  # '0'..'9'
    elif v == 62:
        if urlsafe:
            res = 45  # '-'
        else:
            res = 43  # '+'
    else:
        if urlsafe:
            res = 95  # '_'
        else:
            res = 47  # '/'
    return res


def b64_decode_char(ch: c_uint64, urlsafe: bool) -> c_uint64:
    c: c_uint64 = mask_byte(ch)
    res: c_uint64 = 255
    if c >= 65 and c <= 90:
        res = c - 65  # 'A'..'Z' -> 0..25
    elif c >= 97 and c <= 122:
        res = (c - 97) + 26  # 'a'..'z' -> 26..51
    elif c >= 48 and c <= 57:
        res = (c - 48) + 52  # '0'..'9' -> 52..61
    elif c == 61:  # '='
        res = 64
    elif urlsafe:
        if c == 45:  # '-'
            res = 62
        elif c == 95:  # '_'
            res = 63
    else:
        if c == 43:  # '+'
            res = 62
        elif c == 47:  # '/'
            res = 63
    return res


def b64_encode_bytes(data: List[c_uint64], urlsafe: bool) -> List[c_uint64]:
    out: List[c_uint64] = []
    n: int = len(data)
    i: int = 0
    while i < n:
        b0: c_uint64 = mask_byte(data[i])
        rem: int = n - i
        if rem >= 3:
            b1: c_uint64 = mask_byte(data[i + 1])
            b2: c_uint64 = mask_byte(data[i + 2])
            triple: c_uint64 = (b0 << 16) | (b1 << 8) | b2
            out.append(b64_encode_char((triple >> 18) & 63, urlsafe))
            out.append(b64_encode_char((triple >> 12) & 63, urlsafe))
            out.append(b64_encode_char((triple >> 6) & 63, urlsafe))
            out.append(b64_encode_char(triple & 63, urlsafe))
        elif rem == 2:
            b1_2: c_uint64 = mask_byte(data[i + 1])
            pair: c_uint64 = (b0 << 16) | (b1_2 << 8)
            out.append(b64_encode_char((pair >> 18) & 63, urlsafe))
            out.append(b64_encode_char((pair >> 12) & 63, urlsafe))
            out.append(b64_encode_char((pair >> 6) & 63, urlsafe))
            out.append(61)  # '='
        else:
            single: c_uint64 = b0 << 16
            out.append(b64_encode_char((single >> 18) & 63, urlsafe))
            out.append(b64_encode_char((single >> 12) & 63, urlsafe))
            out.append(61)  # '='
            out.append(61)  # '='
        i = i + 3
    return out


def b64_decode_bytes(data: List[c_uint64], urlsafe: bool) -> List[c_uint64]:
    out: List[c_uint64] = []
    n: int = len(data)
    if (n % 4) != 0:
        return out
    i: int = 0
    while i < n:
        c0: c_uint64 = b64_decode_char(data[i], urlsafe)
        c1: c_uint64 = b64_decode_char(data[i + 1], urlsafe)
        c2: c_uint64 = b64_decode_char(data[i + 2], urlsafe)
        c3: c_uint64 = b64_decode_char(data[i + 3], urlsafe)
        if c0 >= 64 or c1 >= 64:
            return []
        if c2 == 64:
            if c3 != 64:
                return []
            v1: c_uint64 = (c0 << 18) | (c1 << 12)
            out.append(mask_byte(v1 >> 16))
        elif c3 == 64:
            if c2 >= 64:
                return []
            v2: c_uint64 = (c0 << 18) | (c1 << 12) | (c2 << 6)
            out.append(mask_byte(v2 >> 16))
            out.append(mask_byte(v2 >> 8))
        else:
            if c2 >= 64 or c3 >= 64:
                return []
            v3: c_uint64 = (c0 << 18) | (c1 << 12) | (c2 << 6) | c3
            out.append(mask_byte(v3 >> 16))
            out.append(mask_byte(v3 >> 8))
            out.append(mask_byte(v3))
        i = i + 4
    return out


# ---------------------------------------------------------------------------
# RFC 4648 Base32
# ---------------------------------------------------------------------------


def b32_encode_char(idx: c_uint64) -> c_uint64:
    v: c_uint64 = idx & 31
    if v < 26:
        return 65 + v  # 'A'..'Z'
    return 50 + (v - 26)  # '2'..'7'


def b32_decode_char(ch: c_uint64) -> c_uint64:
    c: c_uint64 = mask_byte(ch)
    res: c_uint64 = 255
    if c >= 65 and c <= 90:
        res = c - 65  # 'A'..'Z' -> 0..25
    elif c >= 50 and c <= 55:
        res = (c - 50) + 26  # '2'..'7' -> 26..31
    elif c == 61:  # '='
        res = 64
    return res


def b32_encode_bytes(data: List[c_uint64]) -> List[c_uint64]:
    out: List[c_uint64] = []
    n: int = len(data)
    i: int = 0
    while i < n:
        rem: int = n - i
        b0: c_uint64 = mask_byte(data[i])
        b1: c_uint64 = 0
        b2: c_uint64 = 0
        b3: c_uint64 = 0
        b4: c_uint64 = 0
        if rem >= 2:
            b1 = mask_byte(data[i + 1])
        if rem >= 3:
            b2 = mask_byte(data[i + 2])
        if rem >= 4:
            b3 = mask_byte(data[i + 3])
        if rem >= 5:
            b4 = mask_byte(data[i + 4])
        bits: c_uint64 = (b0 << 32) | (b1 << 24) | (b2 << 16) | (b3 << 8) | b4
        if rem >= 5:
            out.append(b32_encode_char((bits >> 35) & 31))
            out.append(b32_encode_char((bits >> 30) & 31))
            out.append(b32_encode_char((bits >> 25) & 31))
            out.append(b32_encode_char((bits >> 20) & 31))
            out.append(b32_encode_char((bits >> 15) & 31))
            out.append(b32_encode_char((bits >> 10) & 31))
            out.append(b32_encode_char((bits >> 5) & 31))
            out.append(b32_encode_char(bits & 31))
        elif rem == 4:
            out.append(b32_encode_char((bits >> 35) & 31))
            out.append(b32_encode_char((bits >> 30) & 31))
            out.append(b32_encode_char((bits >> 25) & 31))
            out.append(b32_encode_char((bits >> 20) & 31))
            out.append(b32_encode_char((bits >> 15) & 31))
            out.append(b32_encode_char((bits >> 10) & 31))
            out.append(b32_encode_char((bits >> 5) & 31))
            out.append(61)
        elif rem == 3:
            out.append(b32_encode_char((bits >> 35) & 31))
            out.append(b32_encode_char((bits >> 30) & 31))
            out.append(b32_encode_char((bits >> 25) & 31))
            out.append(b32_encode_char((bits >> 20) & 31))
            out.append(b32_encode_char((bits >> 15) & 31))
            out.append(61)
            out.append(61)
            out.append(61)
        elif rem == 2:
            out.append(b32_encode_char((bits >> 35) & 31))
            out.append(b32_encode_char((bits >> 30) & 31))
            out.append(b32_encode_char((bits >> 25) & 31))
            out.append(b32_encode_char((bits >> 20) & 31))
            out.append(61)
            out.append(61)
            out.append(61)
            out.append(61)
        else:
            out.append(b32_encode_char((bits >> 35) & 31))
            out.append(b32_encode_char((bits >> 30) & 31))
            out.append(61)
            out.append(61)
            out.append(61)
            out.append(61)
            out.append(61)
            out.append(61)
        i = i + 5
    return out


def b32_decode_bytes(data: List[c_uint64]) -> List[c_uint64]:
    out: List[c_uint64] = []
    n: int = len(data)
    if (n % 8) != 0:
        return out
    i: int = 0
    while i < n:
        c0: c_uint64 = b32_decode_char(data[i])
        c1: c_uint64 = b32_decode_char(data[i + 1])
        c2: c_uint64 = b32_decode_char(data[i + 2])
        c3: c_uint64 = b32_decode_char(data[i + 3])
        c4: c_uint64 = b32_decode_char(data[i + 4])
        c5: c_uint64 = b32_decode_char(data[i + 5])
        c6: c_uint64 = b32_decode_char(data[i + 6])
        c7: c_uint64 = b32_decode_char(data[i + 7])
        if c0 >= 32 or c1 >= 32:
            return []
        pad: int = 0
        if c2 == 64:
            if c3 != 64 or c4 != 64 or c5 != 64 or c6 != 64 or c7 != 64:
                return []
            pad = 6
        elif c4 == 64:
            if c2 >= 32 or c3 >= 32:
                return []
            if c5 != 64 or c6 != 64 or c7 != 64:
                return []
            pad = 4
        elif c5 == 64:
            if c2 >= 32 or c3 >= 32 or c4 >= 32:
                return []
            if c6 != 64 or c7 != 64:
                return []
            pad = 3
        elif c7 == 64:
            if c2 >= 32 or c3 >= 32 or c4 >= 32 or c5 >= 32 or c6 >= 32:
                return []
            pad = 1
        else:
            if c2 >= 32 or c3 >= 32 or c4 >= 32 or c5 >= 32 or c6 >= 32 or c7 >= 32:
                return []
            pad = 0
        v0: c_uint64 = c0
        v1: c_uint64 = c1
        v2: c_uint64 = 0
        v3: c_uint64 = 0
        v4: c_uint64 = 0
        v5: c_uint64 = 0
        v6: c_uint64 = 0
        v7: c_uint64 = 0
        if c2 < 32:
            v2 = c2
        if c3 < 32:
            v3 = c3
        if c4 < 32:
            v4 = c4
        if c5 < 32:
            v5 = c5
        if c6 < 32:
            v6 = c6
        if c7 < 32:
            v7 = c7
        bits: c_uint64 = (
            (v0 << 35)
            | (v1 << 30)
            | (v2 << 25)
            | (v3 << 20)
            | (v4 << 15)
            | (v5 << 10)
            | (v6 << 5)
            | v7
        )
        out.append(mask_byte(bits >> 32))
        if pad <= 4:
            out.append(mask_byte(bits >> 24))
        if pad <= 3:
            out.append(mask_byte(bits >> 16))
        if pad <= 1:
            out.append(mask_byte(bits >> 8))
        if pad == 0:
            out.append(mask_byte(bits))
        i = i + 8
    return out


# ---------------------------------------------------------------------------
# Hex encoding / decoding (binascii.hexlify / unhexlify)
# ---------------------------------------------------------------------------


def hex_nibble_encode(n: c_uint64) -> c_uint64:
    v: c_uint64 = n & 15
    if v < 10:
        return 48 + v  # '0'..'9'
    return 97 + (v - 10)  # 'a'..'f'


def hex_nibble_decode(ch: c_uint64) -> c_uint64:
    c: c_uint64 = mask_byte(ch)
    res: c_uint64 = 255
    if c >= 48 and c <= 57:
        res = c - 48
    elif c >= 97 and c <= 102:
        res = (c - 97) + 10
    elif c >= 65 and c <= 70:
        res = (c - 65) + 10
    return res


def hex_encode_bytes(data: List[c_uint64]) -> List[c_uint64]:
    out: List[c_uint64] = []
    for b in data:
        v: c_uint64 = mask_byte(b)
        out.append(hex_nibble_encode(v >> 4))
        out.append(hex_nibble_encode(v & 15))
    return out


def hex_decode_bytes(data: List[c_uint64]) -> List[c_uint64]:
    out: List[c_uint64] = []
    n: int = len(data)
    if (n % 2) != 0:
        return out
    i: int = 0
    while i < n:
        hi: c_uint64 = hex_nibble_decode(data[i])
        lo: c_uint64 = hex_nibble_decode(data[i + 1])
        if hi >= 16 or lo >= 16:
            return []
        out.append((hi << 4) | lo)
        i = i + 2
    return out


# ---------------------------------------------------------------------------
# CRC-32 (IEEE 802.3 polynomial 0xEDB88320) and Adler-32 (MOD_ADLER = 65521)
# ---------------------------------------------------------------------------


def crc32_poly() -> c_uint64:
    return word32(0xEDB8, 0x8320)


def crc32_byte_step(crc: c_uint64, b: c_uint64) -> c_uint64:
    poly: c_uint64 = crc32_poly()
    m: c_uint64 = mask32_val()
    c: c_uint64 = (crc ^ mask_byte(b)) & m
    for _ in range(8):
        if (c & 1) != 0:
            c = ((c >> 1) ^ poly) & m
        else:
            c = (c >> 1) & m
    return c


def crc32_update(value: c_uint64, data: List[c_uint64]) -> c_uint64:
    m: c_uint64 = mask32_val()
    c: c_uint64 = (value & m) ^ m
    for b in data:
        c = crc32_byte_step(c, b)
    return (c ^ m) & m


def adler32_update(value: c_uint64, data: List[c_uint64]) -> c_uint64:
    mod_val: c_uint64 = 65521
    a: c_uint64 = value & 65535
    b: c_uint64 = (value >> 16) & 65535
    for byte_val in data:
        a = (a + mask_byte(byte_val)) % mod_val
        b = (b + a) % mod_val
    return mask32((b << 16) | a)


# ---------------------------------------------------------------------------
# Verified test vectors (RFC 4648, IEEE 802.3, RFC 1950)
# ---------------------------------------------------------------------------


def check_b64_rfc4648() -> bool:
    # "foobar" -> "Zm9vYmFy"
    src: List[c_uint64] = [102, 111, 111, 98, 97, 114]
    enc: List[c_uint64] = [90, 109, 57, 118, 89, 109, 70, 121]
    if not _bytes_eq(b64_encode_bytes(src, False), enc):
        return False
    if not _bytes_eq(b64_decode_bytes(enc, False), src):
        return False
    # "f" -> "Zg=="
    if not _bytes_eq(b64_encode_bytes([102], False), [90, 103, 61, 61]):
        return False
    if not _bytes_eq(b64_decode_bytes([90, 103, 61, 61], False), [102]):
        return False
    # "fo" -> "Zm8="
    if not _bytes_eq(b64_encode_bytes([102, 111], False), [90, 109, 56, 61]):
        return False
    if not _bytes_eq(b64_decode_bytes([90, 109, 56, 61], False), [102, 111]):
        return False
    # URL-safe: [0xFB, 0xFF, 0xFE] -> "-__-"
    u_src: List[c_uint64] = [251, 255, 254]
    u_enc: List[c_uint64] = [45, 95, 95, 45]
    return _bytes_eq(b64_encode_bytes(u_src, True), u_enc) and _bytes_eq(
        b64_decode_bytes(u_enc, True), u_src
    )


def check_b32_rfc4648() -> bool:
    # "f" -> "MY======"
    if not _bytes_eq(
        b32_encode_bytes([102]), [77, 89, 61, 61, 61, 61, 61, 61]
    ):
        return False
    if not _bytes_eq(
        b32_decode_bytes([77, 89, 61, 61, 61, 61, 61, 61]), [102]
    ):
        return False
    # "foobar" -> "MZXW6YTBOI======"
    src: List[c_uint64] = [102, 111, 111, 98, 97, 114]
    enc: List[c_uint64] = [
        77, 90, 88, 87, 54, 89, 84, 66, 79, 73, 61, 61, 61, 61, 61, 61,
    ]
    return _bytes_eq(b32_encode_bytes(src), enc) and _bytes_eq(
        b32_decode_bytes(enc), src
    )


def check_hex_roundtrip() -> bool:
    src: List[c_uint64] = [0x00, 0x0F, 0xA5, 0xDE, 0xAD, 0xFF]
    enc: List[c_uint64] = [
        48, 48, 48, 102, 97, 53, 100, 101, 97, 100, 102, 102,
    ]
    return _bytes_eq(hex_encode_bytes(src), enc) and _bytes_eq(
        hex_decode_bytes(enc), src
    )


def check_crc32_vector() -> bool:
    # "123456789" -> 0xCBF43926
    msg: List[c_uint64] = [49, 50, 51, 52, 53, 54, 55, 56, 57]
    return crc32_update(0, msg) == word32(0xCBF4, 0x3926)


def check_adler32_vector() -> bool:
    # "Wikipedia" -> 0x11E60398
    msg: List[c_uint64] = [87, 105, 107, 105, 112, 101, 100, 105, 97]
    return adler32_update(1, msg) == word32(0x11E6, 0x0398)


@lemma
@by("native_decide")
def lemma_b64_encode_decode_rfc4648() -> bool:
    return check_b64_rfc4648()


@lemma
@by("native_decide")
def lemma_b32_encode_decode_rfc4648() -> bool:
    return check_b32_rfc4648()


@lemma
@by("native_decide")
def lemma_hex_roundtrip() -> bool:
    return check_hex_roundtrip()


@lemma
@by("native_decide")
def lemma_crc32_123456789() -> bool:
    return check_crc32_vector()


@lemma
@by("native_decide")
def lemma_adler32_wikipedia() -> bool:
    return check_adler32_vector()
