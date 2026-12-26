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
pub type Shift32 = i32;
pub fn word32(hi: u64, lo: u64) -> u64 {
    return ((hi << (16 as u64)) | lo);
}

pub fn mask32_val() -> u64 {
    return word32(65535, 65535);
}

pub fn byte_mask_val() -> u64 {
    return word32(0, 255);
}

pub fn mask_byte(x: u64) -> u64 {
    return (x & byte_mask_val());
}

pub fn mask32(x: u64) -> u64 {
    return (x & mask32_val());
}

pub fn add32(a: u64, b: u64) -> u64 {
    return ((a + b) & mask32_val());
}

pub fn rotr32(x: u64, n: u64) -> u64 {
    let m: u64 = mask32_val();
    let v: u64 = (x & m);
    let s: u64 = (n & (31 as u64));
    if s == (0 as u64) {
        return v;
    }
    return (((v >> s) | (v << ((32 as u64) - s))) & m);
}

pub fn ch(x: u64, y: u64, z: u64) -> u64 {
    let m: u64 = mask32_val();
    return (((x & y) ^ ((x ^ m) & z)) & m);
}

pub fn maj(x: u64, y: u64, z: u64) -> u64 {
    let m: u64 = mask32_val();
    return ((((x & y) ^ (x & z)) ^ (y & z)) & m);
}

pub fn big_sigma0(x: u64) -> u64 {
    return (((rotr32(x, 2) ^ rotr32(x, 13)) ^ rotr32(x, 22)) & mask32_val());
}

pub fn big_sigma1(x: u64) -> u64 {
    return (((rotr32(x, 6) ^ rotr32(x, 11)) ^ rotr32(x, 25)) & mask32_val());
}

pub fn small_sigma0(x: u64) -> u64 {
    let v: u64 = mask32(x);
    return (((rotr32(v, 7) ^ rotr32(v, 18)) ^ (v >> (3 as u64))) & mask32_val());
}

pub fn small_sigma1(x: u64) -> u64 {
    let v: u64 = mask32(x);
    return (((rotr32(v, 17) ^ rotr32(v, 19)) ^ (v >> (10 as u64))) & mask32_val());
}

pub fn sha256_init() -> Vec<u64> {
    return vec![
        word32(27145, 58983),
        word32(47975, 44677),
        word32(15470, 62322),
        word32(42319, 62778),
        word32(20750, 21119),
        word32(39685, 26764),
        word32(8067, 55723),
        word32(23520, 52505),
    ];
}

pub fn sha256_k() -> Vec<u64> {
    return vec![
        word32(17034, 12184),
        word32(28983, 17553),
        word32(46528, 64463),
        word32(59829, 56229),
        word32(14678, 49755),
        word32(23025, 4593),
        word32(37439, 33444),
        word32(43804, 24277),
        word32(55303, 43672),
        word32(4739, 23297),
        word32(9265, 34238),
        word32(21772, 32195),
        word32(29374, 23924),
        word32(32990, 45566),
        word32(39900, 1703),
        word32(49563, 61812),
        word32(58523, 27073),
        word32(61374, 18310),
        word32(4033, 40390),
        word32(9228, 41420),
        word32(11753, 11375),
        word32(19060, 33962),
        word32(23728, 43484),
        word32(30457, 35034),
        word32(38974, 20818),
        word32(43057, 50797),
        word32(45059, 10184),
        word32(48985, 32711),
        word32(50912, 3059),
        word32(54695, 37191),
        word32(1738, 25425),
        word32(5161, 10599),
        word32(10167, 2693),
        word32(11803, 8504),
        word32(19756, 28156),
        word32(21304, 3347),
        word32(25866, 29524),
        word32(30314, 2747),
        word32(33218, 51502),
        word32(37490, 11397),
        word32(41663, 59553),
        word32(43034, 26187),
        word32(49739, 35696),
        word32(51052, 20899),
        word32(53650, 59417),
        word32(54937, 1572),
        word32(62478, 13701),
        word32(4202, 41072),
        word32(6564, 49430),
        word32(7735, 27656),
        word32(10056, 30540),
        word32(13488, 48309),
        word32(14620, 3251),
        word32(20184, 43594),
        word32(23452, 51791),
        word32(26670, 28659),
        word32(29839, 33518),
        word32(30885, 25455),
        word32(33992, 30740),
        word32(36039, 520),
        word32(37054, 65530),
        word32(42064, 27883),
        word32(48889, 41975),
        word32(50801, 30962),
    ];
}

