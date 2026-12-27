from ctypes import c_uint64
from typing import Annotated, List

from py2many.theorem import by, lemma

ByteVal = Annotated[int, b -> 0 <= b <= 255]


def word32(hi: c_uint64, lo: c_uint64) -> c_uint64:
    return (hi << 16) | lo


def word64(
    h3: c_uint64, h2: c_uint64, h1: c_uint64, h0: c_uint64
) -> c_uint64:
    return (h3 << 48) | (h2 << 32) | (h1 << 16) | h0


def mask32_val() -> c_uint64:
    return word32(0xFFFF, 0xFFFF)


def mask_byte(x: c_uint64) -> c_uint64:
    return x & 255


def mask32(x: c_uint64) -> c_uint64:
    return x & mask32_val()


def add32(a: c_uint64, b: c_uint64) -> c_uint64:
    m: c_uint64 = mask32_val()
    return ((a & m) + (b & m)) & m


def add64(a: c_uint64, b: c_uint64) -> c_uint64:
    m: c_uint64 = mask32_val()
    lo: c_uint64 = (a & m) + (b & m)
    carry: c_uint64 = lo >> 32
    hi: c_uint64 = ((a >> 32) + (b >> 32) + carry) & m
    return (hi << 32) | (lo & m)


def rotl32(x: c_uint64, n: c_uint64) -> c_uint64:
    m: c_uint64 = mask32_val()
    v: c_uint64 = x & m
    s: c_uint64 = n & 31
    return match s:
        0: v
        _: ((v << s) | (v >> (32 - s))) & m


def rotr64(x: c_uint64, n: c_uint64) -> c_uint64:
    s: c_uint64 = n & 63
    return match s:
        0: x
        _: (x >> s) | (x << (64 - s))


def _bytes_eq(a: List[c_uint64], b: List[c_uint64]) -> bool:
    if len(a) != len(b):
        return False
    for i in range(len(a)):
        if a[i] != b[i]:
            return False
    return True


def _word32_to_le_bytes(word: c_uint64) -> List[c_uint64]:
    w: c_uint64 = mask32(word)
    return [
        mask_byte(w),
        mask_byte(w >> 8),
        mask_byte(w >> 16),
        mask_byte(w >> 24),
    ]


def _word32_to_be_bytes(word: c_uint64) -> List[c_uint64]:
    w: c_uint64 = mask32(word)
    return [
        mask_byte(w >> 24),
        mask_byte(w >> 16),
        mask_byte(w >> 8),
        mask_byte(w),
    ]


def _word64_to_be_bytes(w: c_uint64) -> List[c_uint64]:
    return [
        mask_byte(w >> 56),
        mask_byte(w >> 48),
        mask_byte(w >> 40),
        mask_byte(w >> 32),
        mask_byte(w >> 24),
        mask_byte(w >> 16),
        mask_byte(w >> 8),
        mask_byte(w),
    ]


def _hex_nibble(n: c_uint64) -> c_uint64:
    v: c_uint64 = n & 15
    if v < 10:
        return 48 + v
    return 97 + (v - 10)


# ---------------------------------------------------------------------------
# RFC 1321 MD5
# ---------------------------------------------------------------------------


def md5_init() -> List[c_uint64]:
    return [
        word32(0x6745, 0x2301),
        word32(0xEFCD, 0xAB89),
        word32(0x98BA, 0xDCFE),
        word32(0x1032, 0x5476),
    ]


