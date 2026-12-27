# Verified RFC 3986 percent-encoding and IPv4 / CIDR parsing & formatting.

from ctypes import c_uint64
from typing import Annotated, List

from py2many.theorem import by, lemma

ByteVal = Annotated[int, b -> 0 <= b <= 255]
PrefixLen = Annotated[int, p -> 0 <= p <= 32]


def _bytes_eq(a: List[c_uint64], b: List[c_uint64]) -> bool:
    if len(a) != len(b):
        return False
    for i in range(len(a)):
        if a[i] != b[i]:
            return False
    return True


def _contains_u64(xs: List[c_uint64], target: c_uint64) -> bool:
    for i in range(len(xs)):
        if xs[i] == target:
            return True
    return False


# ---------------------------------------------------------------------------
# RFC 3986 Percent-Encoding
# ---------------------------------------------------------------------------


def mask_byte(x: c_uint64) -> c_uint64:
    return x & 255


def mask_nibble(x: c_uint64) -> c_uint64:
    return x & 15


def mask32_val() -> c_uint64:
    hi: c_uint64 = 0xFFFF
    lo: c_uint64 = 0xFFFF
    return (hi << 16) | lo


def ipv4_u32(a: c_uint64, b: c_uint64, c: c_uint64, d: c_uint64) -> c_uint64:
    return (a << 24) | (b << 16) | (c << 8) | d


def ipv4_invalid_val() -> c_uint64:
    one: c_uint64 = 1
    return one << 32


def is_unreserved_byte(b: c_uint64) -> bool:
    c: c_uint64 = mask_byte(b)
    if c >= 65 and c <= 90:  # 'A'..'Z'
        return True
    if c >= 97 and c <= 122:  # 'a'..'z'
        return True
    if c >= 48 and c <= 57:  # '0'..'9'
        return True
    if c == 45:  # '-'
        return True
    if c == 46:  # '.'
        return True
    if c == 95:  # '_'
        return True
    if c == 126:  # '~'
        return True
    return False


def url_hex_upper(n: c_uint64) -> c_uint64:
    v: c_uint64 = mask_nibble(n)
    if v < 10:
        return 48 + v
    return 55 + v  # 'A' (65) - 10


def url_hex_val(b: c_uint64) -> c_uint64:
    c: c_uint64 = mask_byte(b)
    res: c_uint64 = 255
    if c >= 48 and c <= 57:
        res = c - 48
    elif c >= 65 and c <= 70:
        res = (c - 65) + 10
    elif c >= 97 and c <= 102:
        res = (c - 97) + 10
    return res


def url_quote_bytes(
    data: List[c_uint64], safe_bytes: List[c_uint64]
) -> List[c_uint64]:
    out: List[c_uint64] = []
    for i in range(len(data)):
        b: c_uint64 = mask_byte(data[i])
        if is_unreserved_byte(b) or _contains_u64(safe_bytes, b):
            out.append(b)
        else:
            out.append(37)  # '%'
            out.append(url_hex_upper(mask_nibble(b >> 4)))
            out.append(url_hex_upper(mask_nibble(b)))
    return out


def url_unquote_bytes(data: List[c_uint64]) -> List[c_uint64]:
    out: List[c_uint64] = []
    n: int = len(data)
    i: int = 0
    while i < n:
        b: c_uint64 = mask_byte(data[i])
        if b == 37 and i + 2 < n:
            hi: c_uint64 = url_hex_val(data[i + 1])
            lo: c_uint64 = url_hex_val(data[i + 2])
            if hi < 16 and lo < 16:
                out.append((hi << 4) | lo)
                i = i + 3
                continue
        out.append(b)
        i = i + 1
    return out


# ---------------------------------------------------------------------------
# IPv4 Dotted-Quad Parser, Formatter, and CIDR Helpers
# ---------------------------------------------------------------------------


def ipv4_mask32(x: c_uint64) -> c_uint64:
    return x & mask32_val()


