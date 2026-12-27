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
pub type B64Idx = i32;
pub type B32Idx = i32;
pub fn word32(hi: u64, lo: u64) -> u64 {
    return ((hi << (16 as u64)) | lo);
}

pub fn mask32_val() -> u64 {
    return word32(65535, 65535);
}

pub fn mask_byte(x: u64) -> u64 {
    return (x & (255 as u64));
}

pub fn mask32(x: u64) -> u64 {
    return (x & mask32_val());
}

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

pub fn b64_encode_char(idx: u64, urlsafe: bool) -> u64 {
    let v: u64 = (idx & (63 as u64));
    let mut res: u64 = 47;
    if v < (26 as u64) {
        res = ((65 as u64) + v);
    } else {
        if v < (52 as u64) {
            res = ((97 as u64) + (v - (26 as u64)));
        } else {
            if v < (62 as u64) {
                res = ((48 as u64) + (v - (52 as u64)));
            } else {
                if v == (62 as u64) {
                    if urlsafe {
                        res = 45;
                    } else {
                        res = 43;
                    }
                } else {
                    if urlsafe {
                        res = 95;
                    } else {
                        res = 47;
                    }
                }
            }
        }
    }
    return res;
}

pub fn b64_decode_char(ch: u64, urlsafe: bool) -> u64 {
    let c: u64 = mask_byte(ch);
    let mut res: u64 = 255;
    if c >= 65 && c <= 90 {
        res = (c - (65 as u64));
    } else {
        if c >= 97 && c <= 122 {
            res = ((c - (97 as u64)) + (26 as u64));
        } else {
            if c >= 48 && c <= 57 {
                res = ((c - (48 as u64)) + (52 as u64));
            } else {
                if c == (61 as u64) {
                    res = 64;
                } else {
                    if urlsafe {
                        if c == (45 as u64) {
                            res = 62;
                        } else {
                            if c == (95 as u64) {
                                res = 63;
                            }
                        }
                    } else {
                        if c == (43 as u64) {
                            res = 62;
                        } else {
                            if c == (47 as u64) {
                                res = 63;
                            }
                        }
                    }
                }
            }
        }
    }
    return res;
}

pub fn b64_encode_bytes(data: &Vec<u64>, urlsafe: bool) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    let n: i32 = data.len() as i32;
    let mut i: i32 = 0;
    while i < n {
        let b0: u64 = mask_byte(data[i as usize]);
        let rem: i32 = (n - i);
        if rem >= 3 {
            let b1: u64 = mask_byte(data[(i + 1) as usize]);
            let b2: u64 = mask_byte(data[(i + 2) as usize]);
            let triple: u64 = (((b0 << (16 as u64)) | (b1 << (8 as u64))) | b2);
            out.push(b64_encode_char(
                ((triple >> (18 as u64)) & (63 as u64)),
                urlsafe,
            ));
            out.push(b64_encode_char(
                ((triple >> (12 as u64)) & (63 as u64)),
                urlsafe,
            ));
            out.push(b64_encode_char(
                ((triple >> (6 as u64)) & (63 as u64)),
                urlsafe,
            ));
            out.push(b64_encode_char((triple & (63 as u64)), urlsafe));
        } else {
            if rem == 2 {
                let b1_2: u64 = mask_byte(data[(i + 1) as usize]);
                let pair: u64 = ((b0 << (16 as u64)) | (b1_2 << (8 as u64)));
                out.push(b64_encode_char(
                    ((pair >> (18 as u64)) & (63 as u64)),
                    urlsafe,
                ));
                out.push(b64_encode_char(
                    ((pair >> (12 as u64)) & (63 as u64)),
                    urlsafe,
                ));
                out.push(b64_encode_char(
                    ((pair >> (6 as u64)) & (63 as u64)),
                    urlsafe,
                ));
                out.push(61);
            } else {
                let single: u64 = (b0 << (16 as u64));
                out.push(b64_encode_char(
                    ((single >> (18 as u64)) & (63 as u64)),
                    urlsafe,
                ));
                out.push(b64_encode_char(
                    ((single >> (12 as u64)) & (63 as u64)),
                    urlsafe,
                ));
                out.push(61);
                out.push(61);
            }
        }
        i += 3;
    }
    return out;
}