def md5_k() -> List[c_uint64]:
    return [
        word32(0xD76A, 0xA478),
        word32(0xE8C7, 0xB756),
        word32(0x2420, 0x70DB),
        word32(0xC1BD, 0xCEEE),
        word32(0xF57C, 0x0FAF),
        word32(0x4787, 0xC62A),
        word32(0xA830, 0x4613),
        word32(0xFD46, 0x9501),
        word32(0x6980, 0x98D8),
        word32(0x8B44, 0xF7AF),
        word32(0xFFFF, 0x5BB1),
        word32(0x895C, 0xD7BE),
        word32(0x6B90, 0x1122),
        word32(0xFD98, 0x7193),
        word32(0xA679, 0x438E),
        word32(0x49B4, 0x0821),
        word32(0xF61E, 0x2562),
        word32(0xC040, 0xB340),
        word32(0x265E, 0x5A51),
        word32(0xE9B6, 0xC7AA),
        word32(0xD62F, 0x105D),
        word32(0x0244, 0x1453),
        word32(0xD8A1, 0xE681),
        word32(0xE7D3, 0xFBC8),
        word32(0x21E1, 0xCDE6),
        word32(0xC337, 0x07D6),
        word32(0xF4D5, 0x0D87),
        word32(0x455A, 0x14ED),
        word32(0xA9E3, 0xE905),
        word32(0xFCEF, 0xA3F8),
        word32(0x676F, 0x02D9),
        word32(0x8D2A, 0x4C8A),
        word32(0xFFFA, 0x3942),
        word32(0x8771, 0xF681),
        word32(0x6D9D, 0x6122),
        word32(0xFDE5, 0x380C),
        word32(0xA4BE, 0xEA44),
        word32(0x4BDE, 0xCFA9),
        word32(0xF6BB, 0x4B60),
        word32(0xBEBF, 0xBC70),
        word32(0x289B, 0x7EC6),
        word32(0xEAA1, 0x27FA),
        word32(0xD4EF, 0x3085),
        word32(0x0488, 0x1D05),
        word32(0xD9D4, 0xD039),
        word32(0xE6DB, 0x99E5),
        word32(0x1FA2, 0x7CF8),
        word32(0xC4AC, 0x5665),
        word32(0xF429, 0x2244),
        word32(0x432A, 0xFF97),
        word32(0xAB94, 0x23A7),
        word32(0xFC93, 0xA039),
        word32(0x655B, 0x59C3),
        word32(0x8F0C, 0xCC92),
        word32(0xFFEF, 0xF47D),
        word32(0x8584, 0x5DD1),
        word32(0x6FA8, 0x7E4F),
        word32(0xFE2C, 0xE6E0),
        word32(0xA301, 0x4314),
        word32(0x4E08, 0x11A1),
        word32(0xF753, 0x7E82),
        word32(0xBD3A, 0xF235),
        word32(0x2AD7, 0xD2BB),
        word32(0xEB86, 0xD391),
    ]


def md5_s() -> List[c_uint64]:
    return [
        7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22,
        5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20,
        4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23,
        6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21,
    ]


def md5_compress(
    state: List[c_uint64], block_bytes: List[c_uint64]
) -> List[c_uint64]:
    k: List[c_uint64] = md5_k()
    s: List[c_uint64] = md5_s()
    m32: c_uint64 = mask32_val()
    w: List[c_uint64] = []
    for i in range(16):
        b0: c_uint64 = mask_byte(block_bytes[i * 4])
        b1: c_uint64 = mask_byte(block_bytes[i * 4 + 1])
        b2: c_uint64 = mask_byte(block_bytes[i * 4 + 2])
        b3: c_uint64 = mask_byte(block_bytes[i * 4 + 3])
        w.append(b0 | (b1 << 8) | (b2 << 16) | (b3 << 24))
    a: c_uint64 = state[0]
    b: c_uint64 = state[1]
    c: c_uint64 = state[2]
    d: c_uint64 = state[3]
    for i in range(64):
        f: c_uint64 = 0
        g: int = 0
        if i < 16:
            f = ((b & c) | ((b ^ m32) & d)) & m32
            g = i
        elif i < 32:
            f = ((d & b) | ((d ^ m32) & c)) & m32
            g = (5 * i + 1) % 16
        elif i < 48:
            f = (b ^ c ^ d) & m32
            g = (3 * i + 5) % 16
        else:
            f = (c ^ (b | (d ^ m32))) & m32
            g = (7 * i) % 16
        tmp: c_uint64 = add32(add32(a, f), add32(k[i], w[g]))
        a = d
        d = c
        c = b
        b = add32(b, rotl32(tmp, s[i]))
    return [
        add32(state[0], a),
        add32(state[1], b),
        add32(state[2], c),
        add32(state[3], d),
    ]


