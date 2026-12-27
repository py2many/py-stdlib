#![allow(dead_code)]
#![allow(clippy::assertions_on_constants)]
#![allow(clippy::bool_comparison)]
#![allow(clippy::collapsible_else_if)]
#![allow(clippy::comparison_to_empty)]
#![allow(clippy::double_parens)] // https://github.com/adsharma/py2many/issues/17
#![allow(clippy::eq_op)]
#![allow(clippy::let_with_type_underscore)]
#![allow(clippy::map_identity)]
#![allow(clippy::needless_return)]
#![allow(clippy::nonminimal_bool)]
#![allow(clippy::partialeq_to_none)]
#![allow(clippy::print_literal)]
#![allow(clippy::ptr_arg)]
#![allow(clippy::redundant_static_lifetimes)] // https://github.com/adsharma/py2many/issues/266
#![allow(clippy::unnecessary_cast)]
#![allow(clippy::upper_case_acronyms)]
#![allow(clippy::useless_vec)]
#![allow(non_camel_case_types)]
#![allow(non_snake_case)]
#![allow(non_upper_case_globals)]
#![allow(unused_imports)]
#![allow(unused_mut)]
#![allow(unused_parens)]

use std::collections;

pub type ByteVal = i32;
pub type PrefixLen = i32;
pub fn _bytes_eq(a: &Vec<u64>, b: &Vec<u64>) -> bool {
    if a.len() as i32 != b.len() as i32 {
        return false;
    }
    for i in (0..a.len() as i32) {
        if a[i as usize] != b[i as usize] {
            return false;
        }
    }
    return true;
}

pub fn _contains_u64(xs: &Vec<u64>, target: u64) -> bool {
    for i in (0..xs.len() as i32) {
        if xs[i as usize] == target {
            return true;
        }
    }
    return false;
}

pub fn mask_byte(x: u64) -> u64 {
    return (x & (255 as u64));
}

pub fn mask_nibble(x: u64) -> u64 {
    return (x & (15 as u64));
}

pub fn mask32_val() -> u64 {
    let hi: u64 = 65535;
    let lo: u64 = 65535;
    return ((hi << (16 as u64)) | lo);
}

pub fn ipv4_u32(a: u64, b: u64, c: u64, d: u64) -> u64 {
    return ((((a << (24 as u64)) | (b << (16 as u64))) | (c << (8 as u64))) | d);
}

pub fn ipv4_invalid_val() -> u64 {
    let one: u64 = 1;
    return (one << (32 as u64));
}

pub fn is_unreserved_byte(b: u64) -> bool {
    let c: u64 = mask_byte(b);
    if c >= 65 && c <= 90 {
        return true;
    }
    if c >= 97 && c <= 122 {
        return true;
    }
    if c >= 48 && c <= 57 {
        return true;
    }
    if c == (45 as u64) {
        return true;
    }
    if c == (46 as u64) {
        return true;
    }
    if c == (95 as u64) {
        return true;
    }
    if c == (126 as u64) {
        return true;
    }
    return false;
}

pub fn url_hex_upper(n: u64) -> u64 {
    let v: u64 = mask_nibble(n);
    if v < (10 as u64) {
        return ((48 as u64) + v);
    }
    return ((55 as u64) + v);
}

pub fn url_hex_val(b: u64) -> u64 {
    let c: u64 = mask_byte(b);
    let mut res: u64 = 255;
    if c >= 48 && c <= 57 {
        res = (c - (48 as u64));
    } else {
        if c >= 65 && c <= 70 {
            res = ((c - (65 as u64)) + (10 as u64));
        } else {
            if c >= 97 && c <= 102 {
                res = ((c - (97 as u64)) + (10 as u64));
            }
        }
    }
    return res;
}

pub fn url_quote_bytes(data: &Vec<u64>, safe_bytes: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    for i in (0..data.len() as i32) {
        let b: u64 = mask_byte(data[i as usize]);
        if is_unreserved_byte(b) || _contains_u64(&safe_bytes, b) {
            out.push(b);
        } else {
            out.push(37);
            out.push(url_hex_upper(mask_nibble((b >> (4 as u64)))));
            out.push(url_hex_upper(mask_nibble(b)));
        }
    }
    return out;
}

