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
pub fn word32(hi: u64, lo: u64) -> u64 {
    let sixteen: u64 = 16;
    return ((hi << sixteen) | lo);
}

pub fn mask_byte(x: u64) -> u64 {
    let m: u64 = 255;
    return (x & m);
}

pub fn mask_u16(x: u64) -> u64 {
    let m: u64 = 65535;
    return (x & m);
}

pub fn zlib_header_valid(cmf: u64, flg: u64) -> bool {
    let c: u64 = mask_byte(cmf);
    let f: u64 = mask_byte(flg);
    let m15: u64 = 15;
    let s4: u64 = 4;
    let s8: u64 = 8;
    let d31: u64 = 31;
    let cm: u64 = (c & m15);
    let cinfo: u64 = (c >> s4);
    if cm != (8 as u64) {
        return false;
    }
    if cinfo > (7 as u64) {
        return false;
    }
    let combined: u64 = ((c << s8) | f);
    if (combined % d31) != (0 as u64) {
        return false;
    }
    return true;
}

pub fn zlib_adler32_update(adler: u64, data: &Vec<u64>) -> u64 {
    let s16: u64 = 16;
    let mut s1: u64 = mask_u16(adler);
    let mut s2: u64 = mask_u16((adler >> s16));
    let mod_val: u64 = 65521;
    let n: i32 = data.len() as i32;
    let mut i: i32 = 0;
    while i < n {
        let b: u64 = mask_byte(data[i as usize]);
        s1 = ((s1 + b) % mod_val);
        s2 = ((s2 + s1) % mod_val);
        i += 1;
    }
    return ((s2 << s16) | s1);
}

pub fn zlib_adler32(data: &Vec<u64>) -> u64 {
    return zlib_adler32_update(1, data);
}

pub fn _read_u16_le(buf: &Vec<u64>, pos: i32) -> u64 {
    let s8: u64 = 8;
    let lo: u64 = mask_byte(buf[pos as usize]);
    let hi: u64 = mask_byte(buf[(pos + 1) as usize]);
    return (lo | (hi << s8));
}

pub fn _read_u32_be(buf: &Vec<u64>, pos: i32) -> u64 {
    let s24: u64 = 24;
    let s16: u64 = 16;
    let s8: u64 = 8;
    let b0: u64 = mask_byte(buf[pos as usize]);
    let b1: u64 = mask_byte(buf[(pos + 1) as usize]);
    let b2: u64 = mask_byte(buf[(pos + 2) as usize]);
    let b3: u64 = mask_byte(buf[(pos + 3) as usize]);
    return ((((b0 << s24) | (b1 << s16)) | (b2 << s8)) | b3);
}

pub fn zlib_compress_stored(data: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    out.push(120);
    out.push(1);
    let m16: u64 = 65535;
    let s8: u64 = 8;
    let s16: u64 = 16;
    let s24: u64 = 24;
    let n: i32 = data.len() as i32;
    let mut pos: i32 = 0;
    if n == 0 {
        out.push(1);
        out.push(0);
        out.push(0);
        out.push(mask_byte(m16));
        out.push(mask_byte((m16 >> s8)));
    } else {
        while pos < n {
            let rem: i32 = (n - pos);
            let mut chunk: i32 = rem;
            if chunk > 65535 {
                chunk = 65535;
            }
            let mut is_final: u64 = 0;
            if (pos + chunk) >= n {
                is_final = 1;
            }
            out.push(is_final);
            let mut clen: u64 = 0;
            let mut k: i32 = 0;
            while k < chunk {
                clen += 1 as u64;
                k += 1;
            }
            let nlen: u64 = (clen ^ m16);
            out.push(mask_byte(clen));
            out.push(mask_byte((clen >> s8)));
            out.push(mask_byte(nlen));
            out.push(mask_byte((nlen >> s8)));
            let mut j: i32 = 0;
            while j < chunk {
                out.push(mask_byte(data[(pos + j) as usize]));
                j += 1;
            }
            pos += chunk;
        }
    }
    let checksum: u64 = zlib_adler32(data);
    out.push(mask_byte((checksum >> s24)));
    out.push(mask_byte((checksum >> s16)));
    out.push(mask_byte((checksum >> s8)));
    out.push(mask_byte(checksum));
    return out;
}

pub fn zlib_decompress_stored(stream: &Vec<u64>) -> Vec<u64> {
    let slen: i32 = stream.len() as i32;
    let mut out: Vec<u64> = vec![];
    if slen < 11 {
        return out;
    }
    let cmf: u64 = stream[0 as usize];
    let flg: u64 = stream[1 as usize];
    if !(zlib_header_valid(cmf, flg)) {
        return out;
    }
    let m32: u64 = 32;
    if (flg & m32) != (0 as u64) {
        return out;
    }
    let m1: u64 = 1;
    let s1: u64 = 1;
    let m3: u64 = 3;
    let m16: u64 = 65535;
    let mut pos: i32 = 2;
    let mut done: bool = false;
    while !(done) {
        if (pos + 5) > slen {
            return vec![] as Vec<u64>;
        }
        let hdr: u64 = mask_byte(stream[pos as usize]);
        pos += 1;
        let bfinal: u64 = (hdr & m1);
        let btype: u64 = ((hdr >> s1) & m3);
        if btype != (0 as u64) {
            return vec![] as Vec<u64>;
        }
        let clen: u64 = _read_u16_le(stream, pos);
        let nlen: u64 = _read_u16_le(stream, (pos + 2));
        pos += 4;
        if (clen ^ nlen) != m16 {
            return vec![] as Vec<u64>;
        }
        let mut cu: u64 = 0;
        let mut j: i32 = 0;
        while cu < clen {
            if (pos + j) >= slen {
                return vec![] as Vec<u64>;
            }
            out.push(mask_byte(stream[(pos + j) as usize]));
            cu += 1 as u64;
            j += 1;
        }
        pos += j;
        if bfinal == (1 as u64) {
            done = true;
        }
    }
    if (pos + 4) > slen {
        return vec![] as Vec<u64>;
    }
    let expected: u64 = _read_u32_be(stream, pos);
    let actual: u64 = zlib_adler32(&out);
    if actual != expected {
        return vec![] as Vec<u64>;
    }
    return out;
}