def md5_pad(msg: List[c_uint64]) -> List[c_uint64]:
    out: List[c_uint64] = []
    mlen: c_uint64 = 0
    for b in msg:
        out.append(mask_byte(b))
        mlen = mlen + 1
    out.append(0x80)
    while (len(out) % 64) != 56:
        out.append(0)
    bit_len_lo: c_uint64 = mask32(mlen * 8)
    bit_len_hi: c_uint64 = mask32(mlen >> 29)
    for b in _word32_to_le_bytes(bit_len_lo):
        out.append(b)
    for b in _word32_to_le_bytes(bit_len_hi):
        out.append(b)
    return out


def md5_state_to_bytes(state: List[c_uint64]) -> List[c_uint64]:
    out: List[c_uint64] = []
    for i in range(4):
        for b in _word32_to_le_bytes(state[i]):
            out.append(b)
    return out


def md5_digest_bytes(msg: List[c_uint64]) -> List[c_uint64]:
    padded: List[c_uint64] = md5_pad(msg)
    state: List[c_uint64] = md5_init()
    total: int = len(padded)
    offset: int = 0
    while offset < total:
        block: List[c_uint64] = [padded[offset + j] for j in range(64)]
        state = md5_compress(state, block)
        offset = offset + 64
    return md5_state_to_bytes(state)


# ---------------------------------------------------------------------------
# FIPS 180-4 SHA-1
# ---------------------------------------------------------------------------


def sha1_init() -> List[c_uint64]:
    return [
        word32(0x6745, 0x2301),
        word32(0xEFCD, 0xAB89),
        word32(0x98BA, 0xDCFE),
        word32(0x1032, 0x5476),
        word32(0xC3D2, 0xE1F0),
    ]


def sha1_compress(
    state: List[c_uint64], block_bytes: List[c_uint64]
) -> List[c_uint64]:
    m32: c_uint64 = mask32_val()
    w: List[c_uint64] = []
    for i in range(16):
        b0: c_uint64 = mask_byte(block_bytes[i * 4])
        b1: c_uint64 = mask_byte(block_bytes[i * 4 + 1])
        b2: c_uint64 = mask_byte(block_bytes[i * 4 + 2])
        b3: c_uint64 = mask_byte(block_bytes[i * 4 + 3])
        w.append((b0 << 24) | (b1 << 16) | (b2 << 8) | b3)
    for j in range(16, 80):
        xv: c_uint64 = w[j - 3] ^ w[j - 8] ^ w[j - 14] ^ w[j - 16]
        w.append(rotl32(xv, 1))
    a: c_uint64 = state[0]
    b: c_uint64 = state[1]
    c: c_uint64 = state[2]
    d: c_uint64 = state[3]
    e: c_uint64 = state[4]
    k0: c_uint64 = word32(0x5A82, 0x7999)
    k1: c_uint64 = word32(0x6ED9, 0xEBA1)
    k2: c_uint64 = word32(0x8F1B, 0xBCDC)
    k3: c_uint64 = word32(0xCA62, 0xC1D6)
    for i in range(80):
        f: c_uint64 = 0
        ki: c_uint64 = 0
        if i < 20:
            f = ((b & c) | ((b ^ m32) & d)) & m32
            ki = k0
        elif i < 40:
            f = (b ^ c ^ d) & m32
            ki = k1
        elif i < 60:
            f = ((b & c) | (b & d) | (c & d)) & m32
            ki = k2
        else:
            f = (b ^ c ^ d) & m32
            ki = k3
        temp: c_uint64 = add32(add32(rotl32(a, 5), f), add32(add32(e, ki), w[i]))
        e = d
        d = c
        c = rotl32(b, 30)
        b = a
        a = temp
    return [
        add32(state[0], a),
        add32(state[1], b),
        add32(state[2], c),
        add32(state[3], d),
        add32(state[4], e),
    ]


def sha1_pad(msg: List[c_uint64]) -> List[c_uint64]:
    out: List[c_uint64] = []
    mlen: c_uint64 = 0
    for b in msg:
        out.append(mask_byte(b))
        mlen = mlen + 1
    out.append(0x80)
    while (len(out) % 64) != 56:
        out.append(0)
    bit_len_lo: c_uint64 = mask32(mlen * 8)
    bit_len_hi: c_uint64 = mask32(mlen >> 29)
    for b in _word32_to_be_bytes(bit_len_hi):
        out.append(b)
    for b in _word32_to_be_bytes(bit_len_lo):
        out.append(b)
    return out