def ipv4_parse_u32(data: List[c_uint64]) -> c_uint64:
    """Parse ASCII dotted-quad IPv4 bytes into a 32-bit unsigned integer.

    Returns 0x100000000 (invalid sentinel > 0xFFFFFFFF) on any parse error.
    """
    invalid: c_uint64 = ipv4_invalid_val()
    n: int = len(data)
    if n < 7 or n > 15:
        return invalid

    result: c_uint64 = 0
    octets: int = 0
    i: int = 0
    while i < n:
        if octets >= 4:
            return invalid
        first: c_uint64 = mask_byte(data[i])
        if first < 48 or first > 57:
            return invalid
        digits: int = 0
        val: c_uint64 = 0
        while i < n:
            ch: c_uint64 = mask_byte(data[i])
            if ch == 46:  # '.'
                break
            if ch < 48 or ch > 57:
                return invalid
            if digits == 1 and first == 48:
                # Leading zero rejected (e.g. "01")
                return invalid
            if digits >= 3:
                return invalid
            val = val * 10 + (ch - 48)
            digits = digits + 1
            i = i + 1
        if digits == 0 or val > 255:
            return invalid
        result = ipv4_mask32((result << 8) | val)
        octets = octets + 1
        if i < n:
            if data[i] != 46:
                return invalid
            i = i + 1
            if i == n:
                # Trailing dot rejected
                return invalid
    if octets != 4:
        return invalid
    return result