pub fn sha256_schedule(block_bytes: &Vec<u64>) -> Vec<u64> {
    let mut w: Vec<u64> = vec![];
    let mut i: i32 = 0;
    while i < 16 {
        let b0: u64 = mask_byte(block_bytes[(i * 4) as usize]);
        let b1: u64 = mask_byte(block_bytes[((i * 4) + 1) as usize]);
        let b2: u64 = mask_byte(block_bytes[((i * 4) + 2) as usize]);
        let b3: u64 = mask_byte(block_bytes[((i * 4) + 3) as usize]);
        let val: u64 = ((((b0 << (24 as u64)) | (b1 << (16 as u64))) | (b2 << (8 as u64))) | b3);
        w.push(val);
        i += 1;
    }
    let mut j: i32 = 16;
    while j < 64 {
        let s0: u64 = small_sigma0(w[(j - 15) as usize]);
        let s1: u64 = small_sigma1(w[(j - 2) as usize]);
        let next_w: u64 = add32(
            add32(w[(j - 16) as usize], s0),
            add32(w[(j - 7) as usize], s1),
        );
        w.push(next_w);
        j += 1;
    }
    return w;
}

pub fn sha256_compress(state: &Vec<u64>, block_bytes: &Vec<u64>) -> Vec<u64> {
    let k: Vec<u64> = sha256_k();
    let w: Vec<u64> = sha256_schedule(block_bytes);
    let mut a: u64 = state[0 as usize];
    let mut b: u64 = state[1 as usize];
    let mut c: u64 = state[2 as usize];
    let mut d: u64 = state[3 as usize];
    let mut e: u64 = state[4 as usize];
    let mut f: u64 = state[5 as usize];
    let mut g: u64 = state[6 as usize];
    let mut h: u64 = state[7 as usize];
    let mut i: i32 = 0;
    while i < 64 {
        let ki: u64 = mask32(k[i as usize]);
        let wi: u64 = mask32(w[i as usize]);
        let t1: u64 = add32(add32(add32(h, big_sigma1(e)), ch(e, f, g)), add32(ki, wi));
        let t2: u64 = add32(big_sigma0(a), maj(a, b, c));
        h = g;
        g = f;
        f = e;
        e = add32(d, t1);
        d = c;
        c = b;
        b = a;
        a = add32(t1, t2);
        i += 1;
    }
    return vec![
        add32(state[0 as usize], a),
        add32(state[1 as usize], b),
        add32(state[2 as usize], c),
        add32(state[3 as usize], d),
        add32(state[4 as usize], e),
        add32(state[5 as usize], f),
        add32(state[6 as usize], g),
        add32(state[7 as usize], h),
    ];
}

pub fn sha256_pad(msg: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    let mut i: i32 = 0;
    let n: i32 = msg.len() as i32;
    let mut mlen: u64 = 0;
    let one: u64 = word32(0, 1);
    while i < n {
        out.push(mask_byte(msg[i as usize]));
        mlen += one;
        i += 1;
    }
    out.push(128);
    while ((out.len() as i32 as i32) % 64) != 56 {
        out.push(0);
    }
    let bit_len_lo: u64 = mask32((mlen * (8 as u64)));
    let bit_len_hi: u64 = mask32((mlen >> (29 as u64)));
    out.push(mask_byte((bit_len_hi >> (24 as u64))));
    out.push(mask_byte((bit_len_hi >> (16 as u64))));
    out.push(mask_byte((bit_len_hi >> (8 as u64))));
    out.push(mask_byte(bit_len_hi));
    out.push(mask_byte((bit_len_lo >> (24 as u64))));
    out.push(mask_byte((bit_len_lo >> (16 as u64))));
    out.push(mask_byte((bit_len_lo >> (8 as u64))));
    out.push(mask_byte(bit_len_lo));
    return out;
}