def sha1_state_to_bytes(state: List[c_uint64]) -> List[c_uint64]:
    out: List[c_uint64] = []
    for i in range(5):
        for b in _word32_to_be_bytes(state[i]):
            out.append(b)
    return out


def sha1_digest_bytes(msg: List[c_uint64]) -> List[c_uint64]:
    padded: List[c_uint64] = sha1_pad(msg)
    state: List[c_uint64] = sha1_init()
    total: int = len(padded)
    offset: int = 0
    while offset < total:
        block: List[c_uint64] = [padded[offset + j] for j in range(64)]
        state = sha1_compress(state, block)
        offset = offset + 64
    return sha1_state_to_bytes(state)


# ---------------------------------------------------------------------------
# FIPS 180-4 SHA-512
# ---------------------------------------------------------------------------


def sha512_init() -> List[c_uint64]:
    return [
        word64(0x6A09, 0xE667, 0xF3BC, 0xC908),
        word64(0xBB67, 0xAE85, 0x84CA, 0xA73B),
        word64(0x3C6E, 0xF372, 0xFE94, 0xF82B),
        word64(0xA54F, 0xF53A, 0x5F1D, 0x36F1),
        word64(0x510E, 0x527F, 0xADE6, 0x82D1),
        word64(0x9B05, 0x688C, 0x2B3E, 0x6C1F),
        word64(0x1F83, 0xD9AB, 0xFB41, 0xBD6B),
        word64(0x5BE0, 0xCD19, 0x137E, 0x2179),
    ]