pub fn deflate_fixed_litlen_bits(sym: u64) -> u64 {
    let mut r: u64 = 0;
    if sym <= (143 as u64) {
        r = 8;
    } else {
        if sym <= (255 as u64) {
            r = 9;
        } else {
            if sym <= (279 as u64) {
                r = 7;
            } else {
                if sym <= (287 as u64) {
                    r = 8;
                }
            }
        }
    }
    return r;
}

pub fn deflate_len_base(code: u64) -> u64 {
    return match code {
        257 => 3,
        258 => 4,
        259 => 5,
        260 => 6,
        261 => 7,
        262 => 8,
        263 => 9,
        264 => 10,
        265 => 11,
        266 => 13,
        267 => 15,
        268 => 17,
        269 => 19,
        270 => 23,
        271 => 27,
        272 => 31,
        273 => 35,
        274 => 43,
        275 => 51,
        276 => 59,
        277 => 67,
        278 => 83,
        279 => 99,
        280 => 115,
        281 => 131,
        282 => 163,
        283 => 195,
        284 => 227,
        285 => 258,
        _ => 0,
    };
}

pub fn deflate_dist_base(code: u64) -> u64 {
    return match code {
        0 => 1,
        1 => 2,
        2 => 3,
        3 => 4,
        4 => 5,
        5 => 7,
        6 => 9,
        7 => 13,
        8 => 17,
        9 => 25,
        10 => 33,
        11 => 49,
        12 => 65,
        13 => 97,
        14 => 129,
        15 => 193,
        16 => 257,
        17 => 385,
        18 => 513,
        19 => 769,
        20 => 1025,
        21 => 1537,
        22 => 2049,
        23 => 3073,
        24 => 4097,
        25 => 6145,
        26 => 8193,
        27 => 12289,
        28 => 16385,
        29 => 24577,
        _ => 0,
    };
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

pub fn check_header_valid() -> bool {
    let c1: bool = zlib_header_valid(120, 1);
    let c2: bool = zlib_header_valid(120, 156);
    let c3: bool = zlib_header_valid(120, 218);
    let c4: bool = !(zlib_header_valid(120, 0));
    let c5: bool = !(zlib_header_valid(121, 1));
    let c6: bool = !(zlib_header_valid(136, 0));
    let c7: bool = (((120 * 256) + 1) % 31) == 0;
    let c8: bool = (((120 * 256) + 156) % 31) == 0;
    let c9: bool = (((120 * 256) + 218) % 31) == 0;
    return c1 && c2 && c3 && c4 && c5 && c6 && c7 && c8 && c9;
}

pub fn check_adler32_wikipedia() -> bool {
    let wiki: Vec<u64> = vec![87, 105, 107, 105, 112, 101, 100, 105, 97];
    let expected: u64 = word32(4582, 920);
    let c1: bool = zlib_adler32(&wiki) == expected;
    let c2: bool = zlib_adler32(&vec![]) == (1 as u64);
    return c1 && c2;
}

pub fn check_stored_roundtrip() -> bool {
    let sample: Vec<u64> = vec![104, 101, 108, 108, 111];
    let enc: Vec<u64> = zlib_compress_stored(&sample);
    let dec: Vec<u64> = zlib_decompress_stored(&enc);
    let c1: bool = _bytes_eq(&sample, &dec);
    let enc_empty: Vec<u64> = zlib_compress_stored(&vec![]);
    let dec_empty: Vec<u64> = zlib_decompress_stored(&enc_empty);
    let c2: bool = (dec_empty.len() as i32 as i32) == 0;
    let c3: bool = zlib_header_valid(enc[0 as usize], enc[1 as usize]);
    return c1 && c2 && c3;
}

pub fn check_fixed_huffman_tables() -> bool {
    let b0: bool = deflate_fixed_litlen_bits(0) == (8 as u64);
    let b1: bool = deflate_fixed_litlen_bits(143) == (8 as u64);
    let b2: bool = deflate_fixed_litlen_bits(144) == (9 as u64);
    let b3: bool = deflate_fixed_litlen_bits(255) == (9 as u64);
    let b4: bool = deflate_fixed_litlen_bits(256) == (7 as u64);
    let b5: bool = deflate_fixed_litlen_bits(279) == (7 as u64);
    let b6: bool = deflate_fixed_litlen_bits(280) == (8 as u64);
    let b7: bool = deflate_fixed_litlen_bits(287) == (8 as u64);
    let l1: bool = deflate_len_base(257) == (3 as u64);
    let l2: bool = deflate_len_base(285) == (258 as u64);
    let d1: bool = deflate_dist_base(0) == (1 as u64);
    let d2: bool = deflate_dist_base(29) == (24577 as u64);
    return b0 && b1 && b2 && b3 && b4 && b5 && b6 && b7 && l1 && l2 && d1 && d2;
}

pub fn lemma_zlib_header_valid() -> bool {
    return check_header_valid();
}

pub fn lemma_adler32_wikipedia() -> bool {
    return check_adler32_wikipedia();
}

pub fn lemma_stored_roundtrip() -> bool {
    return check_stored_roundtrip();
}

pub fn lemma_fixed_huffman_tables() -> bool {
    return check_fixed_huffman_tables();
}