pub fn url_unquote_bytes(data: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    let n: i32 = data.len() as i32;
    let mut i: i32 = 0;
    while i < n {
        let b: u64 = mask_byte(data[i as usize]);
        if b == 37 && (i + 2) < n {
            let hi: u64 = url_hex_val(data[(i + 1) as usize]);
            let lo: u64 = url_hex_val(data[(i + 2) as usize]);
            if hi < 16 && lo < 16 {
                out.push(((hi << (4 as u64)) | lo));
                i += 3;
                continue;
            }
        }
        out.push(b);
        i += 1;
    }
    return out;
}

pub fn ipv4_mask32(x: u64) -> u64 {
    return (x & mask32_val());
}

pub fn ipv4_parse_u32(data: &Vec<u64>) -> u64 {
    let invalid: u64 = ipv4_invalid_val();
    let n: i32 = data.len() as i32;
    if n < 7 || n > 15 {
        return invalid;
    }
    let mut result: u64 = 0;
    let mut octets: i32 = 0;
    let mut i: i32 = 0;
    while i < n {
        if octets >= 4 {
            return invalid;
        }
        let first: u64 = mask_byte(data[i as usize]);
        if first < 48 || first > 57 {
            return invalid;
        }
        let mut digits: i32 = 0;
        let mut val: u64 = 0;
        while i < n {
            let ch: u64 = mask_byte(data[i as usize]);
            if ch == (46 as u64) {
                break;
            }
            if ch < 48 || ch > 57 {
                return invalid;
            }
            if digits == 1 && first == 48 {
                return invalid;
            }
            if digits >= 3 {
                return invalid;
            }
            val = ((val * (10 as u64)) + (ch - (48 as u64)));
            digits += 1;
            i += 1;
        }
        if digits == 0 || val > 255 {
            return invalid;
        }
        result = ipv4_mask32(((result << (8 as u64)) | val));
        octets += 1;
        if i < n {
            if data[i as usize] != (46 as u64) {
                return invalid;
            }
            i += 1;
            if i == n {
                return invalid;
            }
        }
    }
    if octets != 4 {
        return invalid;
    }
    return result;
}

pub fn _append_octet_bytes(out: &Vec<u64>, v: u64) -> Vec<u64> {
    let mut res: Vec<u64> = vec![];
    for i in (0..out.len() as i32) {
        res.push(out[i as usize]);
    }
    let val: u64 = mask_byte(v);
    if val >= (100 as u64) {
        res.push(((48 as u64) + (val / (100 as u64))));
        res.push(((48 as u64) + ((val / (10 as u64)) % (10 as u64))));
        res.push(((48 as u64) + (val % (10 as u64))));
    } else {
        if val >= (10 as u64) {
            res.push(((48 as u64) + (val / (10 as u64))));
            res.push(((48 as u64) + (val % (10 as u64))));
        } else {
            res.push(((48 as u64) + val));
        }
    }
    return res;
}

pub fn ipv4_format_bytes(addr: u64) -> Vec<u64> {
    let a: u64 = ipv4_mask32(addr);
    let mut out: Vec<u64> = vec![];
    out = _append_octet_bytes(&out, mask_byte((a >> (24 as u64))));
    out.push(46);
    out = _append_octet_bytes(&out, mask_byte((a >> (16 as u64))));
    out.push(46);
    out = _append_octet_bytes(&out, mask_byte((a >> (8 as u64))));
    out.push(46);
    out = _append_octet_bytes(&out, mask_byte(a));
    return out;
}

pub fn ipv4_prefix_mask(plen: u64) -> u64 {
    let m: u64 = mask32_val();
    let mut res: u64 = 0;
    if plen == (0 as u64) {
        res = 0;
    } else {
        if plen >= (32 as u64) {
            res = m;
        } else {
            let shift: u64 = ((32 as u64) - plen);
            res = ipv4_mask32((m << shift));
        }
    }
    return res;
}

pub fn ipv4_hostmask(plen: u64) -> u64 {
    let m: u64 = mask32_val();
    let p: u64 = ipv4_prefix_mask(plen);
    return (p ^ m);
}

pub fn ipv4_in_network(addr: u64, net_addr: u64, plen: u64) -> bool {
    let mask: u64 = ipv4_prefix_mask(plen);
    return (ipv4_mask32(addr) & mask) == (ipv4_mask32(net_addr) & mask);
}