def sha512_k() -> List[c_uint64]:
    return [
        word64(0x428A, 0x2F98, 0xD728, 0xAE22),
        word64(0x7137, 0x4491, 0x23EF, 0x65CD),
        word64(0xB5C0, 0xFBCF, 0xEC4D, 0x3B2F),
        word64(0xE9B5, 0xDBA5, 0x8189, 0xDBBC),
        word64(0x3956, 0xC25B, 0xF348, 0xB538),
        word64(0x59F1, 0x11F1, 0xB605, 0xD019),
        word64(0x923F, 0x82A4, 0xAF19, 0x4F9B),
        word64(0xAB1C, 0x5ED5, 0xDA6D, 0x8118),
        word64(0xD807, 0xAA98, 0xA303, 0x0242),
        word64(0x1283, 0x5B01, 0x4570, 0x6FBE),
        word64(0x2431, 0x85BE, 0x4EE4, 0xB28C),
        word64(0x550C, 0x7DC3, 0xD5FF, 0xB4E2),
        word64(0x72BE, 0x5D74, 0xF27B, 0x896F),
        word64(0x80DE, 0xB1FE, 0x3B16, 0x96B1),
        word64(0x9BDC, 0x06A7, 0x25C7, 0x1235),
        word64(0xC19B, 0xF174, 0xCF69, 0x2694),
        word64(0xE49B, 0x69C1, 0x9EF1, 0x4AD2),
        word64(0xEFBE, 0x4786, 0x384F, 0x25E3),
        word64(0x0FC1, 0x9DC6, 0x8B8C, 0xD5B5),
        word64(0x240C, 0xA1CC, 0x77AC, 0x9C65),
        word64(0x2DE9, 0x2C6F, 0x592B, 0x0275),
        word64(0x4A74, 0x84AA, 0x6EA6, 0xE483),
        word64(0x5CB0, 0xA9DC, 0xBD41, 0xFBD4),
        word64(0x76F9, 0x88DA, 0x8311, 0x53B5),
        word64(0x983E, 0x5152, 0xEE66, 0xDFAB),
        word64(0xA831, 0xC66D, 0x2DB4, 0x3210),
        word64(0xB003, 0x27C8, 0x98FB, 0x213F),
        word64(0xBF59, 0x7FC7, 0xBEEF, 0x0EE4),
        word64(0xC6E0, 0x0BF3, 0x3DA8, 0x8FC2),
        word64(0xD5A7, 0x9147, 0x930A, 0xA725),
        word64(0x06CA, 0x6351, 0xE003, 0x826F),
        word64(0x1429, 0x2967, 0x0A0E, 0x6E70),
        word64(0x27B7, 0x0A85, 0x46D2, 0x2FFC),
        word64(0x2E1B, 0x2138, 0x5C26, 0xC926),
        word64(0x4D2C, 0x6DFC, 0x5AC4, 0x2AED),
        word64(0x5338, 0x0D13, 0x9D95, 0xB3DF),
        word64(0x650A, 0x7354, 0x8BAF, 0x63DE),
        word64(0x766A, 0x0ABB, 0x3C77, 0xB2A8),
        word64(0x81C2, 0xC92E, 0x47ED, 0xAEE6),
        word64(0x9272, 0x2C85, 0x1482, 0x353B),
        word64(0xA2BF, 0xE8A1, 0x4CF1, 0x0364),
        word64(0xA81A, 0x664B, 0xBC42, 0x3001),
        word64(0xC24B, 0x8B70, 0xD0F8, 0x9791),
        word64(0xC76C, 0x51A3, 0x0654, 0xBE30),
        word64(0xD192, 0xE819, 0xD6EF, 0x5218),
        word64(0xD699, 0x0624, 0x5565, 0xA910),
        word64(0xF40E, 0x3585, 0x5771, 0x202A),
        word64(0x106A, 0xA070, 0x32BB, 0xD1B8),
        word64(0x19A4, 0xC116, 0xB8D2, 0xD0C8),
        word64(0x1E37, 0x6C08, 0x5141, 0xAB53),
        word64(0x2748, 0x774C, 0xDF8E, 0xEB99),
        word64(0x34B0, 0xBCB5, 0xE19B, 0x48A8),
        word64(0x391C, 0x0CB3, 0xC5C9, 0x5A63),
        word64(0x4ED8, 0xAA4A, 0xE341, 0x8ACB),
        word64(0x5B9C, 0xCA4F, 0x7763, 0xE373),
        word64(0x682E, 0x6FF3, 0xD6B2, 0xB8A3),
        word64(0x748F, 0x82EE, 0x5DEF, 0xB2FC),
        word64(0x78A5, 0x636F, 0x4317, 0x2F60),
        word64(0x84C8, 0x7814, 0xA1F0, 0xAB72),
        word64(0x8CC7, 0x0208, 0x1A64, 0x39EC),
        word64(0x90BE, 0xFFFA, 0x2363, 0x1E28),
        word64(0xA450, 0x6CEB, 0xDE82, 0xBDE9),
        word64(0xBEF9, 0xA3F7, 0xB2C6, 0x7915),
        word64(0xC671, 0x78F2, 0xE372, 0x532B),
        word64(0xCA27, 0x3ECE, 0xEA26, 0x619C),
        word64(0xD186, 0xB8C7, 0x21C0, 0xC207),
        word64(0xEADA, 0x7DD6, 0xCDE0, 0xEB1E),
        word64(0xF57D, 0x4F7F, 0xEE6E, 0xD178),
        word64(0x06F0, 0x67AA, 0x7217, 0x6FBA),
        word64(0x0A63, 0x7DC5, 0xA2C8, 0x98A6),
        word64(0x113F, 0x9804, 0xBEF9, 0x0DAE),
        word64(0x1B71, 0x0B35, 0x131C, 0x471B),
        word64(0x28DB, 0x77F5, 0x2304, 0x7D84),
        word64(0x32CA, 0xAB7B, 0x40C7, 0x2493),
        word64(0x3C9E, 0xBE0A, 0x15C9, 0xBEBC),
        word64(0x431D, 0x67C4, 0x9C10, 0x0D4C),
        word64(0x4CC5, 0xD4BE, 0xCB3E, 0x42B6),
        word64(0x597F, 0x299C, 0xFC65, 0x7E2A),
        word64(0x5FCB, 0x6FAB, 0x3AD6, 0xFAEC),
        word64(0x6C44, 0x198C, 0x4A47, 0x5817),
    ]


def ch64(x: c_uint64, y: c_uint64, z: c_uint64) -> c_uint64:
    m64: c_uint64 = word64(0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF)
    return (x & y) ^ ((x ^ m64) & z)


