from ctypes import c_uint64
from typing import Annotated, List

from py2many.theorem import by, lemma

ByteVal = Annotated[int, b -> 0 <= b <= 255]
Shift32 = Annotated[int, s -> 0 <= s < 32]


def word32(hi: c_uint64, lo: c_uint64) -> c_uint64:
    return (hi << 16) | lo


def mask32_val() -> c_uint64:
    return word32(0xFFFF, 0xFFFF)


def byte_mask_val() -> c_uint64:
    return word32(0, 255)


def mask_byte(x: c_uint64) -> c_uint64:
    return x & byte_mask_val()


def mask32(x: c_uint64) -> c_uint64:
    return x & mask32_val()


def add32(a: c_uint64, b: c_uint64) -> c_uint64:
    return (a + b) & mask32_val()


def rotr32(x: c_uint64, n: c_uint64) -> c_uint64:
    m: c_uint64 = mask32_val()
    v: c_uint64 = x & m
    s: c_uint64 = n & 31
    return match s:
        0: v
        _: ((v >> s) | (v << (32 - s))) & m


def ch(x: c_uint64, y: c_uint64, z: c_uint64) -> c_uint64:
    m: c_uint64 = mask32_val()
    return ((x & y) ^ ((x ^ m) & z)) & m


def maj(x: c_uint64, y: c_uint64, z: c_uint64) -> c_uint64:
    m: c_uint64 = mask32_val()
    return ((x & y) ^ (x & z) ^ (y & z)) & m


def big_sigma0(x: c_uint64) -> c_uint64:
    return (rotr32(x, 2) ^ rotr32(x, 13) ^ rotr32(x, 22)) & mask32_val()


def big_sigma1(x: c_uint64) -> c_uint64:
    return (rotr32(x, 6) ^ rotr32(x, 11) ^ rotr32(x, 25)) & mask32_val()


def small_sigma0(x: c_uint64) -> c_uint64:
    v: c_uint64 = mask32(x)
    return (rotr32(v, 7) ^ rotr32(v, 18) ^ (v >> 3)) & mask32_val()


def small_sigma1(x: c_uint64) -> c_uint64:
    v: c_uint64 = mask32(x)
    return (rotr32(v, 17) ^ rotr32(v, 19) ^ (v >> 10)) & mask32_val()


def sha256_init() -> List[c_uint64]:
    return [
        word32(0x6A09, 0xE667),
        word32(0xBB67, 0xAE85),
        word32(0x3C6E, 0xF372),
        word32(0xA54F, 0xF53A),
        word32(0x510E, 0x527F),
        word32(0x9B05, 0x688C),
        word32(0x1F83, 0xD9AB),
        word32(0x5BE0, 0xCD19),
    ]


def sha256_k() -> List[c_uint64]:
    return [
        word32(0x428A, 0x2F98),
        word32(0x7137, 0x4491),
        word32(0xB5C0, 0xFBCF),
        word32(0xE9B5, 0xDBA5),
        word32(0x3956, 0xC25B),
        word32(0x59F1, 0x11F1),
        word32(0x923F, 0x82A4),
        word32(0xAB1C, 0x5ED5),
        word32(0xD807, 0xAA98),
        word32(0x1283, 0x5B01),
        word32(0x2431, 0x85BE),
        word32(0x550C, 0x7DC3),
        word32(0x72BE, 0x5D74),
        word32(0x80DE, 0xB1FE),
        word32(0x9BDC, 0x06A7),
        word32(0xC19B, 0xF174),
        word32(0xE49B, 0x69C1),
        word32(0xEFBE, 0x4786),
        word32(0x0FC1, 0x9DC6),
        word32(0x240C, 0xA1CC),
        word32(0x2DE9, 0x2C6F),
        word32(0x4A74, 0x84AA),
        word32(0x5CB0, 0xA9DC),
        word32(0x76F9, 0x88DA),
        word32(0x983E, 0x5152),
        word32(0xA831, 0xC66D),
        word32(0xB003, 0x27C8),
        word32(0xBF59, 0x7FC7),
        word32(0xC6E0, 0x0BF3),
        word32(0xD5A7, 0x9147),
        word32(0x06CA, 0x6351),
        word32(0x1429, 0x2967),
        word32(0x27B7, 0x0A85),
        word32(0x2E1B, 0x2138),
        word32(0x4D2C, 0x6DFC),
        word32(0x5338, 0x0D13),
        word32(0x650A, 0x7354),
        word32(0x766A, 0x0ABB),
        word32(0x81C2, 0xC92E),
        word32(0x9272, 0x2C85),
        word32(0xA2BF, 0xE8A1),
        word32(0xA81A, 0x664B),
        word32(0xC24B, 0x8B70),
        word32(0xC76C, 0x51A3),
        word32(0xD192, 0xE819),
        word32(0xD699, 0x0624),
        word32(0xF40E, 0x3585),
        word32(0x106A, 0xA070),
        word32(0x19A4, 0xC116),
        word32(0x1E37, 0x6C08),
        word32(0x2748, 0x774C),
        word32(0x34B0, 0xBCB5),
        word32(0x391C, 0x0CB3),
        word32(0x4ED8, 0xAA4A),
        word32(0x5B9C, 0xCA4F),
        word32(0x682E, 0x6FF3),
        word32(0x748F, 0x82EE),
        word32(0x78A5, 0x636F),
        word32(0x84C8, 0x7814),
        word32(0x8CC7, 0x0208),
        word32(0x90BE, 0xFFFA),
        word32(0xA450, 0x6CEB),
        word32(0xBEF9, 0xA3F7),
        word32(0xC671, 0x78F2),
    ]