pub fn ipv4_is_loopback(addr: u64) -> bool {
    return ipv4_in_network(addr, ipv4_u32(127, 0, 0, 0), 8);
}

pub fn ipv4_is_multicast(addr: u64) -> bool {
    return ipv4_in_network(addr, ipv4_u32(224, 0, 0, 0), 4);
}

pub fn ipv4_is_private(addr: u64) -> bool {
    let a: u64 = ipv4_mask32(addr);
    if a == ipv4_u32(192, 0, 0, 9) || a == ipv4_u32(192, 0, 0, 10) {
        return false;
    }
    if ipv4_in_network(a, ipv4_u32(0, 0, 0, 0), 8) {
        return true;
    }
    if ipv4_in_network(a, ipv4_u32(10, 0, 0, 0), 8) {
        return true;
    }
    if ipv4_in_network(a, ipv4_u32(127, 0, 0, 0), 8) {
        return true;
    }
    if ipv4_in_network(a, ipv4_u32(169, 254, 0, 0), 16) {
        return true;
    }
    if ipv4_in_network(a, ipv4_u32(172, 16, 0, 0), 12) {
        return true;
    }
    if ipv4_in_network(a, ipv4_u32(192, 0, 0, 0), 24) {
        return true;
    }
    if ipv4_in_network(a, ipv4_u32(192, 0, 0, 170), 31) {
        return true;
    }
    if ipv4_in_network(a, ipv4_u32(192, 0, 2, 0), 24) {
        return true;
    }
    if ipv4_in_network(a, ipv4_u32(192, 168, 0, 0), 16) {
        return true;
    }
    if ipv4_in_network(a, ipv4_u32(198, 18, 0, 0), 15) {
        return true;
    }
    if ipv4_in_network(a, ipv4_u32(198, 51, 100, 0), 24) {
        return true;
    }
    if ipv4_in_network(a, ipv4_u32(203, 0, 113, 0), 24) {
        return true;
    }
    if ipv4_in_network(a, ipv4_u32(240, 0, 0, 0), 4) {
        return true;
    }
    if a == mask32_val() {
        return true;
    }
    return false;
}

pub fn ipv4_is_global(addr: u64) -> bool {
    let a: u64 = ipv4_mask32(addr);
    if ipv4_in_network(a, ipv4_u32(100, 64, 0, 0), 10) {
        return false;
    }
    return !(ipv4_is_private(a));
}

pub fn _check_url_hex_roundtrip() -> bool {
    let mut i: u64 = 0;
    while i < (16 as u64) {
        if url_hex_val(url_hex_upper(i)) != i {
            return false;
        }
        i += 1 as u64;
    }
    return true;
}

pub fn _check_url_quote_unquote_roundtrip() -> bool {
    let s1: Vec<u64> = vec![104, 101, 108, 108, 111, 32, 119, 111, 114, 108, 100];
    let s2: Vec<u64> = vec![47, 97, 37, 98, 63, 99, 61, 49, 38, 100];
    let s3: Vec<u64> = vec![0, 127, 128, 255, 65, 90, 97, 122, 48, 57, 45, 46, 95, 126];
    let q1: Vec<u64> = url_quote_bytes(&s1, &vec![]);
    let q2: Vec<u64> = url_quote_bytes(&s2, &vec![47]);
    let q3: Vec<u64> = url_quote_bytes(&s3, &vec![]);
    return _bytes_eq(&url_unquote_bytes(&q1), &s1)
        && _bytes_eq(&url_unquote_bytes(&q2), &s2)
        && _bytes_eq(&url_unquote_bytes(&q3), &s3)
        && _bytes_eq(
            &url_quote_bytes(&vec![47, 32, 97], &vec![47]),
            &vec![47, 37, 50, 48, 97],
        );
}

pub fn _check_ipv4_roundtrips() -> bool {
    let a0: u64 = ipv4_u32(0, 0, 0, 0);
    let a1: u64 = ipv4_u32(127, 0, 0, 1);
    let a2: u64 = ipv4_u32(192, 168, 1, 42);
    let a3: u64 = ipv4_u32(10, 0, 0, 1);
    let a4: u64 = ipv4_u32(255, 255, 255, 255);
    return ipv4_parse_u32(&ipv4_format_bytes(a0)) == a0
        && ipv4_parse_u32(&ipv4_format_bytes(a1)) == a1
        && ipv4_parse_u32(&ipv4_format_bytes(a2)) == a2
        && ipv4_parse_u32(&ipv4_format_bytes(a3)) == a3
        && ipv4_parse_u32(&ipv4_format_bytes(a4)) == a4;
}