def maj64(x: c_uint64, y: c_uint64, z: c_uint64) -> c_uint64:
    return (x & y) ^ (x & z) ^ (y & z)


def big_sigma0_64(x: c_uint64) -> c_uint64:
    return rotr64(x, 28) ^ rotr64(x, 34) ^ rotr64(x, 39)


def big_sigma1_64(x: c_uint64) -> c_uint64:
    return rotr64(x, 14) ^ rotr64(x, 18) ^ rotr64(x, 41)


def small_sigma0_64(x: c_uint64) -> c_uint64:
    return rotr64(x, 1) ^ rotr64(x, 8) ^ (x >> 7)


def small_sigma1_64(x: c_uint64) -> c_uint64:
    return rotr64(x, 19) ^ rotr64(x, 61) ^ (x >> 6)


def sha512_compress(
    state: List[c_uint64], block_bytes: List[c_uint64]
) -> List[c_uint64]:
    k: List[c_uint64] = sha512_k()
    w: List[c_uint64] = []
    for i in range(16):
        b0: c_uint64 = mask_byte(block_bytes[i * 8])
        b1: c_uint64 = mask_byte(block_bytes[i * 8 + 1])
        b2: c_uint64 = mask_byte(block_bytes[i * 8 + 2])
        b3: c_uint64 = mask_byte(block_bytes[i * 8 + 3])
        b4: c_uint64 = mask_byte(block_bytes[i * 8 + 4])
        b5: c_uint64 = mask_byte(block_bytes[i * 8 + 5])
        b6: c_uint64 = mask_byte(block_bytes[i * 8 + 6])
        b7: c_uint64 = mask_byte(block_bytes[i * 8 + 7])
        val: c_uint64 = (
            (b0 << 56)
            | (b1 << 48)
            | (b2 << 40)
            | (b3 << 32)
            | (b4 << 24)
            | (b5 << 16)
            | (b6 << 8)
            | b7
        )
        w.append(val)
    for j in range(16, 80):
        s0: c_uint64 = small_sigma0_64(w[j - 15])
        s1: c_uint64 = small_sigma1_64(w[j - 2])
        w.append(add64(add64(w[j - 16], s0), add64(w[j - 7], s1)))
    a: c_uint64 = state[0]
    b: c_uint64 = state[1]
    c: c_uint64 = state[2]
    d: c_uint64 = state[3]
    e: c_uint64 = state[4]
    f: c_uint64 = state[5]
    g: c_uint64 = state[6]
    h: c_uint64 = state[7]
    for i in range(80):
        t1: c_uint64 = add64(
            add64(add64(h, big_sigma1_64(e)), ch64(e, f, g)),
            add64(k[i], w[i]),
        )
        t2: c_uint64 = add64(big_sigma0_64(a), maj64(a, b, c))
        h = g
        g = f
        f = e
        e = add64(d, t1)
        d = c
        c = b
        b = a
        a = add64(t1, t2)
    return [
        add64(state[0], a),
        add64(state[1], b),
        add64(state[2], c),
        add64(state[3], d),
        add64(state[4], e),
        add64(state[5], f),
        add64(state[6], g),
        add64(state[7], h),
    ]


def sha512_pad(msg: List[c_uint64]) -> List[c_uint64]:
    out: List[c_uint64] = []
    mlen: c_uint64 = 0
    for b in msg:
        out.append(mask_byte(b))
        mlen = mlen + 1
    out.append(0x80)
    while (len(out) % 128) != 112:
        out.append(0)
    bit_len_hi: c_uint64 = mlen >> 61
    bit_len_lo: c_uint64 = mlen << 3
    for b in _word64_to_be_bytes(bit_len_hi):
        out.append(b)
    for b in _word64_to_be_bytes(bit_len_lo):
        out.append(b)
    return out


def sha512_state_to_bytes(state: List[c_uint64]) -> List[c_uint64]:
    out: List[c_uint64] = []
    for i in range(8):
        for b in _word64_to_be_bytes(state[i]):
            out.append(b)
    return out