pub fn sha256_state_to_bytes(state: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    let mut i: i32 = 0;
    while i < 8 {
        let word: u64 = mask32(state[i as usize]);
        out.push(mask_byte((word >> (24 as u64))));
        out.push(mask_byte((word >> (16 as u64))));
        out.push(mask_byte((word >> (8 as u64))));
        out.push(mask_byte(word));
        i += 1;
    }
    return out;
}

pub fn sha256_digest_bytes(msg: &Vec<u64>) -> Vec<u64> {
    let padded: Vec<u64> = sha256_pad(msg);
    let mut state: Vec<u64> = sha256_init();
    let mut offset: i32 = 0;
    let total: i32 = padded.len() as i32;
    while offset < total {
        let mut block: Vec<u64> = vec![];
        let mut j: i32 = 0;
        while j < 64 {
            block.push(padded[(offset + j) as usize]);
            j += 1;
        }
        state = sha256_compress(&state, &block);
        offset += 64;
    }
    return sha256_state_to_bytes(&state);
}

pub fn check_rotr_roundtrip() -> bool {
    let v: u64 = word32(222, 173);
    return rotr32(rotr32(v, 13), 19) == v;
}

pub fn check_k_len_and_bounds() -> bool {
    let k: Vec<u64> = sha256_k();
    return k.len() as i32 == 64
        && k[0 as usize] == word32(17034, 12184)
        && k[63 as usize] == word32(50801, 30962);
}

pub fn check_sha256_empty_nist() -> bool {
    let d: Vec<u64> = sha256_digest_bytes(&vec![]);
    let expected: Vec<u64> = vec![
        227, 176, 196, 66, 152, 252, 28, 20, 154, 251, 244, 200, 153, 111, 185, 36, 39, 174, 65,
        228, 100, 155, 147, 76, 164, 149, 153, 27, 120, 82, 184, 85,
    ];
    if (d.len() as i32 as i32) != 32 {
        return false;
    }
    let mut i: i32 = 0;
    while i < 32 {
        if d[i as usize] != expected[i as usize] {
            return false;
        }
        i += 1;
    }
    return true;
}

pub fn check_sha256_abc_nist() -> bool {
    let d: Vec<u64> = sha256_digest_bytes(&vec![97, 98, 99]);
    let expected: Vec<u64> = vec![
        186, 120, 22, 191, 143, 1, 207, 234, 65, 65, 64, 222, 93, 174, 34, 35, 176, 3, 97, 163,
        150, 23, 122, 156, 180, 16, 255, 97, 242, 0, 21, 173,
    ];
    if (d.len() as i32 as i32) != 32 {
        return false;
    }
    let mut i: i32 = 0;
    while i < 32 {
        if d[i as usize] != expected[i as usize] {
            return false;
        }
        i += 1;
    }
    return true;
}

pub fn lemma_rotr_identity() -> bool {
    return rotr32(word32(4660, 22136), 0) == word32(4660, 22136);
}

pub fn lemma_rotr_roundtrip() -> bool {
    return check_rotr_roundtrip();
}

pub fn lemma_k_len_and_bounds() -> bool {
    return check_k_len_and_bounds();
}

pub fn lemma_ch_maj_ops() -> bool {
    return ch(word32(65535, 0), word32(43690, 4369), word32(8738, 21845)) == word32(43690, 21845)
        && maj(7, 3, 5) == 7;
}

pub fn lemma_sha256_empty_nist() -> bool {
    return check_sha256_empty_nist();
}

pub fn lemma_sha256_abc_nist() -> bool {
    return check_sha256_abc_nist();
}
