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
    return ((hi << (16 as u64)) | lo);
}

pub fn word64(h3: u64, h2: u64, h1: u64, h0: u64) -> u64 {
    return ((((h3 << (48 as u64)) | (h2 << (32 as u64))) | (h1 << (16 as u64))) | h0);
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

pub fn add32(a: u64, b: u64) -> u64 {
    let m: u64 = mask32_val();
    return (((a & m) + (b & m)) & m);
}

pub fn add64(a: u64, b: u64) -> u64 {
    let m: u64 = mask32_val();
    let lo: u64 = ((a & m) + (b & m));
    let carry: u64 = (lo >> (32 as u64));
    let hi: u64 = ((((a >> (32 as u64)) + (b >> (32 as u64))) + carry) & m);
    return ((hi << (32 as u64)) | (lo & m));
}

pub fn rotl32(x: u64, n: u64) -> u64 {
    let m: u64 = mask32_val();
    let v: u64 = (x & m);
    let s: u64 = (n & (31 as u64));
    return match s {
        0 => v,
        _ => (((v << s) | (v >> ((32 as u64) - s))) & m),
    };
}

pub fn rotr64(x: u64, n: u64) -> u64 {
    let s: u64 = (n & (63 as u64));
    return match s {
        0 => x,
        _ => ((x >> s) | (x << ((64 as u64) - s))),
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

pub fn _word32_to_le_bytes(word: u64) -> Vec<u64> {
    let w: u64 = mask32(word);
    return vec![
        mask_byte(w),
        mask_byte((w >> (8 as u64))),
        mask_byte((w >> (16 as u64))),
        mask_byte((w >> (24 as u64))),
    ];
}

pub fn _word32_to_be_bytes(word: u64) -> Vec<u64> {
    let w: u64 = mask32(word);
    return vec![
        mask_byte((w >> (24 as u64))),
        mask_byte((w >> (16 as u64))),
        mask_byte((w >> (8 as u64))),
        mask_byte(w),
    ];
}

pub fn _word64_to_be_bytes(w: u64) -> Vec<u64> {
    return vec![
        mask_byte((w >> (56 as u64))),
        mask_byte((w >> (48 as u64))),
        mask_byte((w >> (40 as u64))),
        mask_byte((w >> (32 as u64))),
        mask_byte((w >> (24 as u64))),
        mask_byte((w >> (16 as u64))),
        mask_byte((w >> (8 as u64))),
        mask_byte(w),
    ];
}

pub fn _hex_nibble(n: u64) -> u64 {
    let v: u64 = (n & (15 as u64));
    if v < (10 as u64) {
        return ((48 as u64) + v);
    }
    return ((97 as u64) + (v - (10 as u64)));
}

pub fn md5_init() -> Vec<u64> {
    return vec![
        word32(26437, 8961),
        word32(61389, 43913),
        word32(39098, 56574),
        word32(4146, 21622),
    ];
}

pub fn md5_k() -> Vec<u64> {
    return vec![
        word32(55146, 42104),
        word32(59591, 46934),
        word32(9248, 28891),
        word32(49597, 52974),
        word32(62844, 4015),
        word32(18311, 50730),
        word32(43056, 17939),
        word32(64838, 38145),
        word32(27008, 39128),
        word32(35652, 63407),
        word32(65535, 23473),
        word32(35164, 55230),
        word32(27536, 4386),
        word32(64920, 29075),
        word32(42617, 17294),
        word32(18868, 2081),
        word32(63006, 9570),
        word32(49216, 45888),
        word32(9822, 23121),
        word32(59830, 51114),
        word32(54831, 4189),
        word32(580, 5203),
        word32(55457, 59009),
        word32(59347, 64456),
        word32(8673, 52710),
        word32(49975, 2006),
        word32(62677, 3463),
        word32(17754, 5357),
        word32(43491, 59653),
        word32(64751, 41976),
        word32(26479, 729),
        word32(36138, 19594),
        word32(65530, 14658),
        word32(34673, 63105),
        word32(28061, 24866),
        word32(64997, 14348),
        word32(42174, 59972),
        word32(19422, 53161),
        word32(63163, 19296),
        word32(48831, 48240),
        word32(10395, 32454),
        word32(60065, 10234),
        word32(54511, 12421),
        word32(1160, 7429),
        word32(55764, 53305),
        word32(59099, 39397),
        word32(8098, 31992),
        word32(50348, 22117),
        word32(62505, 8772),
        word32(17194, 65431),
        word32(43924, 9127),
        word32(64659, 41017),
        word32(25947, 22979),
        word32(36620, 52370),
        word32(65519, 62589),
        word32(34180, 24017),
        word32(28584, 32335),
        word32(65068, 59104),
        word32(41729, 17172),
        word32(19976, 4513),
        word32(63315, 32386),
        word32(48442, 62005),
        word32(10967, 53947),
        word32(60294, 54161),
    ];
}

pub fn md5_s() -> Vec<u64> {
    return vec![
        7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 5, 9, 14, 20, 5, 9, 14, 20, 5,
        9, 14, 20, 5, 9, 14, 20, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23, 6, 10,
        15, 21, 6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21,
    ];
}

pub fn md5_compress(state: &Vec<u64>, block_bytes: &Vec<u64>) -> Vec<u64> {
    let k: Vec<u64> = md5_k();
    let s: Vec<u64> = md5_s();
    let m32: u64 = mask32_val();
    let mut w: Vec<u64> = vec![];
    for i in (0..16) {
        let b0: u64 = mask_byte(block_bytes[((i as i32) * 4) as usize]);
        let b1: u64 = mask_byte(block_bytes[(((i as i32) * 4) + 1) as usize]);
        let b2: u64 = mask_byte(block_bytes[(((i as i32) * 4) + 2) as usize]);
        let b3: u64 = mask_byte(block_bytes[(((i as i32) * 4) + 3) as usize]);
        w.push((((b0 | (b1 << (8 as u64))) | (b2 << (16 as u64))) | (b3 << (24 as u64))));
    }
    let mut a: u64 = state[0 as usize];
    let mut b: u64 = state[1 as usize];
    let mut c: u64 = state[2 as usize];
    let mut d: u64 = state[3 as usize];
    for i in (0..64) {
        let mut f: u64 = 0;
        let mut g: i32 = 0;
        if (i as i32) < 16 {
            f = (((b & c) | ((b ^ m32) & (d as u64))) & m32);
            g = i;
        } else {
            if (i as i32) < 32 {
                f = ((((d as u64) & b) | (((d as u64) ^ m32) & c)) & m32);
                g = (((5 * (i as i32)) + 1) % 16);
            } else {
                if (i as i32) < 48 {
                    f = (((b ^ c) ^ (d as u64)) & m32);
                    g = (((3 * (i as i32)) + 5) % 16);
                } else {
                    f = ((c ^ (b | ((d as u64) ^ m32))) & m32);
                    g = ((7 * (i as i32)) % 16);
                }
            }
        }
        let tmp: u64 = add32(add32(a, f), add32(k[i as usize], w[g as usize]));
        a = d;
        d = c;
        c = b;
        b = add32(b, rotl32(tmp, s[i as usize]));
    }
    return vec![
        add32(state[0 as usize], a),
        add32(state[1 as usize], b),
        add32(state[2 as usize], c),
        add32(state[3 as usize], d),
    ];
}

pub fn md5_pad(msg: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    let mut mlen: u64 = 0;
    for b in msg {
        out.push(mask_byte(*b));
        mlen += 1;
    }
    out.push(128);
    while ((out.len() as i32 as i32) % 64) != 56 {
        out.push(0);
    }
    let bit_len_lo: u64 = mask32((mlen * (8 as u64)));
    let bit_len_hi: u64 = mask32((mlen >> (29 as u64)));
    for b in _word32_to_le_bytes(bit_len_lo) {
        out.push(b);
    }
    for b in _word32_to_le_bytes(bit_len_hi) {
        out.push(b);
    }
    return out;
}

pub fn md5_state_to_bytes(state: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    for i in (0..4) {
        for b in _word32_to_le_bytes(state[i as usize]) {
            out.push(b);
        }
    }
    return out;
}

pub fn md5_digest_bytes(msg: &Vec<u64>) -> Vec<u64> {
    let padded: Vec<u64> = md5_pad(msg);
    let mut state: Vec<u64> = md5_init();
    let total: i32 = padded.len() as i32;
    let mut offset: i32 = 0;
    while offset < total {
        let block: Vec<u64> = (0..64)
            .map(|j| padded[(offset + (j as i32)) as usize])
            .collect::<Vec<_>>();
        state = md5_compress(&state, &block);
        offset += 64;
    }
    return md5_state_to_bytes(&state);
}

pub fn sha1_init() -> Vec<u64> {
    return vec![
        word32(26437, 8961),
        word32(61389, 43913),
        word32(39098, 56574),
        word32(4146, 21622),
        word32(50130, 57840),
    ];
}

pub fn sha1_compress(state: &Vec<u64>, block_bytes: &Vec<u64>) -> Vec<u64> {
    let m32: u64 = mask32_val();
    let mut w: Vec<u64> = vec![];
    for i in (0..16) {
        let b0: u64 = mask_byte(block_bytes[((i as i32) * 4) as usize]);
        let b1: u64 = mask_byte(block_bytes[(((i as i32) * 4) + 1) as usize]);
        let b2: u64 = mask_byte(block_bytes[(((i as i32) * 4) + 2) as usize]);
        let b3: u64 = mask_byte(block_bytes[(((i as i32) * 4) + 3) as usize]);
        w.push(((((b0 << (24 as u64)) | (b1 << (16 as u64))) | (b2 << (8 as u64))) | b3));
    }
    for j in (16..80) {
        let xv: u64 = (((w[((j as i32) - 3) as usize] ^ w[((j as i32) - 8) as usize])
            ^ w[((j as i32) - 14) as usize])
            ^ w[((j as i32) - 16) as usize]);
        w.push(rotl32(xv, 1));
    }
    let mut a: u64 = state[0 as usize];
    let mut b: u64 = state[1 as usize];
    let mut c: u64 = state[2 as usize];
    let mut d: u64 = state[3 as usize];
    let mut e: u64 = state[4 as usize];
    let k0: u64 = word32(23170, 31129);
    let k1: u64 = word32(28377, 60321);
    let k2: u64 = word32(36635, 48348);
    let k3: u64 = word32(51810, 49622);
    for i in (0..80) {
        let mut f: u64 = 0;
        let mut ki: u64 = 0;
        if (i as i32) < 20 {
            f = (((b & c) | ((b ^ m32) & d)) & m32);
            ki = k0;
        } else {
            if (i as i32) < 40 {
                f = (((b ^ c) ^ d) & m32);
                ki = k1;
            } else {
                if (i as i32) < 60 {
                    f = ((((b & c) | (b & d)) | (c & d)) & m32);
                    ki = k2;
                } else {
                    f = (((b ^ c) ^ d) & m32);
                    ki = k3;
                }
            }
        }
        let temp: u64 = add32(add32(rotl32(a, 5), f), add32(add32(e, ki), w[i as usize]));
        e = d;
        d = c;
        c = rotl32(b, 30);
        b = a;
        a = temp;
    }
    return vec![
        add32(state[0 as usize], a),
        add32(state[1 as usize], b),
        add32(state[2 as usize], c),
        add32(state[3 as usize], d),
        add32(state[4 as usize], e),
    ];
}

pub fn sha1_pad(msg: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    let mut mlen: u64 = 0;
    for b in msg {
        out.push(mask_byte(*b));
        mlen += 1;
    }
    out.push(128);
    while ((out.len() as i32 as i32) % 64) != 56 {
        out.push(0);
    }
    let bit_len_lo: u64 = mask32((mlen * (8 as u64)));
    let bit_len_hi: u64 = mask32((mlen >> (29 as u64)));
    for b in _word32_to_be_bytes(bit_len_hi) {
        out.push(b);
    }
    for b in _word32_to_be_bytes(bit_len_lo) {
        out.push(b);
    }
    return out;
}

pub fn sha1_state_to_bytes(state: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    for i in (0..5) {
        for b in _word32_to_be_bytes(state[i as usize]) {
            out.push(b);
        }
    }
    return out;
}

pub fn sha1_digest_bytes(msg: &Vec<u64>) -> Vec<u64> {
    let padded: Vec<u64> = sha1_pad(msg);
    let mut state: Vec<u64> = sha1_init();
    let total: i32 = padded.len() as i32;
    let mut offset: i32 = 0;
    while offset < total {
        let block: Vec<u64> = (0..64)
            .map(|j| padded[(offset + (j as i32)) as usize])
            .collect::<Vec<_>>();
        state = sha1_compress(&state, &block);
        offset += 64;
    }
    return sha1_state_to_bytes(&state);
}

pub fn sha512_init() -> Vec<u64> {
    return vec![
        word64(27145, 58983, 62396, 51464),
        word64(47975, 44677, 33994, 42811),
        word64(15470, 62322, 65172, 63531),
        word64(42319, 62778, 24349, 14065),
        word64(20750, 21119, 44518, 33489),
        word64(39685, 26764, 11070, 27679),
        word64(8067, 55723, 64321, 48491),
        word64(23520, 52505, 4990, 8569),
    ];
}

pub fn sha512_k() -> Vec<u64> {
    return vec![
        word64(17034, 12184, 55080, 44578),
        word64(28983, 17553, 9199, 26061),
        word64(46528, 64463, 60493, 15151),
        word64(59829, 56229, 33161, 56252),
        word64(14678, 49755, 62280, 46392),
        word64(23025, 4593, 46597, 53273),
        word64(37439, 33444, 44825, 20379),
        word64(43804, 24277, 55917, 33048),
        word64(55303, 43672, 41731, 578),
        word64(4739, 23297, 17776, 28606),
        word64(9265, 34238, 20196, 45708),
        word64(21772, 32195, 54783, 46306),
        word64(29374, 23924, 62075, 35183),
        word64(32990, 45566, 15126, 38577),
        word64(39900, 1703, 9671, 4661),
        word64(49563, 61812, 53097, 9876),
        word64(58523, 27073, 40689, 19154),
        word64(61374, 18310, 14415, 9699),
        word64(4033, 40390, 35724, 54709),
        word64(9228, 41420, 30636, 40037),
        word64(11753, 11375, 22827, 629),
        word64(19060, 33962, 28326, 58499),
        word64(23728, 43484, 48449, 64468),
        word64(30457, 35034, 33553, 21429),
        word64(38974, 20818, 61030, 57259),
        word64(43057, 50797, 11700, 12816),
        word64(45059, 10184, 39163, 8511),
        word64(48985, 32711, 48879, 3812),
        word64(50912, 3059, 15784, 36802),
        word64(54695, 37191, 37642, 42789),
        word64(1738, 25425, 57347, 33391),
        word64(5161, 10599, 2574, 28272),
        word64(10167, 2693, 18130, 12284),
        word64(11803, 8504, 23590, 51494),
        word64(19756, 28156, 23236, 10989),
        word64(21304, 3347, 40341, 46047),
        word64(25866, 29524, 35759, 25566),
        word64(30314, 2747, 15479, 45736),
        word64(33218, 51502, 18413, 44774),
        word64(37490, 11397, 5250, 13627),
        word64(41663, 59553, 19697, 868),
        word64(43034, 26187, 48194, 12289),
        word64(49739, 35696, 53496, 38801),
        word64(51052, 20899, 1620, 48688),
        word64(53650, 59417, 55023, 21016),
        word64(54937, 1572, 21861, 43280),
        word64(62478, 13701, 22385, 8234),
        word64(4202, 41072, 12987, 53688),
        word64(6564, 49430, 47314, 53448),
        word64(7735, 27656, 20801, 43859),
        word64(10056, 30540, 57230, 60313),
        word64(13488, 48309, 57755, 18600),
        word64(14620, 3251, 50633, 23139),
        word64(20184, 43594, 58177, 35531),
        word64(23452, 51791, 30563, 58227),
        word64(26670, 28659, 54962, 47267),
        word64(29839, 33518, 24047, 45820),
        word64(30885, 25455, 17175, 12128),
        word64(33992, 30740, 41456, 43890),
        word64(36039, 520, 6756, 14828),
        word64(37054, 65530, 9059, 7720),
        word64(42064, 27883, 56962, 48617),
        word64(48889, 41975, 45766, 30997),
        word64(50801, 30962, 58226, 21291),
        word64(51751, 16078, 59942, 24988),
        word64(53638, 47303, 8640, 49671),
        word64(60122, 32214, 52704, 60190),
        word64(62845, 20351, 61038, 53624),
        word64(1776, 26538, 29207, 28602),
        word64(2659, 32197, 41672, 39078),
        word64(4415, 38916, 48889, 3502),
        word64(7025, 2869, 4892, 18203),
        word64(10459, 30709, 8964, 32132),
        word64(13002, 43899, 16583, 9363),
        word64(15518, 48650, 5577, 48828),
        word64(17181, 26564, 39952, 3404),
        word64(19653, 54462, 52030, 17078),
        word64(22911, 10652, 64613, 32298),
        word64(24523, 28587, 15062, 64236),
        word64(27716, 6540, 19015, 22551),
    ];
}

pub fn ch64(x: u64, y: u64, z: u64) -> u64 {
    let m64: u64 = word64(65535, 65535, 65535, 65535);
    return ((x & y) ^ ((x ^ m64) & z));
}

pub fn maj64(x: u64, y: u64, z: u64) -> u64 {
    return (((x & y) ^ (x & z)) ^ (y & z));
}

pub fn big_sigma0_64(x: u64) -> u64 {
    return ((rotr64(x, 28) ^ rotr64(x, 34)) ^ rotr64(x, 39));
}

pub fn big_sigma1_64(x: u64) -> u64 {
    return ((rotr64(x, 14) ^ rotr64(x, 18)) ^ rotr64(x, 41));
}

pub fn small_sigma0_64(x: u64) -> u64 {
    return ((rotr64(x, 1) ^ rotr64(x, 8)) ^ (x >> (7 as u64)));
}

pub fn small_sigma1_64(x: u64) -> u64 {
    return ((rotr64(x, 19) ^ rotr64(x, 61)) ^ (x >> (6 as u64)));
}

pub fn sha512_compress(state: &Vec<u64>, block_bytes: &Vec<u64>) -> Vec<u64> {
    let k: Vec<u64> = sha512_k();
    let mut w: Vec<u64> = vec![];
    for i in (0..16) {
        let b0: u64 = mask_byte(block_bytes[((i as i32) * 8) as usize]);
        let b1: u64 = mask_byte(block_bytes[(((i as i32) * 8) + 1) as usize]);
        let b2: u64 = mask_byte(block_bytes[(((i as i32) * 8) + 2) as usize]);
        let b3: u64 = mask_byte(block_bytes[(((i as i32) * 8) + 3) as usize]);
        let b4: u64 = mask_byte(block_bytes[(((i as i32) * 8) + 4) as usize]);
        let b5: u64 = mask_byte(block_bytes[(((i as i32) * 8) + 5) as usize]);
        let b6: u64 = mask_byte(block_bytes[(((i as i32) * 8) + 6) as usize]);
        let b7: u64 = mask_byte(block_bytes[(((i as i32) * 8) + 7) as usize]);
        let val: u64 = ((((((((b0 << (56 as u64)) | (b1 << (48 as u64)))
            | (b2 << (40 as u64)))
            | (b3 << (32 as u64)))
            | (b4 << (24 as u64)))
            | (b5 << (16 as u64)))
            | (b6 << (8 as u64)))
            | b7);
        w.push(val);
    }
    for j in (16..80) {
        let s0: u64 = small_sigma0_64(w[((j as i32) - 15) as usize]);
        let s1: u64 = small_sigma1_64(w[((j as i32) - 2) as usize]);
        w.push(add64(
            add64(w[((j as i32) - 16) as usize], s0),
            add64(w[((j as i32) - 7) as usize], s1),
        ));
    }
    let mut a: u64 = state[0 as usize];
    let mut b: u64 = state[1 as usize];
    let mut c: u64 = state[2 as usize];
    let mut d: u64 = state[3 as usize];
    let mut e: u64 = state[4 as usize];
    let mut f: u64 = state[5 as usize];
    let mut g: u64 = state[6 as usize];
    let mut h: u64 = state[7 as usize];
    for i in (0..80) {
        let t1: u64 = add64(
            add64(add64(h, big_sigma1_64(e)), ch64(e, f, g)),
            add64(k[i as usize], w[i as usize]),
        );
        let t2: u64 = add64(big_sigma0_64(a), maj64(a, b, c));
        h = g;
        g = f;
        f = e;
        e = add64(d, t1);
        d = c;
        c = b;
        b = a;
        a = add64(t1, t2);
    }
    return vec![
        add64(state[0 as usize], a),
        add64(state[1 as usize], b),
        add64(state[2 as usize], c),
        add64(state[3 as usize], d),
        add64(state[4 as usize], e),
        add64(state[5 as usize], f),
        add64(state[6 as usize], g),
        add64(state[7 as usize], h),
    ];
}

pub fn sha512_pad(msg: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    let mut mlen: u64 = 0;
    for b in msg {
        out.push(mask_byte(*b));
        mlen += 1;
    }
    out.push(128);
    while ((out.len() as i32 as i32) % 128) != 112 {
        out.push(0);
    }
    let bit_len_hi: u64 = (mlen >> (61 as u64));
    let bit_len_lo: u64 = (mlen << (3 as u64));
    for b in _word64_to_be_bytes(bit_len_hi) {
        out.push(b);
    }
    for b in _word64_to_be_bytes(bit_len_lo) {
        out.push(b);
    }
    return out;
}

pub fn sha512_state_to_bytes(state: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    for i in (0..8) {
        for b in _word64_to_be_bytes(state[i as usize]) {
            out.push(b);
        }
    }
    return out;
}

pub fn sha512_digest_bytes(msg: &Vec<u64>) -> Vec<u64> {
    let padded: Vec<u64> = sha512_pad(msg);
    let mut state: Vec<u64> = sha512_init();
    let total: i32 = padded.len() as i32;
    let mut offset: i32 = 0;
    while offset < total {
        let block: Vec<u64> = (0..128)
            .map(|j| padded[(offset + (j as i32)) as usize])
            .collect::<Vec<_>>();
        state = sha512_compress(&state, &block);
        offset += 128;
    }
    return sha512_state_to_bytes(&state);
}

pub fn hmac_pad_key(key: &Vec<u64>, block_size: i32, pad_byte: u64) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    let pb: u64 = mask_byte(pad_byte);
    let klen: i32 = key.len() as i32;
    for i in (0..block_size) {
        if (i as i32) < klen {
            out.push((mask_byte(key[i as usize]) ^ pb));
        } else {
            out.push(pb);
        }
    }
    return out;
}

pub fn ct_compare_bytes(a: &Vec<u64>, b: &Vec<u64>) -> bool {
    if a.len() as i32 != b.len() as i32 {
        return false;
    }
    let mut diff: u64 = 0;
    for i in (0..a.len() as i32) {
        diff |= (mask_byte(a[i as usize]) ^ mask_byte(b[i as usize]));
    }
    return diff == (0 as u64);
}

pub fn uuid_set_version_variant(raw16: &Vec<u64>, version: u64) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    let vbits: u64 = ((version & (15 as u64)) << (4 as u64));
    for i in (0..16) {
        let b: u64 = mask_byte(raw16[i as usize]);
        if (i as i32) == 6 {
            out.push(((b & (15 as u64)) | vbits));
        } else {
            if (i as i32) == 8 {
                out.push(((b & (63 as u64)) | (128 as u64)));
            } else {
                out.push(b);
            }
        }
    }
    return out;
}

pub fn uuid_format_bytes(raw16: &Vec<u64>) -> Vec<u64> {
    let mut out: Vec<u64> = vec![];
    for i in (0..16) {
        if i == 4 || i == 6 || i == 8 || i == 10 {
            out.push(45);
        }
        let b: u64 = mask_byte(raw16[i as usize]);
        out.push(_hex_nibble((b >> (4 as u64))));
        out.push(_hex_nibble((b & (15 as u64))));
    }
    return out;
}

pub fn check_md5_empty() -> bool {
    let expected: Vec<u64> = vec![
        212, 29, 140, 217, 143, 0, 178, 4, 233, 128, 9, 152, 236, 248, 66, 126,
    ];
    return _bytes_eq(&md5_digest_bytes(&vec![]), &expected);
}

pub fn check_md5_abc() -> bool {
    let expected: Vec<u64> = vec![
        144, 1, 80, 152, 60, 210, 79, 176, 214, 150, 63, 125, 40, 225, 127, 114,
    ];
    return _bytes_eq(&md5_digest_bytes(&vec![97, 98, 99]), &expected);
}

pub fn check_sha1_empty() -> bool {
    let expected: Vec<u64> = vec![
        218, 57, 163, 238, 94, 107, 75, 13, 50, 85, 191, 239, 149, 96, 24, 144, 175, 216, 7, 9,
    ];
    return _bytes_eq(&sha1_digest_bytes(&vec![]), &expected);
}

pub fn check_sha1_abc() -> bool {
    let expected: Vec<u64> = vec![
        169, 153, 62, 54, 71, 6, 129, 106, 186, 62, 37, 113, 120, 80, 194, 108, 156, 208, 216, 157,
    ];
    return _bytes_eq(&sha1_digest_bytes(&vec![97, 98, 99]), &expected);
}

pub fn check_sha512_empty() -> bool {
    let expected: Vec<u64> = vec![
        207, 131, 225, 53, 126, 239, 184, 189, 241, 84, 40, 80, 214, 109, 128, 7, 214, 32, 228, 5,
        11, 87, 21, 220, 131, 244, 169, 33, 211, 108, 233, 206, 71, 208, 209, 60, 93, 133, 242,
        176, 255, 131, 24, 210, 135, 126, 236, 47, 99, 185, 49, 189, 71, 65, 122, 129, 165, 56, 50,
        122, 249, 39, 218, 62,
    ];
    return _bytes_eq(&sha512_digest_bytes(&vec![]), &expected);
}

pub fn check_sha512_abc() -> bool {
    let expected: Vec<u64> = vec![
        221, 175, 53, 161, 147, 97, 122, 186, 204, 65, 115, 73, 174, 32, 65, 49, 18, 230, 250, 78,
        137, 169, 126, 162, 10, 158, 238, 230, 75, 85, 211, 154, 33, 146, 153, 42, 39, 79, 193,
        168, 54, 186, 60, 35, 163, 254, 235, 189, 69, 77, 68, 35, 100, 60, 232, 14, 42, 154, 201,
        79, 165, 76, 164, 159,
    ];
    return _bytes_eq(&sha512_digest_bytes(&vec![97, 98, 99]), &expected);
}

pub fn check_ct_compare() -> bool {
    let a: Vec<u64> = vec![1, 2, 3, 4];
    let b: Vec<u64> = vec![1, 2, 3, 4];
    let c: Vec<u64> = vec![1, 2, 9, 4];
    let d: Vec<u64> = vec![1, 2, 3];
    return ct_compare_bytes(&a, &b)
        && !(ct_compare_bytes(&a, &c))
        && !(ct_compare_bytes(&a, &d))
        && ct_compare_bytes(&vec![], &vec![]);
}

pub fn check_hmac_pad_and_uuid() -> bool {
    let ipad: Vec<u64> = hmac_pad_key(&vec![54, 0], 4, 54);
    if !(_bytes_eq(&ipad, &vec![0, 54, 54, 54])) {
        return false;
    }
    let raw: Vec<u64> = vec![
        0, 17, 34, 51, 68, 85, 255, 119, 255, 153, 170, 187, 204, 221, 238, 255,
    ];
    let v4: Vec<u64> = uuid_set_version_variant(&raw, 4);
    return (v4[6 as usize] >> 4) == 4
        && (v4[8 as usize] >> 6) == 2
        && uuid_format_bytes(&v4).len() as i32 == 36;
}

pub fn lemma_md5_empty_rfc1321() -> bool {
    return check_md5_empty();
}

pub fn lemma_md5_abc_rfc1321() -> bool {
    return check_md5_abc();
}

pub fn lemma_sha1_empty_fips() -> bool {
    return check_sha1_empty();
}

pub fn lemma_sha1_abc_fips() -> bool {
    return check_sha1_abc();
}

pub fn lemma_sha512_empty_fips() -> bool {
    return check_sha512_empty();
}

pub fn lemma_sha512_abc_fips() -> bool {
    return check_sha512_abc();
}

pub fn lemma_ct_compare_bytes() -> bool {
    return check_ct_compare();
}

pub fn lemma_hmac_pad_and_uuid_bits() -> bool {
    return check_hmac_pad_and_uuid();
}