def sha512_digest_bytes(msg: List[c_uint64]) -> List[c_uint64]:
    padded: List[c_uint64] = sha512_pad(msg)
    state: List[c_uint64] = sha512_init()
    total: int = len(padded)
    offset: int = 0
    while offset < total:
        block: List[c_uint64] = [padded[offset + j] for j in range(128)]
        state = sha512_compress(state, block)
        offset = offset + 128
    return sha512_state_to_bytes(state)


# ---------------------------------------------------------------------------
# RFC 2104 HMAC pad construction & constant-time compare
# ---------------------------------------------------------------------------


def hmac_pad_key(
    key: List[c_uint64], block_size: int, pad_byte: c_uint64
) -> List[c_uint64]:
    out: List[c_uint64] = []
    pb: c_uint64 = mask_byte(pad_byte)
    klen: int = len(key)
    for i in range(block_size):
        if i < klen:
            out.append(mask_byte(key[i]) ^ pb)
        else:
            out.append(pb)
    return out


def ct_compare_bytes(a: List[c_uint64], b: List[c_uint64]) -> bool:
    if len(a) != len(b):
        return False
    diff: c_uint64 = 0
    for i in range(len(a)):
        diff = diff | (mask_byte(a[i]) ^ mask_byte(b[i]))
    return diff == 0


# ---------------------------------------------------------------------------
# RFC 4122 UUID version/variant bits & hyphenated lowercase hex formatting
# ---------------------------------------------------------------------------


def uuid_set_version_variant(
    raw16: List[c_uint64], version: c_uint64
) -> List[c_uint64]:
    out: List[c_uint64] = []
    vbits: c_uint64 = (version & 15) << 4
    for i in range(16):
        b: c_uint64 = mask_byte(raw16[i])
        if i == 6:
            out.append((b & 15) | vbits)
        elif i == 8:
            out.append((b & 63) | 128)
        else:
            out.append(b)
    return out


def uuid_format_bytes(raw16: List[c_uint64]) -> List[c_uint64]:
    out: List[c_uint64] = []
    for i in range(16):
        if i == 4 or i == 6 or i == 8 or i == 10:
            out.append(45)  # '-'
        b: c_uint64 = mask_byte(raw16[i])
        out.append(_hex_nibble(b >> 4))
        out.append(_hex_nibble(b & 15))
    return out


# ---------------------------------------------------------------------------
# Verified test vectors (RFC 1321, FIPS 180-4, RFC 2104, RFC 4122)
# ---------------------------------------------------------------------------


def check_md5_empty() -> bool:
    expected: List[c_uint64] = [
        0xD4, 0x1D, 0x8C, 0xD9, 0x8F, 0x00, 0xB2, 0x04,
        0xE9, 0x80, 0x09, 0x98, 0xEC, 0xF8, 0x42, 0x7E,
    ]
    return _bytes_eq(md5_digest_bytes([]), expected)


def check_md5_abc() -> bool:
    expected: List[c_uint64] = [
        0x90, 0x01, 0x50, 0x98, 0x3C, 0xD2, 0x4F, 0xB0,
        0xD6, 0x96, 0x3F, 0x7D, 0x28, 0xE1, 0x7F, 0x72,
    ]
    return _bytes_eq(md5_digest_bytes([97, 98, 99]), expected)


def check_sha1_empty() -> bool:
    expected: List[c_uint64] = [
        0xDA, 0x39, 0xA3, 0xEE, 0x5E, 0x6B, 0x4B, 0x0D, 0x32, 0x55,
        0xBF, 0xEF, 0x95, 0x60, 0x18, 0x90, 0xAF, 0xD8, 0x07, 0x09,
    ]
    return _bytes_eq(sha1_digest_bytes([]), expected)


def check_sha1_abc() -> bool:
    expected: List[c_uint64] = [
        0xA9, 0x99, 0x3E, 0x36, 0x47, 0x06, 0x81, 0x6A, 0xBA, 0x3E,
        0x25, 0x71, 0x78, 0x50, 0xC2, 0x6C, 0x9C, 0xD0, 0xD8, 0x9D,
    ]
    return _bytes_eq(sha1_digest_bytes([97, 98, 99]), expected)