def sha256_schedule(block_bytes: List[c_uint64]) -> List[c_uint64]:
    w: List[c_uint64] = []
    i: int = 0
    while i < 16:
        b0: c_uint64 = mask_byte(block_bytes[i * 4])
        b1: c_uint64 = mask_byte(block_bytes[i * 4 + 1])
        b2: c_uint64 = mask_byte(block_bytes[i * 4 + 2])
        b3: c_uint64 = mask_byte(block_bytes[i * 4 + 3])
        val: c_uint64 = (b0 << 24) | (b1 << 16) | (b2 << 8) | b3
        w.append(val)
        i = i + 1
    j: int = 16
    while j < 64:
        s0: c_uint64 = small_sigma0(w[j - 15])
        s1: c_uint64 = small_sigma1(w[j - 2])
        next_w: c_uint64 = add32(add32(w[j - 16], s0), add32(w[j - 7], s1))
        w.append(next_w)
        j = j + 1
    return w


def sha256_compress(
    state: List[c_uint64], block_bytes: List[c_uint64]
) -> List[c_uint64]:
    k: List[c_uint64] = sha256_k()
    w: List[c_uint64] = sha256_schedule(block_bytes)
    a: c_uint64 = state[0]
    b: c_uint64 = state[1]
    c: c_uint64 = state[2]
    d: c_uint64 = state[3]
    e: c_uint64 = state[4]
    f: c_uint64 = state[5]
    g: c_uint64 = state[6]
    h: c_uint64 = state[7]
    i: int = 0
    while i < 64:
        ki: c_uint64 = mask32(k[i])
        wi: c_uint64 = mask32(w[i])
        t1: c_uint64 = add32(add32(add32(h, big_sigma1(e)), ch(e, f, g)), add32(ki, wi))
        t2: c_uint64 = add32(big_sigma0(a), maj(a, b, c))
        h = g
        g = f
        f = e
        e = add32(d, t1)
        d = c
        c = b
        b = a
        a = add32(t1, t2)
        i = i + 1
    return [
        add32(state[0], a),
        add32(state[1], b),
        add32(state[2], c),
        add32(state[3], d),
        add32(state[4], e),
        add32(state[5], f),
        add32(state[6], g),
        add32(state[7], h),
    ]


def sha256_pad(msg: List[c_uint64]) -> List[c_uint64]:
    out: List[c_uint64] = []
    i: int = 0
    n: int = len(msg)
    mlen: c_uint64 = 0
    one: c_uint64 = word32(0, 1)
    while i < n:
        out.append(mask_byte(msg[i]))
        mlen = mlen + one
        i = i + 1
    out.append(0x80)
    while (len(out) % 64) != 56:
        out.append(0)
    bit_len_lo: c_uint64 = mask32(mlen * 8)
    bit_len_hi: c_uint64 = mask32(mlen >> 29)
    out.append(mask_byte(bit_len_hi >> 24))
    out.append(mask_byte(bit_len_hi >> 16))
    out.append(mask_byte(bit_len_hi >> 8))
    out.append(mask_byte(bit_len_hi))
    out.append(mask_byte(bit_len_lo >> 24))
    out.append(mask_byte(bit_len_lo >> 16))
    out.append(mask_byte(bit_len_lo >> 8))
    out.append(mask_byte(bit_len_lo))
    return out