def _append_octet_bytes(out: List[c_uint64], v: c_uint64) -> List[c_uint64]:
    res: List[c_uint64] = []
    for i in range(len(out)):
        res.append(out[i])
    val: c_uint64 = mask_byte(v)
    if val >= 100:
        res.append(48 + (val // 100))
        res.append(48 + ((val // 10) % 10))
        res.append(48 + (val % 10))
    elif val >= 10:
        res.append(48 + (val // 10))
        res.append(48 + (val % 10))
    else:
        res.append(48 + val)
    return res


def ipv4_format_bytes(addr: c_uint64) -> List[c_uint64]:
    a: c_uint64 = ipv4_mask32(addr)
    out: List[c_uint64] = []
    out = _append_octet_bytes(out, mask_byte(a >> 24))
    out.append(46)
    out = _append_octet_bytes(out, mask_byte(a >> 16))
    out.append(46)
    out = _append_octet_bytes(out, mask_byte(a >> 8))
    out.append(46)
    out = _append_octet_bytes(out, mask_byte(a))
    return out


def ipv4_prefix_mask(plen: c_uint64) -> c_uint64:
    m: c_uint64 = mask32_val()
    res: c_uint64 = 0
    if plen == 0:
        res = 0
    elif plen >= 32:
        res = m
    else:
        shift: c_uint64 = 32 - plen
        res = ipv4_mask32(m << shift)
    return res


def ipv4_hostmask(plen: c_uint64) -> c_uint64:
    m: c_uint64 = mask32_val()
    p: c_uint64 = ipv4_prefix_mask(plen)
    return p ^ m


def ipv4_in_network(addr: c_uint64, net_addr: c_uint64, plen: c_uint64) -> bool:
    mask: c_uint64 = ipv4_prefix_mask(plen)
    return (ipv4_mask32(addr) & mask) == (ipv4_mask32(net_addr) & mask)


def ipv4_is_loopback(addr: c_uint64) -> bool:
    return ipv4_in_network(addr, ipv4_u32(127, 0, 0, 0), 8)


def ipv4_is_multicast(addr: c_uint64) -> bool:
    return ipv4_in_network(addr, ipv4_u32(224, 0, 0, 0), 4)


def ipv4_is_private(addr: c_uint64) -> bool:
    a: c_uint64 = ipv4_mask32(addr)
    # CPython 3.12 _IPv4Constants._private_networks_exceptions
    if a == ipv4_u32(192, 0, 0, 9) or a == ipv4_u32(192, 0, 0, 10):
        return False
    if ipv4_in_network(a, ipv4_u32(0, 0, 0, 0), 8):  # 0.0.0.0/8
        return True
    if ipv4_in_network(a, ipv4_u32(10, 0, 0, 0), 8):  # 10.0.0.0/8
        return True
    if ipv4_in_network(a, ipv4_u32(127, 0, 0, 0), 8):  # 127.0.0.0/8
        return True
    if ipv4_in_network(a, ipv4_u32(169, 254, 0, 0), 16):  # 169.254.0.0/16
        return True
    if ipv4_in_network(a, ipv4_u32(172, 16, 0, 0), 12):  # 172.16.0.0/12
        return True
    if ipv4_in_network(a, ipv4_u32(192, 0, 0, 0), 24):  # 192.0.0.0/24
        return True
    if ipv4_in_network(a, ipv4_u32(192, 0, 0, 170), 31):  # 192.0.0.170/31
        return True
    if ipv4_in_network(a, ipv4_u32(192, 0, 2, 0), 24):  # 192.0.2.0/24
        return True
    if ipv4_in_network(a, ipv4_u32(192, 168, 0, 0), 16):  # 192.168.0.0/16
        return True
    if ipv4_in_network(a, ipv4_u32(198, 18, 0, 0), 15):  # 198.18.0.0/15
        return True
    if ipv4_in_network(a, ipv4_u32(198, 51, 100, 0), 24):  # 198.51.100.0/24
        return True
    if ipv4_in_network(a, ipv4_u32(203, 0, 113, 0), 24):  # 203.0.113.0/24
        return True
    if ipv4_in_network(a, ipv4_u32(240, 0, 0, 0), 4):  # 240.0.0.0/4
        return True
    if a == mask32_val():  # 255.255.255.255/32
        return True
    return False


def ipv4_is_global(addr: c_uint64) -> bool:
    a: c_uint64 = ipv4_mask32(addr)
    if ipv4_in_network(a, ipv4_u32(100, 64, 0, 0), 10):  # 100.64.0.0/10
        return False
    return not ipv4_is_private(a)


# ---------------------------------------------------------------------------
# Proof Checks & Lean 4 Theorems
# ---------------------------------------------------------------------------


def _check_url_hex_roundtrip() -> bool:
    i: c_uint64 = 0
    while i < 16:
        if url_hex_val(url_hex_upper(i)) != i:
            return False
        i = i + 1
    return True


def _check_url_quote_unquote_roundtrip() -> bool:
    s1: List[c_uint64] = [104, 101, 108, 108, 111, 32, 119, 111, 114, 108, 100]
    s2: List[c_uint64] = [47, 97, 37, 98, 63, 99, 61, 49, 38, 100]
    s3: List[c_uint64] = [0, 127, 128, 255, 65, 90, 97, 122, 48, 57, 45, 46, 95, 126]
    q1: List[c_uint64] = url_quote_bytes(s1, [])
    q2: List[c_uint64] = url_quote_bytes(s2, [47])
    q3: List[c_uint64] = url_quote_bytes(s3, [])
    return (
        _bytes_eq(url_unquote_bytes(q1), s1)
        and _bytes_eq(url_unquote_bytes(q2), s2)
        and _bytes_eq(url_unquote_bytes(q3), s3)
        and _bytes_eq(
            url_quote_bytes([47, 32, 97], [47]), [47, 37, 50, 48, 97]
        )
    )


def _check_ipv4_roundtrips() -> bool:
    a0: c_uint64 = ipv4_u32(0, 0, 0, 0)
    a1: c_uint64 = ipv4_u32(127, 0, 0, 1)
    a2: c_uint64 = ipv4_u32(192, 168, 1, 42)
    a3: c_uint64 = ipv4_u32(10, 0, 0, 1)
    a4: c_uint64 = ipv4_u32(255, 255, 255, 255)
    return (
        ipv4_parse_u32(ipv4_format_bytes(a0)) == a0
        and ipv4_parse_u32(ipv4_format_bytes(a1)) == a1
        and ipv4_parse_u32(ipv4_format_bytes(a2)) == a2
        and ipv4_parse_u32(ipv4_format_bytes(a3)) == a3
        and ipv4_parse_u32(ipv4_format_bytes(a4)) == a4
    )


def _check_ipv4_invalid() -> bool:
    inv: c_uint64 = ipv4_invalid_val()
    # "01.2.3.4"
    leading_zero: List[c_uint64] = [48, 49, 46, 50, 46, 51, 46, 52]
    # "256.0.0.1"
    overflow: List[c_uint64] = [50, 53, 54, 46, 48, 46, 48, 46, 49]
    # "1.2.3"
    short_addr: List[c_uint64] = [49, 46, 50, 46, 51]
    # "1.2.3.4."
    trailing_dot: List[c_uint64] = [49, 46, 50, 46, 51, 46, 52, 46]
    # "1.2.3.a"
    non_digit: List[c_uint64] = [49, 46, 50, 46, 51, 46, 97]
    return (
        ipv4_parse_u32([]) == inv
        and ipv4_parse_u32(leading_zero) == inv
        and ipv4_parse_u32(overflow) == inv
        and ipv4_parse_u32(short_addr) == inv
        and ipv4_parse_u32(trailing_dot) == inv
        and ipv4_parse_u32(non_digit) == inv
    )


@lemma
@by("native_decide")
def lemma_url_unreserved_ascii() -> bool:
    return (
        is_unreserved_byte(65)
        and is_unreserved_byte(122)
        and is_unreserved_byte(48)
        and is_unreserved_byte(45)
        and is_unreserved_byte(126)
        and not is_unreserved_byte(32)
        and not is_unreserved_byte(47)
        and not is_unreserved_byte(37)
    )


@lemma
@by("native_decide")
def lemma_url_hex_roundtrip() -> bool:
    return _check_url_hex_roundtrip()


@lemma
@by("native_decide")
def lemma_url_quote_unquote_roundtrip() -> bool:
    return _check_url_quote_unquote_roundtrip()


@lemma
@by("native_decide")
def lemma_ipv4_parse_format_roundtrip() -> bool:
    return _check_ipv4_roundtrips()


@lemma
@by("native_decide")
def lemma_ipv4_parse_invalid() -> bool:
    return _check_ipv4_invalid()


def _check_ipv4_prefix_mask_bounds() -> bool:
    m: c_uint64 = mask32_val()
    p24: c_uint64 = ipv4_prefix_mask(24)
    h24: c_uint64 = ipv4_hostmask(24)
    return (
        ipv4_prefix_mask(0) == 0
        and ipv4_prefix_mask(8) == ipv4_u32(255, 0, 0, 0)
        and ipv4_prefix_mask(16) == ipv4_u32(255, 255, 0, 0)
        and p24 == ipv4_u32(255, 255, 255, 0)
        and ipv4_prefix_mask(25) == ipv4_u32(255, 255, 255, 128)
        and ipv4_prefix_mask(32) == m
        and h24 == 255
        and (p24 ^ h24) == m
    )


@lemma
@by("native_decide")
def lemma_ipv4_prefix_mask_bounds() -> bool:
    return _check_ipv4_prefix_mask_bounds()


@lemma
@by("native_decide")
def lemma_ipv4_in_network() -> bool:
    return (
        ipv4_in_network(ipv4_u32(192, 168, 1, 5), ipv4_u32(192, 168, 1, 0), 24)
        and not ipv4_in_network(ipv4_u32(192, 168, 2, 5), ipv4_u32(192, 168, 1, 0), 24)
        and ipv4_in_network(ipv4_u32(8, 8, 8, 8), 0, 0)
        and ipv4_in_network(ipv4_u32(127, 0, 0, 1), ipv4_u32(127, 0, 0, 1), 32)
    )


@lemma
@by("native_decide")
def lemma_ipv4_classification() -> bool:
    return (
        ipv4_is_loopback(ipv4_u32(127, 0, 0, 1))
        and ipv4_is_private(ipv4_u32(10, 0, 0, 1))
        and ipv4_is_private(ipv4_u32(192, 168, 1, 1))
        and ipv4_is_private(ipv4_u32(172, 16, 0, 1))
        and not ipv4_is_private(ipv4_u32(8, 8, 8, 8))
        and not ipv4_is_private(ipv4_u32(192, 0, 0, 9))
        and ipv4_is_global(ipv4_u32(8, 8, 8, 8))
        and not ipv4_is_global(ipv4_u32(100, 64, 0, 1))
        and ipv4_is_multicast(ipv4_u32(224, 0, 0, 1))
        and not ipv4_is_multicast(ipv4_u32(8, 8, 8, 8))
    )