def check_sha512_empty() -> bool:
    expected: List[c_uint64] = [
        0xCF, 0x83, 0xE1, 0x35, 0x7E, 0xEF, 0xB8, 0xBD,
        0xF1, 0x54, 0x28, 0x50, 0xD6, 0x6D, 0x80, 0x07,
        0xD6, 0x20, 0xE4, 0x05, 0x0B, 0x57, 0x15, 0xDC,
        0x83, 0xF4, 0xA9, 0x21, 0xD3, 0x6C, 0xE9, 0xCE,
        0x47, 0xD0, 0xD1, 0x3C, 0x5D, 0x85, 0xF2, 0xB0,
        0xFF, 0x83, 0x18, 0xD2, 0x87, 0x7E, 0xEC, 0x2F,
        0x63, 0xB9, 0x31, 0xBD, 0x47, 0x41, 0x7A, 0x81,
        0xA5, 0x38, 0x32, 0x7A, 0xF9, 0x27, 0xDA, 0x3E,
    ]
    return _bytes_eq(sha512_digest_bytes([]), expected)


def check_sha512_abc() -> bool:
    expected: List[c_uint64] = [
        0xDD, 0xAF, 0x35, 0xA1, 0x93, 0x61, 0x7A, 0xBA,
        0xCC, 0x41, 0x73, 0x49, 0xAE, 0x20, 0x41, 0x31,
        0x12, 0xE6, 0xFA, 0x4E, 0x89, 0xA9, 0x7E, 0xA2,
        0x0A, 0x9E, 0xEE, 0xE6, 0x4B, 0x55, 0xD3, 0x9A,
        0x21, 0x92, 0x99, 0x2A, 0x27, 0x4F, 0xC1, 0xA8,
        0x36, 0xBA, 0x3C, 0x23, 0xA3, 0xFE, 0xEB, 0xBD,
        0x45, 0x4D, 0x44, 0x23, 0x64, 0x3C, 0xE8, 0x0E,
        0x2A, 0x9A, 0xC9, 0x4F, 0xA5, 0x4C, 0xA4, 0x9F,
    ]
    return _bytes_eq(sha512_digest_bytes([97, 98, 99]), expected)


def check_ct_compare() -> bool:
    a: List[c_uint64] = [1, 2, 3, 4]
    b: List[c_uint64] = [1, 2, 3, 4]
    c: List[c_uint64] = [1, 2, 9, 4]
    d: List[c_uint64] = [1, 2, 3]
    return (
        ct_compare_bytes(a, b)
        and (not ct_compare_bytes(a, c))
        and (not ct_compare_bytes(a, d))
        and ct_compare_bytes([], [])
    )


def check_hmac_pad_and_uuid() -> bool:
    ipad: List[c_uint64] = hmac_pad_key([0x36, 0x00], 4, 0x36)
    if not _bytes_eq(ipad, [0x00, 0x36, 0x36, 0x36]):
        return False
    raw: List[c_uint64] = [
        0x00, 0x11, 0x22, 0x33, 0x44, 0x55, 0xFF, 0x77,
        0xFF, 0x99, 0xAA, 0xBB, 0xCC, 0xDD, 0xEE, 0xFF,
    ]
    v4: List[c_uint64] = uuid_set_version_variant(raw, 4)
    return (
        (v4[6] >> 4) == 4
        and (v4[8] >> 6) == 2
        and len(uuid_format_bytes(v4)) == 36
    )


@lemma
@by("native_decide")
def lemma_md5_empty_rfc1321() -> bool:
    return check_md5_empty()


@lemma
@by("native_decide")
def lemma_md5_abc_rfc1321() -> bool:
    return check_md5_abc()


@lemma
@by("native_decide")
def lemma_sha1_empty_fips() -> bool:
    return check_sha1_empty()


@lemma
@by("native_decide")
def lemma_sha1_abc_fips() -> bool:
    return check_sha1_abc()


@lemma
@by("native_decide")
def lemma_sha512_empty_fips() -> bool:
    return check_sha512_empty()


@lemma
@by("native_decide")
def lemma_sha512_abc_fips() -> bool:
    return check_sha512_abc()


@lemma
@by("native_decide")
def lemma_ct_compare_bytes() -> bool:
    return check_ct_compare()


@lemma
@by("native_decide")
def lemma_hmac_pad_and_uuid_bits() -> bool:
    return check_hmac_pad_and_uuid()