def sha256_state_to_bytes(state: List[c_uint64]) -> List[c_uint64]:
    out: List[c_uint64] = []
    i: int = 0
    while i < 8:
        word: c_uint64 = mask32(state[i])
        out.append(mask_byte(word >> 24))
        out.append(mask_byte(word >> 16))
        out.append(mask_byte(word >> 8))
        out.append(mask_byte(word))
        i = i + 1
    return out


def sha256_digest_bytes(msg: List[c_uint64]) -> List[c_uint64]:
    padded: List[c_uint64] = sha256_pad(msg)
    state: List[c_uint64] = sha256_init()
    offset: int = 0
    total: int = len(padded)
    while offset < total:
        block: List[c_uint64] = []
        j: int = 0
        while j < 64:
            block.append(padded[offset + j])
            j = j + 1
        state = sha256_compress(state, block)
        offset = offset + 64
    return sha256_state_to_bytes(state)


def check_rotr_roundtrip() -> bool:
    v: c_uint64 = word32(0xDE, 0xAD)
    return rotr32(rotr32(v, 13), 19) == v


def check_k_len_and_bounds() -> bool:
    k: List[c_uint64] = sha256_k()
    return (
        len(k) == 64
        and k[0] == word32(0x428A, 0x2F98)
        and k[63] == word32(0xC671, 0x78F2)
    )


def check_sha256_empty_nist() -> bool:
    d: List[c_uint64] = sha256_digest_bytes([])
    expected: List[c_uint64] = [
        0xE3, 0xB0, 0xC4, 0x42, 0x98, 0xFC, 0x1C, 0x14,
        0x9A, 0xFB, 0xF4, 0xC8, 0x99, 0x6F, 0xB9, 0x24,
        0x27, 0xAE, 0x41, 0xE4, 0x64, 0x9B, 0x93, 0x4C,
        0xA4, 0x95, 0x99, 0x1B, 0x78, 0x52, 0xB8, 0x55,
    ]
    if len(d) != 32:
        return False
    i: int = 0
    while i < 32:
        if d[i] != expected[i]:
            return False
        i = i + 1
    return True


def check_sha256_abc_nist() -> bool:
    d: List[c_uint64] = sha256_digest_bytes([97, 98, 99])
    expected: List[c_uint64] = [
        0xBA, 0x78, 0x16, 0xBF, 0x8F, 0x01, 0xCF, 0xEA,
        0x41, 0x41, 0x40, 0xDE, 0x5D, 0xAE, 0x22, 0x23,
        0xB0, 0x03, 0x61, 0xA3, 0x96, 0x17, 0x7A, 0x9C,
        0xB4, 0x10, 0xFF, 0x61, 0xF2, 0x00, 0x15, 0xAD,
    ]
    if len(d) != 32:
        return False
    i: int = 0
    while i < 32:
        if d[i] != expected[i]:
            return False
        i = i + 1
    return True


@lemma
@by("native_decide")
def lemma_rotr_identity() -> bool:
    return rotr32(word32(0x1234, 0x5678), 0) == word32(0x1234, 0x5678)


@lemma
@by("native_decide")
def lemma_rotr_roundtrip() -> bool:
    return check_rotr_roundtrip()


@lemma
@by("native_decide")
def lemma_k_len_and_bounds() -> bool:
    return check_k_len_and_bounds()


@lemma
@by("native_decide")
def lemma_ch_maj_ops() -> bool:
    return ch(word32(0xFFFF, 0x0000), word32(0xAAAA, 0x1111), word32(0x2222, 0x5555)) == word32(0xAAAA, 0x5555) and maj(0x7, 0x3, 0x5) == 0x7


@lemma
@by("native_decide")
def lemma_sha256_empty_nist() -> bool:
    return check_sha256_empty_nist()


@lemma
@by("native_decide")
def lemma_sha256_abc_nist() -> bool:
    return check_sha256_abc_nist()