pub fn _check_ipv4_invalid() -> bool {
    let inv: u64 = ipv4_invalid_val();
    let leading_zero: Vec<u64> = vec![48, 49, 46, 50, 46, 51, 46, 52];
    let overflow: Vec<u64> = vec![50, 53, 54, 46, 48, 46, 48, 46, 49];
    let short_addr: Vec<u64> = vec![49, 46, 50, 46, 51];
    let trailing_dot: Vec<u64> = vec![49, 46, 50, 46, 51, 46, 52, 46];
    let non_digit: Vec<u64> = vec![49, 46, 50, 46, 51, 46, 97];
    return ipv4_parse_u32(&vec![]) == inv
        && ipv4_parse_u32(&leading_zero) == inv
        && ipv4_parse_u32(&overflow) == inv
        && ipv4_parse_u32(&short_addr) == inv
        && ipv4_parse_u32(&trailing_dot) == inv
        && ipv4_parse_u32(&non_digit) == inv;
}

pub fn lemma_url_unreserved_ascii() -> bool {
    return is_unreserved_byte(65)
        && is_unreserved_byte(122)
        && is_unreserved_byte(48)
        && is_unreserved_byte(45)
        && is_unreserved_byte(126)
        && !(is_unreserved_byte(32))
        && !(is_unreserved_byte(47))
        && !(is_unreserved_byte(37));
}

pub fn lemma_url_hex_roundtrip() -> bool {
    return _check_url_hex_roundtrip();
}

pub fn lemma_url_quote_unquote_roundtrip() -> bool {
    return _check_url_quote_unquote_roundtrip();
}

pub fn lemma_ipv4_parse_format_roundtrip() -> bool {
    return _check_ipv4_roundtrips();
}

pub fn lemma_ipv4_parse_invalid() -> bool {
    return _check_ipv4_invalid();
}

pub fn _check_ipv4_prefix_mask_bounds() -> bool {
    let m: u64 = mask32_val();
    let p24: u64 = ipv4_prefix_mask(24);
    let h24: u64 = ipv4_hostmask(24);
    return ipv4_prefix_mask(0) == 0
        && ipv4_prefix_mask(8) == ipv4_u32(255, 0, 0, 0)
        && ipv4_prefix_mask(16) == ipv4_u32(255, 255, 0, 0)
        && p24 == ipv4_u32(255, 255, 255, 0)
        && ipv4_prefix_mask(25) == ipv4_u32(255, 255, 255, 128)
        && ipv4_prefix_mask(32) == m
        && h24 == 255
        && (p24 ^ h24) == m;
}

pub fn lemma_ipv4_prefix_mask_bounds() -> bool {
    return _check_ipv4_prefix_mask_bounds();
}

pub fn lemma_ipv4_in_network() -> bool {
    return ipv4_in_network(ipv4_u32(192, 168, 1, 5), ipv4_u32(192, 168, 1, 0), 24)
        && !(ipv4_in_network(ipv4_u32(192, 168, 2, 5), ipv4_u32(192, 168, 1, 0), 24))
        && ipv4_in_network(ipv4_u32(8, 8, 8, 8), 0, 0)
        && ipv4_in_network(ipv4_u32(127, 0, 0, 1), ipv4_u32(127, 0, 0, 1), 32);
}

pub fn lemma_ipv4_classification() -> bool {
    return ipv4_is_loopback(ipv4_u32(127, 0, 0, 1))
        && ipv4_is_private(ipv4_u32(10, 0, 0, 1))
        && ipv4_is_private(ipv4_u32(192, 168, 1, 1))
        && ipv4_is_private(ipv4_u32(172, 16, 0, 1))
        && !(ipv4_is_private(ipv4_u32(8, 8, 8, 8)))
        && !(ipv4_is_private(ipv4_u32(192, 0, 0, 9)))
        && ipv4_is_global(ipv4_u32(8, 8, 8, 8))
        && !(ipv4_is_global(ipv4_u32(100, 64, 0, 1)))
        && ipv4_is_multicast(ipv4_u32(224, 0, 0, 1))
        && !(ipv4_is_multicast(ipv4_u32(8, 8, 8, 8)));
}
