# Verified RFC 1950 zlib header, Adler-32, RFC 1951 stored-block framing,
# and fixed-Huffman table helpers for stdlib.zlib.

from ctypes import c_uint64
from typing import Annotated, List

from py2many.theorem import by, lemma

ByteVal = Annotated[int, b -> 0 <= b <= 255]


def word32(hi: c_uint64, lo: c_uint64) -> c_uint64:
    sixteen: c_uint64 = 16
    return (hi << sixteen) | lo


def mask_byte(x: c_uint64) -> c_uint64:
    m: c_uint64 = 255
    return x & m


def mask_u16(x: c_uint64) -> c_uint64:
    m: c_uint64 = 0xFFFF
    return x & m


def zlib_header_valid(cmf: c_uint64, flg: c_uint64) -> bool:
    """Validate a 2-byte RFC 1950 zlib header (CMF, FLG)."""
    c: c_uint64 = mask_byte(cmf)
    f: c_uint64 = mask_byte(flg)
    m15: c_uint64 = 15
    s4: c_uint64 = 4
    s8: c_uint64 = 8
    d31: c_uint64 = 31
    cm: c_uint64 = c & m15
    cinfo: c_uint64 = c >> s4
    if cm != 8:
        return False
    if cinfo > 7:
        return False
    combined: c_uint64 = (c << s8) | f
    if combined % d31 != 0:
        return False
    return True


def zlib_adler32_update(adler: c_uint64, data: List[c_uint64]) -> c_uint64:
    """Update an Adler-32 checksum over `data` (RFC 1950 section 9)."""
    s16: c_uint64 = 16
    s1: c_uint64 = mask_u16(adler)
    s2: c_uint64 = mask_u16(adler >> s16)
    mod_val: c_uint64 = 65521
    n: int = len(data)
    i: int = 0
    while i < n:
        b: c_uint64 = mask_byte(data[i])
        s1 = (s1 + b) % mod_val
        s2 = (s2 + s1) % mod_val
        i = i + 1
    return (s2 << s16) | s1


def zlib_adler32(data: List[c_uint64]) -> c_uint64:
    """Compute Adler-32 checksum of `data` starting from initial value 1."""
    return zlib_adler32_update(1, data)


def _read_u16_le(buf: List[c_uint64], pos: int) -> c_uint64:
    s8: c_uint64 = 8
    lo: c_uint64 = mask_byte(buf[pos])
    hi: c_uint64 = mask_byte(buf[pos + 1])
    return lo | (hi << s8)


def _read_u32_be(buf: List[c_uint64], pos: int) -> c_uint64:
    s24: c_uint64 = 24
    s16: c_uint64 = 16
    s8: c_uint64 = 8
    b0: c_uint64 = mask_byte(buf[pos])
    b1: c_uint64 = mask_byte(buf[pos + 1])
    b2: c_uint64 = mask_byte(buf[pos + 2])
    b3: c_uint64 = mask_byte(buf[pos + 3])
    return (b0 << s24) | (b1 << s16) | (b2 << s8) | b3


def zlib_compress_stored(data: List[c_uint64]) -> List[c_uint64]:
    """Encode `data` as a valid RFC 1950 stream using RFC 1951 stored blocks (BTYPE=00)."""
    out: List[c_uint64] = []
    # CMF = 0x78 (deflate, 32K window), FLG = 0x01 (fastest, FCHECK: 0x7801 % 31 == 0)
    out.append(0x78)
    out.append(0x01)
    m16: c_uint64 = 0xFFFF
    s8: c_uint64 = 8
    s16: c_uint64 = 16
    s24: c_uint64 = 24
    n: int = len(data)
    pos: int = 0
    if n == 0:
        out.append(1)
        out.append(0)
        out.append(0)
        out.append(mask_byte(m16))
        out.append(mask_byte(m16 >> s8))
    else:
        while pos < n:
            rem: int = n - pos
            chunk: int = rem
            if chunk > 65535:
                chunk = 65535
            is_final: c_uint64 = 0
            if pos + chunk >= n:
                is_final = 1
            out.append(is_final)
            clen: c_uint64 = 0
            k: int = 0
            while k < chunk:
                clen = clen + 1
                k = k + 1
            nlen: c_uint64 = clen ^ m16
            out.append(mask_byte(clen))
            out.append(mask_byte(clen >> s8))
            out.append(mask_byte(nlen))
            out.append(mask_byte(nlen >> s8))
            j: int = 0
            while j < chunk:
                out.append(mask_byte(data[pos + j]))
                j = j + 1
            pos = pos + chunk
    checksum: c_uint64 = zlib_adler32(data)
    out.append(mask_byte(checksum >> s24))
    out.append(mask_byte(checksum >> s16))
    out.append(mask_byte(checksum >> s8))
    out.append(mask_byte(checksum))
    return out