pub fn b64_decode_bytes(data: &Vec<u64>, urlsafe: bool) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    let n: i32 = data.len() as i32;
    if (n % 4) != 0 {
        return out;
    }
    let mut i: i32 = 0;
    while i < n {
        let c0: u64 = b64_decode_char(data[i as usize], urlsafe);
        let c1: u64 = b64_decode_char(data[(i + 1) as usize], urlsafe);
        let c2: u64 = b64_decode_char(data[(i + 2) as usize], urlsafe);
        let c3: u64 = b64_decode_char(data[(i + 3) as usize], urlsafe);
        if c0 >= 64 || c1 >= 64 {
            return vec![] as Vec<u64>;
        }
        if c2 == (64 as u64) {
            if c3 != (64 as u64) {
                return vec![] as Vec<u64>;
            }
            let v1: u64 = ((c0 << (18 as u64)) | (c1 << (12 as u64)));
            out.push(mask_byte((v1 >> (16 as u64))));
        } else {
            if c3 == (64 as u64) {
                if c2 >= (64 as u64) {
                    return vec![] as Vec<u64>;
                }
                let v2: u64 = (((c0 << (18 as u64)) | (c1 << (12 as u64))) | (c2 << (6 as u64)));
                out.push(mask_byte((v2 >> (16 as u64))));
                out.push(mask_byte((v2 >> (8 as u64))));
            } else {
                if c2 >= 64 || c3 >= 64 {
                    return vec![] as Vec<u64>;
                }
                let v3: u64 =
                    ((((c0 << (18 as u64)) | (c1 << (12 as u64))) | (c2 << (6 as u64))) | c3);
                out.push(mask_byte((v3 >> (16 as u64))));
                out.push(mask_byte((v3 >> (8 as u64))));
                out.push(mask_byte(v3));
            }
        }
        i += 4;
    }
    return out;
}

pub fn b32_encode_char(idx: u64) -> u64 {
    let v: u64 = (idx & (31 as u64));
    if v < (26 as u64) {
        return ((65 as u64) + v);
    }
    return ((50 as u64) + (v - (26 as u64)));
}

pub fn b32_decode_char(ch: u64) -> u64 {
    let c: u64 = mask_byte(ch);
    let mut res: u64 = 255;
    if c >= 65 && c <= 90 {
        res = (c - (65 as u64));
    } else {
        if c >= 50 && c <= 55 {
            res = ((c - (50 as u64)) + (26 as u64));
        } else {
            if c == (61 as u64) {
                res = 64;
            }
        }
    }
    return res;
}