def zlib_decompress_stored(stream: List[c_uint64]) -> List[c_uint64]:
    """Decode an RFC 1950 stream containing only RFC 1951 stored blocks (BTYPE=00)."""
    slen: int = len(stream)
    out: List[c_uint64] = []
    if slen < 11:
        return out
    cmf: c_uint64 = stream[0]
    flg: c_uint64 = stream[1]
    if not zlib_header_valid(cmf, flg):
        return out
    # Reject FDICT (bit 5 of FLG)
    m32: c_uint64 = 32
    if (flg & m32) != 0:
        return out
    m1: c_uint64 = 1
    s1: c_uint64 = 1
    m3: c_uint64 = 3
    m16: c_uint64 = 0xFFFF
    pos: int = 2
    done: bool = False
    while not done:
        if pos + 5 > slen:
            return []
        hdr: c_uint64 = mask_byte(stream[pos])
        pos = pos + 1
        bfinal: c_uint64 = hdr & m1
        btype: c_uint64 = (hdr >> s1) & m3
        if btype != 0:
            return []
        clen: c_uint64 = _read_u16_le(stream, pos)
        nlen: c_uint64 = _read_u16_le(stream, pos + 2)
        pos = pos + 4
        if (clen ^ nlen) != m16:
            return []
        cu: c_uint64 = 0
        j: int = 0
        while cu < clen:
            if pos + j >= slen:
                return []
            out.append(mask_byte(stream[pos + j]))
            cu = cu + 1
            j = j + 1
        pos = pos + j
        if bfinal == 1:
            done = True
    if pos + 4 > slen:
        return []
    expected: c_uint64 = _read_u32_be(stream, pos)
    actual: c_uint64 = zlib_adler32(out)
    if actual != expected:
        return []
    return out


def deflate_fixed_litlen_bits(sym: c_uint64) -> c_uint64:
    """Return canonical bit length for RFC 1951 fixed Huffman lit/len symbol."""
    r: c_uint64 = 0
    if sym <= 143:
        r = 8
    elif sym <= 255:
        r = 9
    elif sym <= 279:
        r = 7
    elif sym <= 287:
        r = 8
    return r


def deflate_len_base(code: c_uint64) -> c_uint64:
    """Return base length for RFC 1951 length code (257..285)."""
    return match code:
        257: 3
        258: 4
        259: 5
        260: 6
        261: 7
        262: 8
        263: 9
        264: 10
        265: 11
        266: 13
        267: 15
        268: 17
        269: 19
        270: 23
        271: 27
        272: 31
        273: 35
        274: 43
        275: 51
        276: 59
        277: 67
        278: 83
        279: 99
        280: 115
        281: 131
        282: 163
        283: 195
        284: 227
        285: 258
        _: 0


def deflate_dist_base(code: c_uint64) -> c_uint64:
    """Return base distance for RFC 1951 distance code (0..29)."""
    return match code:
        0: 1
        1: 2
        2: 3
        3: 4
        4: 5
        5: 7
        6: 9
        7: 13
        8: 17
        9: 25
        10: 33
        11: 49
        12: 65
        13: 97
        14: 129
        15: 193
        16: 257
        17: 385
        18: 513
        19: 769
        20: 1025
        21: 1537
        22: 2049
        23: 3073
        24: 4097
        25: 6145
        26: 8193
        27: 12289
        28: 16385
        29: 24577
        _: 0


# ── Verification helpers & Lean 4 lemmas ────────────────────────


def _bytes_eq(a: List[c_uint64], b: List[c_uint64]) -> bool:
    if len(a) != len(b):
        return False
    for i in range(len(a)):
        if a[i] != b[i]:
            return False
    return True


def check_header_valid() -> bool:
    # Standard CPython zlib headers for levels 1, 6, 9
    c1: bool = zlib_header_valid(0x78, 0x01)
    c2: bool = zlib_header_valid(0x78, 0x9C)
    c3: bool = zlib_header_valid(0x78, 0xDA)
    # Invalid FCHECK
    c4: bool = not zlib_header_valid(0x78, 0x00)
    # Invalid CM (not 8)
    c5: bool = not zlib_header_valid(0x79, 0x01)
    # Invalid CINFO (> 7)
    c6: bool = not zlib_header_valid(0x88, 0x00)
    # Divisibility by 31 checks
    c7: bool = (0x78 * 256 + 0x01) % 31 == 0
    c8: bool = (0x78 * 256 + 0x9C) % 31 == 0
    c9: bool = (0x78 * 256 + 0xDA) % 31 == 0
    return c1 and c2 and c3 and c4 and c5 and c6 and c7 and c8 and c9


def check_adler32_wikipedia() -> bool:
    # "Wikipedia" -> 0x11E60398 (RFC 1950 canonical test vector)
    wiki: List[c_uint64] = [87, 105, 107, 105, 112, 101, 100, 105, 97]
    expected: c_uint64 = word32(0x11E6, 0x0398)
    c1: bool = zlib_adler32(wiki) == expected
    c2: bool = zlib_adler32([]) == 1
    return c1 and c2


def check_stored_roundtrip() -> bool:
    sample: List[c_uint64] = [104, 101, 108, 108, 111]
    enc: List[c_uint64] = zlib_compress_stored(sample)
    dec: List[c_uint64] = zlib_decompress_stored(enc)
    c1: bool = _bytes_eq(sample, dec)
    enc_empty: List[c_uint64] = zlib_compress_stored([])
    dec_empty: List[c_uint64] = zlib_decompress_stored(enc_empty)
    c2: bool = len(dec_empty) == 0
    c3: bool = zlib_header_valid(enc[0], enc[1])
    return c1 and c2 and c3


def check_fixed_huffman_tables() -> bool:
    b0: bool = deflate_fixed_litlen_bits(0) == 8
    b1: bool = deflate_fixed_litlen_bits(143) == 8
    b2: bool = deflate_fixed_litlen_bits(144) == 9
    b3: bool = deflate_fixed_litlen_bits(255) == 9
    b4: bool = deflate_fixed_litlen_bits(256) == 7
    b5: bool = deflate_fixed_litlen_bits(279) == 7
    b6: bool = deflate_fixed_litlen_bits(280) == 8
    b7: bool = deflate_fixed_litlen_bits(287) == 8
    l1: bool = deflate_len_base(257) == 3
    l2: bool = deflate_len_base(285) == 258
    d1: bool = deflate_dist_base(0) == 1
    d2: bool = deflate_dist_base(29) == 24577
    return (
        b0
        and b1
        and b2
        and b3
        and b4
        and b5
        and b6
        and b7
        and l1
        and l2
        and d1
        and d2
    )


@lemma
@by("native_decide")
def lemma_zlib_header_valid() -> bool:
    return check_header_valid()


@lemma
@by("native_decide")
def lemma_adler32_wikipedia() -> bool:
    return check_adler32_wikipedia()


@lemma
@by("native_decide")
def lemma_stored_roundtrip() -> bool:
    return check_stored_roundtrip()


@lemma
@by("native_decide")
def lemma_fixed_huffman_tables() -> bool:
    return check_fixed_huffman_tables()