pub fn b32_encode_bytes(data: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    let n: i32 = data.len() as i32;
    let mut i: i32 = 0;
    while i < n {
        let rem: i32 = (n - i);
        let b0: u64 = mask_byte(data[i as usize]);
        let mut b1: u64 = 0;
        let mut b2: u64 = 0;
        let mut b3: u64 = 0;
        let mut b4: u64 = 0;
        if rem >= 2 {
            b1 = mask_byte(data[(i + 1) as usize]);
        }
        if rem >= 3 {
            b2 = mask_byte(data[(i + 2) as usize]);
        }
        if rem >= 4 {
            b3 = mask_byte(data[(i + 3) as usize]);
        }
        if rem >= 5 {
            b4 = mask_byte(data[(i + 4) as usize]);
        }
        let bits: u64 = (((((b0 << (32 as u64)) | (b1 << (24 as u64))) | (b2 << (16 as u64)))
            | (b3 << (8 as u64)))
            | b4);
        if rem >= 5 {
            out.push(b32_encode_char(((bits >> (35 as u64)) & (31 as u64))));
            out.push(b32_encode_char(((bits >> (30 as u64)) & (31 as u64))));
            out.push(b32_encode_char(((bits >> (25 as u64)) & (31 as u64))));
            out.push(b32_encode_char(((bits >> (20 as u64)) & (31 as u64))));
            out.push(b32_encode_char(((bits >> (15 as u64)) & (31 as u64))));
            out.push(b32_encode_char(((bits >> (10 as u64)) & (31 as u64))));
            out.push(b32_encode_char(((bits >> (5 as u64)) & (31 as u64))));
            out.push(b32_encode_char((bits & (31 as u64))));
        } else {
            if rem == 4 {
                out.push(b32_encode_char(((bits >> (35 as u64)) & (31 as u64))));
                out.push(b32_encode_char(((bits >> (30 as u64)) & (31 as u64))));
                out.push(b32_encode_char(((bits >> (25 as u64)) & (31 as u64))));
                out.push(b32_encode_char(((bits >> (20 as u64)) & (31 as u64))));
                out.push(b32_encode_char(((bits >> (15 as u64)) & (31 as u64))));
                out.push(b32_encode_char(((bits >> (10 as u64)) & (31 as u64))));
                out.push(b32_encode_char(((bits >> (5 as u64)) & (31 as u64))));
                out.push(61);
            } else {
                if rem == 3 {
                    out.push(b32_encode_char(((bits >> (35 as u64)) & (31 as u64))));
                    out.push(b32_encode_char(((bits >> (30 as u64)) & (31 as u64))));
                    out.push(b32_encode_char(((bits >> (25 as u64)) & (31 as u64))));
                    out.push(b32_encode_char(((bits >> (20 as u64)) & (31 as u64))));
                    out.push(b32_encode_char(((bits >> (15 as u64)) & (31 as u64))));
                    out.push(61);
                    out.push(61);
                    out.push(61);
                } else {
                    if rem == 2 {
                        out.push(b32_encode_char(((bits >> (35 as u64)) & (31 as u64))));
                        out.push(b32_encode_char(((bits >> (30 as u64)) & (31 as u64))));
                        out.push(b32_encode_char(((bits >> (25 as u64)) & (31 as u64))));
                        out.push(b32_encode_char(((bits >> (20 as u64)) & (31 as u64))));
                        out.push(61);
                        out.push(61);
                        out.push(61);
                        out.push(61);
                    } else {
                        out.push(b32_encode_char(((bits >> (35 as u64)) & (31 as u64))));
                        out.push(b32_encode_char(((bits >> (30 as u64)) & (31 as u64))));
                        out.push(61);
                        out.push(61);
                        out.push(61);
                        out.push(61);
                        out.push(61);
                        out.push(61);
                    }
                }
            }
        }
        i += 5;
    }
    return out;
}

pub fn b32_decode_bytes(data: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    let n: i32 = data.len() as i32;
    if (n % 8) != 0 {
        return out;
    }
    let mut i: i32 = 0;
    while i < n {
        let c0: u64 = b32_decode_char(data[i as usize]);
        let c1: u64 = b32_decode_char(data[(i + 1) as usize]);
        let c2: u64 = b32_decode_char(data[(i + 2) as usize]);
        let c3: u64 = b32_decode_char(data[(i + 3) as usize]);
        let c4: u64 = b32_decode_char(data[(i + 4) as usize]);
        let c5: u64 = b32_decode_char(data[(i + 5) as usize]);
        let c6: u64 = b32_decode_char(data[(i + 6) as usize]);
        let c7: u64 = b32_decode_char(data[(i + 7) as usize]);
        if c0 >= 32 || c1 >= 32 {
            return vec![] as Vec<u64>;
        }
        let mut pad: i32 = 0;
        if c2 == (64 as u64) {
            if c3 != 64 || c4 != 64 || c5 != 64 || c6 != 64 || c7 != 64 {
                return vec![] as Vec<u64>;
            }
            pad = 6;
        } else {
            if c4 == (64 as u64) {
                if c2 >= 32 || c3 >= 32 {
                    return vec![] as Vec<u64>;
                }
                if c5 != 64 || c6 != 64 || c7 != 64 {
                    return vec![] as Vec<u64>;
                }
                pad = 4;
            } else {
                if c5 == (64 as u64) {
                    if c2 >= 32 || c3 >= 32 || c4 >= 32 {
                        return vec![] as Vec<u64>;
                    }
                    if c6 != 64 || c7 != 64 {
                        return vec![] as Vec<u64>;
                    }
                    pad = 3;
                } else {
                    if c7 == (64 as u64) {
                        if c2 >= 32 || c3 >= 32 || c4 >= 32 || c5 >= 32 || c6 >= 32 {
                            return vec![] as Vec<u64>;
                        }
                        pad = 1;
                    } else {
                        if c2 >= 32 || c3 >= 32 || c4 >= 32 || c5 >= 32 || c6 >= 32 || c7 >= 32 {
                            return vec![] as Vec<u64>;
                        }
                        pad = 0;
                    }
                }
            }
        }
        let v0: u64 = c0;
        let v1: u64 = c1;
        let mut v2: u64 = 0;
        let mut v3: u64 = 0;
        let mut v4: u64 = 0;
        let mut v5: u64 = 0;
        let mut v6: u64 = 0;
        let mut v7: u64 = 0;
        if c2 < (32 as u64) {
            v2 = c2;
        }
        if c3 < (32 as u64) {
            v3 = c3;
        }
        if c4 < (32 as u64) {
            v4 = c4;
        }
        if c5 < (32 as u64) {
            v5 = c5;
        }
        if c6 < (32 as u64) {
            v6 = c6;
        }
        if c7 < (32 as u64) {
            v7 = c7;
        }
        let bits: u64 = ((((((((v0 << (35 as u64)) | (v1 << (30 as u64)))
            | (v2 << (25 as u64)))
            | (v3 << (20 as u64)))
            | (v4 << (15 as u64)))
            | (v5 << (10 as u64)))
            | (v6 << (5 as u64)))
            | v7);
        out.push(mask_byte((bits >> (32 as u64))));
        if pad <= 4 {
            out.push(mask_byte((bits >> (24 as u64))));
        }
        if pad <= 3 {
            out.push(mask_byte((bits >> (16 as u64))));
        }
        if pad <= 1 {
            out.push(mask_byte((bits >> (8 as u64))));
        }
        if pad == 0 {
            out.push(mask_byte(bits));
        }
        i += 8;
    }
    return out;
}

pub fn hex_nibble_encode(n: u64) -> u64 {
    let v: u64 = (n & (15 as u64));
    if v < (10 as u64) {
        return ((48 as u64) + v);
    }
    return ((97 as u64) + (v - (10 as u64)));
}

pub fn hex_nibble_decode(ch: u64) -> u64 {
    let c: u64 = mask_byte(ch);
    let mut res: u64 = 255;
    if c >= 48 && c <= 57 {
        res = (c - (48 as u64));
    } else {
        if c >= 97 && c <= 102 {
            res = ((c - (97 as u64)) + (10 as u64));
        } else {
            if c >= 65 && c <= 70 {
                res = ((c - (65 as u64)) + (10 as u64));
            }
        }
    }
    return res;
}

pub fn hex_encode_bytes(data: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    for b in data {
        let v: u64 = mask_byte(*b);
        out.push(hex_nibble_encode((v >> (4 as u64))));
        out.push(hex_nibble_encode((v & (15 as u64))));
    }
    return out;
}

pub fn hex_decode_bytes(data: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    let n: i32 = data.len() as i32;
    if (n % 2) != 0 {
        return out;
    }
    let mut i: i32 = 0;
    while i < n {
        let hi: u64 = hex_nibble_decode(data[i as usize]);
        let lo: u64 = hex_nibble_decode(data[(i + 1) as usize]);
        if hi >= 16 || lo >= 16 {
            return vec![] as Vec<u64>;
        }
        out.push(((hi << (4 as u64)) | lo));
        i += 2;
    }
    return out;
}

pub fn crc32_poly() -> u64 {
    return word32(60856, 33568);
}

pub fn crc32_byte_step(crc: u64, b: u64) -> u64 {
    let poly: u64 = crc32_poly();
    let m: u64 = mask32_val();
    let mut c: u64 = ((crc ^ mask_byte(b)) & m);
    for _ in (0..8) {
        if (c & (1 as u64)) != (0 as u64) {
            c = (((c >> (1 as u64)) ^ poly) & m);
        } else {
            c = ((c >> (1 as u64)) & m);
        }
    }
    return c;
}

pub fn crc32_update(value: u64, data: &Vec<u64>) -> u64 {
    let m: u64 = mask32_val();
    let mut c: u64 = ((value & m) ^ m);
    for b in data {
        c = crc32_byte_step(c, *b);
    }
    return ((c ^ m) & m);
}

pub fn adler32_update(value: u64, data: &Vec<u64>) -> u64 {
    let mod_val: u64 = 65521;
    let mut a: u64 = (value & (65535 as u64));
    let mut b: u64 = ((value >> (16 as u64)) & (65535 as u64));
    for byte_val in data {
        a = ((a + mask_byte(*byte_val)) % mod_val);
        b = ((b + a) % mod_val);
    }
    return mask32(((b << (16 as u64)) | a));
}

pub fn check_b64_rfc4648() -> bool {
    let src: Vec<u64> = vec![102, 111, 111, 98, 97, 114];
    let enc: Vec<u64> = vec![90, 109, 57, 118, 89, 109, 70, 121];
    if !(_bytes_eq(&b64_encode_bytes(&src, false), &enc)) {
        return false;
    }
    if !(_bytes_eq(&b64_decode_bytes(&enc, false), &src)) {
        return false;
    }
    if !(_bytes_eq(&b64_encode_bytes(&vec![102], false), &vec![90, 103, 61, 61])) {
        return false;
    }
    if !(_bytes_eq(&b64_decode_bytes(&vec![90, 103, 61, 61], false), &vec![102])) {
        return false;
    }
    if !(_bytes_eq(
        &b64_encode_bytes(&vec![102, 111], false),
        &vec![90, 109, 56, 61],
    )) {
        return false;
    }
    if !(_bytes_eq(
        &b64_decode_bytes(&vec![90, 109, 56, 61], false),
        &vec![102, 111],
    )) {
        return false;
    }
    let u_src: Vec<u64> = vec![251, 255, 254];
    let u_enc: Vec<u64> = vec![45, 95, 95, 45];
    return _bytes_eq(&b64_encode_bytes(&u_src, true), &u_enc)
        && _bytes_eq(&b64_decode_bytes(&u_enc, true), &u_src);
}

pub fn check_b32_rfc4648() -> bool {
    if !(_bytes_eq(
        &b32_encode_bytes(&vec![102]),
        &vec![77, 89, 61, 61, 61, 61, 61, 61],
    )) {
        return false;
    }
    if !(_bytes_eq(
        &b32_decode_bytes(&vec![77, 89, 61, 61, 61, 61, 61, 61]),
        &vec![102],
    )) {
        return false;
    }
    let src: Vec<u64> = vec![102, 111, 111, 98, 97, 114];
    let enc: Vec<u64> = vec![
        77, 90, 88, 87, 54, 89, 84, 66, 79, 73, 61, 61, 61, 61, 61, 61,
    ];
    return _bytes_eq(&b32_encode_bytes(&src), &enc) && _bytes_eq(&b32_decode_bytes(&enc), &src);
}

pub fn check_hex_roundtrip() -> bool {
    let src: Vec<u64> = vec![0, 15, 165, 222, 173, 255];
    let enc: Vec<u64> = vec![48, 48, 48, 102, 97, 53, 100, 101, 97, 100, 102, 102];
    return _bytes_eq(&hex_encode_bytes(&src), &enc) && _bytes_eq(&hex_decode_bytes(&enc), &src);
}

pub fn check_crc32_vector() -> bool {
    let msg: Vec<u64> = vec![49, 50, 51, 52, 53, 54, 55, 56, 57];
    return crc32_update(0, &msg) == word32(52212, 14630);
}

pub fn check_adler32_vector() -> bool {
    let msg: Vec<u64> = vec![87, 105, 107, 105, 112, 101, 100, 105, 97];
    return adler32_update(1, &msg) == word32(4582, 920);
}

pub fn lemma_b64_encode_decode_rfc4648() -> bool {
    return check_b64_rfc4648();
}

pub fn lemma_b32_encode_decode_rfc4648() -> bool {
    return check_b32_rfc4648();
}

pub fn lemma_hex_roundtrip() -> bool {
    return check_hex_roundtrip();
}

pub fn lemma_crc32_123456789() -> bool {
    return check_crc32_vector();
}

pub fn lemma_adler32_wikipedia() -> bool {
    return check_adler32_vector();
}
