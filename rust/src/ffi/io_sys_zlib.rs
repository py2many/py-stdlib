use std::collections::HashSet;
use std::env;
use std::fs::{self, DirBuilder, OpenOptions};
use std::io;
use std::os::unix::ffi::OsStrExt;
use std::os::unix::fs::{DirBuilderExt, OpenOptionsExt};
use std::os::unix::io::IntoRawFd;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

use crate::ffi::common::{slice_to_str, ByteBuf};
use crate::gen::{cli_log_mod, zlib_mod};

const EINVAL_CODE: i32 = 22;
const EIO_CODE: i32 = 5;
const Z_DATA_ERROR: i32 = -3;
const Z_BUF_ERROR: i32 = -5;

static TEMP_COUNTER: AtomicU64 = AtomicU64::new(0);

fn slice_bytes<'a>(ptr: *const u8, len: usize) -> &'a [u8] {
    if ptr.is_null() || len == 0 {
        &[]
    } else {
        unsafe { std::slice::from_raw_parts(ptr, len) }
    }
}

fn to_i64_bytes(bytes: &[u8]) -> Vec<i64> {
    bytes.iter().map(|&b| b as i64).collect()
}

fn to_u64_bytes(bytes: &[u8]) -> Vec<u64> {
    bytes.iter().map(|&b| b as u64).collect()
}

fn from_u64_bytes(vals: &[u64]) -> Vec<u8> {
    vals.iter().map(|&v| (v & 0xFF) as u8).collect()
}

fn encode_byte_list(items: &[Vec<u8>]) -> ByteBuf {
    let mut total = 4usize;
    for item in items {
        total += 4 + item.len();
    }
    let mut out = Vec::with_capacity(total);
    out.extend_from_slice(&(items.len() as u32).to_le_bytes());
    for item in items {
        out.extend_from_slice(&(item.len() as u32).to_le_bytes());
        out.extend_from_slice(item);
    }
    ByteBuf::from_vec(out)
}

fn io_err_buf(err: io::Error) -> ByteBuf {
    let code = err.raw_os_error().unwrap_or(EIO_CODE);
    ByteBuf::error(code, &err.to_string())
}

// ── Adler-32 & CRC-32 ────────────────────────────────────────────────────

const ADLER_MOD: u32 = 65521;
const ADLER_NMAX: usize = 5552;

fn adler32_fast(init: u32, data: &[u8]) -> u32 {
    if data.len() <= 1024 {
        let vals = to_u64_bytes(data);
        return zlib_mod::zlib_adler32_update(init as u64, &vals) as u32;
    }
    let mut s1 = init & 0xFFFF;
    let mut s2 = (init >> 16) & 0xFFFF;
    let mut pos = 0usize;
    while pos < data.len() {
        let end = (pos + ADLER_NMAX).min(data.len());
        for &b in &data[pos..end] {
            s1 += b as u32;
            s2 += s1;
        }
        s1 %= ADLER_MOD;
        s2 %= ADLER_MOD;
        pos = end;
    }
    (s2 << 16) | s1
}

fn crc32_ieee(init: u32, data: &[u8]) -> u32 {
    let mut crc = !init;
    for &b in data {
        crc ^= b as u32;
        for _ in 0..8 {
            let mask = (crc & 1).wrapping_neg();
            crc = (crc >> 1) ^ (0xEDB8_8320 & mask);
        }
    }
    !crc
}

#[no_mangle]
pub extern "C" fn py_zlib_adler32(ptr: *const u8, len: usize, value: u32) -> u32 {
    adler32_fast(value, slice_bytes(ptr, len))
}

#[no_mangle]
pub extern "C" fn py_zlib_crc32(ptr: *const u8, len: usize, value: u32) -> u32 {
    crc32_ieee(value, slice_bytes(ptr, len))
}

// ── RFC 1951 Bit Reader / Writer ─────────────────────────────────────────

struct BitReader<'a> {
    data: &'a [u8],
    byte_pos: usize,
    bit_buf: u64,
    bit_count: u32,
}

impl<'a> BitReader<'a> {
    fn new(data: &'a [u8], start: usize) -> Self {
        Self {
            data,
            byte_pos: start,
            bit_buf: 0,
            bit_count: 0,
        }
    }

    fn ensure_bits(&mut self, n: u32) -> Result<(), &'static str> {
        while self.bit_count < n {
            if self.byte_pos >= self.data.len() {
                return Err("incomplete or truncated stream");
            }
            self.bit_buf |= (self.data[self.byte_pos] as u64) << self.bit_count;
            self.byte_pos += 1;
            self.bit_count += 8;
        }
        Ok(())
    }

    fn read_bits(&mut self, n: u32) -> Result<u32, &'static str> {
        if n == 0 {
            return Ok(0);
        }
        self.ensure_bits(n)?;
        let val = (self.bit_buf & ((1u64 << n) - 1)) as u32;
        self.bit_buf >>= n;
        self.bit_count -= n;
        Ok(val)
    }

    fn align_byte(&mut self) {
        let drop = self.bit_count & 7;
        if drop > 0 {
            self.bit_buf >>= drop;
            self.bit_count -= drop;
        }
    }

    fn rewind_buffered_bytes(&mut self) {
        self.align_byte();
        let whole_bytes = (self.bit_count / 8) as usize;
        self.byte_pos = self.byte_pos.saturating_sub(whole_bytes);
        self.bit_buf = 0;
        self.bit_count = 0;
    }

    fn read_exact_bytes(&mut self, n: usize) -> Result<&'a [u8], &'static str> {
        self.rewind_buffered_bytes();
        if self.byte_pos + n > self.data.len() {
            return Err("incomplete or truncated stored block");
        }
        let s = &self.data[self.byte_pos..self.byte_pos + n];
        self.byte_pos += n;
        Ok(s)
    }

    fn byte_offset(&mut self) -> usize {
        self.rewind_buffered_bytes();
        self.byte_pos
    }
}

struct BitWriter {
    out: Vec<u8>,
    bit_buf: u64,
    bit_count: u32,
}

impl BitWriter {
    fn new(capacity: usize) -> Self {
        Self {
            out: Vec::with_capacity(capacity),
            bit_buf: 0,
            bit_count: 0,
        }
    }

    fn write_bits(&mut self, val: u32, n: u32) {
        self.bit_buf |= (val as u64) << self.bit_count;
        self.bit_count += n;
        while self.bit_count >= 8 {
            self.out.push((self.bit_buf & 0xFF) as u8);
            self.bit_buf >>= 8;
            self.bit_count -= 8;
        }
    }

    fn write_code_msb(&mut self, code: u32, n: u32) {
        // RFC 1951: Huffman codes are packed MSB-first into LSB-first bitstream
        let mut rev = 0u32;
        let mut c = code;
        for _ in 0..n {
            rev = (rev << 1) | (c & 1);
            c >>= 1;
        }
        self.write_bits(rev, n);
    }

    fn flush(&mut self) {
        if self.bit_count > 0 {
            self.out.push((self.bit_buf & 0xFF) as u8);
            self.bit_buf = 0;
            self.bit_count = 0;
        }
    }
}

// ── RFC 1951 Canonical Huffman Decoder ───────────────────────────────────

const MAX_BITS: usize = 15;

struct HuffTable {
    counts: [u16; MAX_BITS + 1],
    symbols: Vec<u16>,
    max_len: usize,
}

impl HuffTable {
    fn build(lengths: &[u8]) -> Result<Self, &'static str> {
        let mut counts = [0u16; MAX_BITS + 1];
        let mut max_len = 0usize;
        for &l in lengths {
            let lu = l as usize;
            if lu > MAX_BITS {
                return Err("invalid Huffman code length");
            }
            if lu > 0 {
                counts[lu] += 1;
                if lu > max_len {
                    max_len = lu;
                }
            }
        }
        if max_len == 0 {
            return Ok(Self {
                counts,
                symbols: Vec::new(),
                max_len: 0,
            });
        }
        let mut left: i32 = 1;
        for len in 1..=MAX_BITS {
            left <<= 1;
            left -= counts[len] as i32;
            if left < 0 {
                return Err("oversubscribed Huffman tree");
            }
        }
        let mut offsets = [0usize; MAX_BITS + 1];
        for len in 1..MAX_BITS {
            offsets[len + 1] = offsets[len] + counts[len] as usize;
        }
        let mut symbols = vec![0u16; lengths.len()];
        for (sym, &l) in lengths.iter().enumerate() {
            let lu = l as usize;
            if lu != 0 {
                let idx = offsets[lu];
                symbols[idx] = sym as u16;
                offsets[lu] += 1;
            }
        }
        Ok(Self {
            counts,
            symbols,
            max_len,
        })
    }

    fn decode(&self, br: &mut BitReader) -> Result<u16, &'static str> {
        if self.max_len == 0 {
            return Err("empty Huffman table");
        }
        let mut code: i32 = 0;
        let mut first: i32 = 0;
        let mut index: usize = 0;
        for len in 1..=self.max_len {
            let bit = br.read_bits(1)? as i32;
            code |= bit;
            let count = self.counts[len] as i32;
            if code - count < first {
                return Ok(self.symbols[index + (code - first) as usize]);
            }
            index += count as usize;
            first += count;
            first <<= 1;
            code <<= 1;
        }
        Err("invalid Huffman code")
    }
}

const LEN_EXTRA: [u8; 29] = [
    0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0,
];
const DIST_EXTRA: [u8; 30] = [
    0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13,
    13,
];
const CL_ORDER: [usize; 19] = [
    16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15,
];

fn build_fixed_tables() -> Result<(HuffTable, HuffTable), &'static str> {
    let mut ll_lens = [0u8; 288];
    for i in 0..288 {
        ll_lens[i] = zlib_mod::deflate_fixed_litlen_bits(i as u64) as u8;
    }
    let dist_lens = [5u8; 32];
    Ok((HuffTable::build(&ll_lens)?, HuffTable::build(&dist_lens)?))
}

fn read_dynamic_tables(br: &mut BitReader) -> Result<(HuffTable, HuffTable), &'static str> {
    let hlit = br.read_bits(5)? as usize + 257;
    let hdist = br.read_bits(5)? as usize + 1;
    let hclen = br.read_bits(4)? as usize + 4;
    if hlit > 286 || hdist > 30 {
        return Err("invalid dynamic Huffman counts");
    }
    let mut cl_lens = [0u8; 19];
    for i in 0..hclen {
        cl_lens[CL_ORDER[i]] = br.read_bits(3)? as u8;
    }
    let cl_table = HuffTable::build(&cl_lens)?;
    let total = hlit + hdist;
    let mut lens = Vec::with_capacity(total);
    while lens.len() < total {
        let sym = cl_table.decode(br)?;
        if sym < 16 {
            lens.push(sym as u8);
        } else if sym == 16 {
            let prev = *lens.last().ok_or("repeat code 16 with no previous length")?;
            let rep = br.read_bits(2)? as usize + 3;
            for _ in 0..rep {
                if lens.len() >= total {
                    return Err("code length overflow");
                }
                lens.push(prev);
            }
        } else if sym == 17 {
            let rep = br.read_bits(3)? as usize + 3;
            for _ in 0..rep {
                if lens.len() >= total {
                    return Err("code length overflow");
                }
                lens.push(0);
            }
        } else if sym == 18 {
            let rep = br.read_bits(7)? as usize + 11;
            for _ in 0..rep {
                if lens.len() >= total {
                    return Err("code length overflow");
                }
                lens.push(0);
            }
        } else {
            return Err("invalid code-length symbol");
        }
    }
    let ll_table = HuffTable::build(&lens[..hlit])?;
    let dist_table = HuffTable::build(&lens[hlit..])?;
    Ok((ll_table, dist_table))
}

fn inflate_huffman_block(
    br: &mut BitReader,
    ll_table: &HuffTable,
    dist_table: &HuffTable,
    out: &mut Vec<u8>,
) -> Result<(), &'static str> {
    loop {
        let sym = ll_table.decode(br)?;
        if sym < 256 {
            out.push(sym as u8);
        } else if sym == 256 {
            break;
        } else if sym <= 285 {
            let li = (sym - 257) as usize;
            let base_len = zlib_mod::deflate_len_base(sym as u64) as usize;
            let extra_l = br.read_bits(LEN_EXTRA[li] as u32)? as usize;
            let match_len = base_len + extra_l;

            let dsym = dist_table.decode(br)?;
            if dsym >= 30 {
                return Err("invalid distance code");
            }
            let base_dist = zlib_mod::deflate_dist_base(dsym as u64) as usize;
            let extra_d = br.read_bits(DIST_EXTRA[dsym as usize] as u32)? as usize;
            let dist = base_dist + extra_d;
            if dist == 0 || dist > out.len() {
                return Err("invalid distance too far back");
            }
            for _ in 0..match_len {
                let b = out[out.len() - dist];
                out.push(b);
            }
        } else {
            return Err("invalid literal/length symbol");
        }
    }
    Ok(())
}

fn zlib_decompress_inner(data: &[u8]) -> Result<Vec<u8>, (i32, &'static str)> {
    if data.len() < 6 {
        return Err((Z_BUF_ERROR, "Error -5 while decompressing data: incomplete or truncated stream"));
    }
    let cmf = data[0];
    let flg = data[1];
    if !zlib_mod::zlib_header_valid(cmf as u64, flg as u64) {
        return Err((Z_DATA_ERROR, "Error -3 while decompressing data: incorrect header check"));
    }
    if (flg & 0x20) != 0 {
        return Err((Z_DATA_ERROR, "Error -3 while decompressing data: preset dictionary not supported"));
    }

    let mut br = BitReader::new(data, 2);
    let mut out = Vec::with_capacity(data.len().saturating_mul(2));
    loop {
        let bfinal = br
            .read_bits(1)
            .map_err(|_| (Z_BUF_ERROR, "Error -5 while decompressing data: incomplete or truncated stream"))?;
        let btype = br
            .read_bits(2)
            .map_err(|_| (Z_BUF_ERROR, "Error -5 while decompressing data: incomplete or truncated stream"))?;
        match btype {
            0 => {
                let hdr = br
                    .read_exact_bytes(4)
                    .map_err(|_| (Z_BUF_ERROR, "Error -5 while decompressing data: incomplete or truncated stream"))?;
                let len = u16::from_le_bytes([hdr[0], hdr[1]]);
                let nlen = u16::from_le_bytes([hdr[2], hdr[3]]);
                if (len ^ nlen) != 0xFFFF {
                    return Err((Z_DATA_ERROR, "Error -3 while decompressing data: invalid stored block lengths"));
                }
                let raw = br
                    .read_exact_bytes(len as usize)
                    .map_err(|_| (Z_BUF_ERROR, "Error -5 while decompressing data: incomplete or truncated stream"))?;
                out.extend_from_slice(raw);
            }
            1 => {
                let (ll, dist) = build_fixed_tables().map_err(|m| (Z_DATA_ERROR, m))?;
                inflate_huffman_block(&mut br, &ll, &dist, &mut out)
                    .map_err(|m| (Z_DATA_ERROR, m))?;
            }
            2 => {
                let (ll, dist) = read_dynamic_tables(&mut br).map_err(|m| (Z_DATA_ERROR, m))?;
                inflate_huffman_block(&mut br, &ll, &dist, &mut out)
                    .map_err(|m| (Z_DATA_ERROR, m))?;
            }
            _ => {
                return Err((Z_DATA_ERROR, "Error -3 while decompressing data: invalid block type"));
            }
        }
        if bfinal != 0 {
            break;
        }
    }

    let pos = br.byte_offset();
    if pos + 4 > data.len() {
        return Err((Z_BUF_ERROR, "Error -5 while decompressing data: incomplete or truncated stream"));
    }
    let expected = u32::from_be_bytes([data[pos], data[pos + 1], data[pos + 2], data[pos + 3]]);
    let actual = adler32_fast(1, &out);
    if actual != expected {
        return Err((Z_DATA_ERROR, "Error -3 while decompressing data: incorrect data check"));
    }
    Ok(out)
}

// ── RFC 1951 Deflater (Stored + LZ77 Fixed Huffman) ──────────────────────

const WINDOW_SIZE: usize = 32768;
const HASH_BITS: usize = 15;
const HASH_SIZE: usize = 1 << HASH_BITS;
const HASH_MASK: usize = HASH_SIZE - 1;
const MIN_MATCH: usize = 3;
const MAX_MATCH: usize = 258;

#[inline]
fn hash3(data: &[u8], pos: usize) -> usize {
    let v = ((data[pos] as usize) << 10) ^ ((data[pos + 1] as usize) << 5) ^ (data[pos + 2] as usize);
    v & HASH_MASK
}

fn write_fixed_lit(bw: &mut BitWriter, sym: u32) {
    if sym <= 143 {
        bw.write_code_msb(0x30 + sym, 8);
    } else if sym <= 255 {
        bw.write_code_msb(0x190 + (sym - 144), 9);
    } else if sym <= 279 {
        bw.write_code_msb(sym - 256, 7);
    } else {
        bw.write_code_msb(0xC0 + (sym - 280), 8);
    }
}

fn write_fixed_match(bw: &mut BitWriter, match_len: usize, dist: usize) {
    // Find length symbol 257..285
    let mut lcode = 285u32;
    let mut lbase = 258usize;
    let mut lextra = 0u32;
    if match_len < 258 {
        for sym in 257..=284u32 {
            let b = zlib_mod::deflate_len_base(sym as u64) as usize;
            let nb = zlib_mod::deflate_len_base((sym + 1) as u64) as usize;
            if match_len >= b && match_len < nb {
                lcode = sym;
                lbase = b;
                lextra = LEN_EXTRA[(sym - 257) as usize] as u32;
                break;
            }
        }
    }
    write_fixed_lit(bw, lcode);
    if lextra > 0 {
        bw.write_bits((match_len - lbase) as u32, lextra);
    }

    // Find distance code 0..29
    let mut dcode = 29u32;
    let mut dbase = 24577usize;
    let mut dextra = DIST_EXTRA[29] as u32;
    for sym in 0..29u32 {
        let b = zlib_mod::deflate_dist_base(sym as u64) as usize;
        let nb = zlib_mod::deflate_dist_base((sym + 1) as u64) as usize;
        if dist >= b && dist < nb {
            dcode = sym;
            dbase = b;
            dextra = DIST_EXTRA[sym as usize] as u32;
            break;
        }
    }
    bw.write_code_msb(dcode, 5);
    if dextra > 0 {
        bw.write_bits((dist - dbase) as u32, dextra);
    }
}

fn append_stored_blocks(out: &mut Vec<u8>, data: &[u8]) {
    if data.is_empty() {
        out.push(1);
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&0xFFFFu16.to_le_bytes());
        return;
    }
    let mut pos = 0usize;
    while pos < data.len() {
        let chunk = (data.len() - pos).min(65535);
        let bfinal = if pos + chunk >= data.len() { 1u8 } else { 0u8 };
        let len = chunk as u16;
        let nlen = !len;
        out.push(bfinal);
        out.extend_from_slice(&len.to_le_bytes());
        out.extend_from_slice(&nlen.to_le_bytes());
        out.extend_from_slice(&data[pos..pos + chunk]);
        pos += chunk;
    }
}

fn zlib_compress_inner(data: &[u8], level: i32) -> Vec<u8> {
    if level == 0 {
        if data.len() <= 65535 {
            let vals = to_u64_bytes(data);
            return from_u64_bytes(&zlib_mod::zlib_compress_stored(&vals));
        }
        let mut out = Vec::with_capacity(data.len() + (data.len() / 65535 + 1) * 5 + 6);
        out.push(0x78);
        out.push(0x01);
        append_stored_blocks(&mut out, data);
        out.extend_from_slice(&adler32_fast(1, data).to_be_bytes());
        return out;
    }

    let flg = if level <= 1 {
        0x01u8
    } else if level <= 6 {
        0x9Cu8
    } else {
        0xDAu8
    };
    let max_chain = match level {
        1 => 4usize,
        2 => 8,
        3 => 16,
        4 => 16,
        5 => 32,
        6 => 64,
        7 => 96,
        8 => 128,
        _ => 256,
    };

    let mut bw = BitWriter::new(data.len() + 16);
    bw.out.push(0x78);
    bw.out.push(flg);
    // BFINAL=1, BTYPE=01 (fixed Huffman)
    bw.write_bits(1, 1);
    bw.write_bits(1, 2);

    let n = data.len();
    let mut head = vec![-1i32; HASH_SIZE];
    let mut prev = vec![-1i32; WINDOW_SIZE];

    let mut pos = 0usize;
    while pos < n {
        let mut best_len = 0usize;
        let mut best_dist = 0usize;
        if pos + MIN_MATCH <= n {
            let h = hash3(data, pos);
            let mut cur = head[h];
            prev[pos & (WINDOW_SIZE - 1)] = cur;
            head[h] = pos as i32;

            let max_len = (n - pos).min(MAX_MATCH);
            let mut steps = 0usize;
            while cur >= 0 && steps < max_chain {
                let cpos = cur as usize;
                let dist = pos - cpos;
                if dist == 0 || dist > WINDOW_SIZE {
                    break;
                }
                if data[cpos] == data[pos]
                    && data[cpos + 1] == data[pos + 1]
                    && data[cpos + 2] == data[pos + 2]
                    && (best_len < MIN_MATCH || data[cpos + best_len] == data[pos + best_len])
                {
                    let mut mlen = MIN_MATCH;
                    while mlen < max_len && data[cpos + mlen] == data[pos + mlen] {
                        mlen += 1;
                    }
                    if mlen > best_len {
                        best_len = mlen;
                        best_dist = dist;
                        if best_len == max_len {
                            break;
                        }
                    }
                }
                cur = prev[cpos & (WINDOW_SIZE - 1)];
                steps += 1;
            }
        }

        if best_len >= MIN_MATCH {
            write_fixed_match(&mut bw, best_len, best_dist);
            for k in 1..best_len {
                let p = pos + k;
                if p + MIN_MATCH <= n {
                    let h = hash3(data, p);
                    prev[p & (WINDOW_SIZE - 1)] = head[h];
                    head[h] = p as i32;
                }
            }
            pos += best_len;
        } else {
            write_fixed_lit(&mut bw, data[pos] as u32);
            pos += 1;
        }
    }

    // End of block symbol 256
    write_fixed_lit(&mut bw, 256);
    bw.flush();
    bw.out.extend_from_slice(&adler32_fast(1, data).to_be_bytes());

    // Fallback to stored block if fixed Huffman expanded the payload
    let stored_size = 2 + (if data.is_empty() { 5 } else { ((n + 65534) / 65535) * 5 + n }) + 4;
    if bw.out.len() > stored_size {
        let mut stored = Vec::with_capacity(stored_size);
        stored.push(0x78);
        stored.push(flg);
        append_stored_blocks(&mut stored, data);
        stored.extend_from_slice(&adler32_fast(1, data).to_be_bytes());
        return stored;
    }

    bw.out
}

#[no_mangle]
pub extern "C" fn py_zlib_compress(ptr: *const u8, len: usize, level: i32) -> ByteBuf {
    let data = slice_bytes(ptr, len);
    ByteBuf::from_vec(zlib_compress_inner(data, level))
}

#[no_mangle]
pub extern "C" fn py_zlib_decompress(ptr: *const u8, len: usize) -> ByteBuf {
    let data = slice_bytes(ptr, len);
    match zlib_decompress_inner(data) {
        Ok(out) => ByteBuf::from_vec(out),
        Err((code, msg)) => ByteBuf::error(code, msg),
    }
}

// ── Verified cli_log_mod shims ───────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_path_splitext_idx(ptr: *const u8, len: usize) -> i64 {
    let input = to_i64_bytes(slice_bytes(ptr, len));
    cli_log_mod::path_splitext_idx(&input) as i64
}

#[no_mangle]
pub extern "C" fn py_log_should_emit(record_level: i64, effective_level: i64) -> i32 {
    if cli_log_mod::log_should_emit(record_level, effective_level) {
        1
    } else {
        0
    }
}

#[no_mangle]
pub extern "C" fn py_log_effective_level(own_level: i64, parent_level: i64) -> i64 {
    cli_log_mod::log_effective_level(own_level, parent_level)
}

#[no_mangle]
pub extern "C" fn py_log_parse_level(ptr: *const u8, len: usize) -> i64 {
    let input = to_i64_bytes(slice_bytes(ptr, len));
    cli_log_mod::log_parse_level(&input)
}

#[no_mangle]
pub extern "C" fn py_cli_classify_token(ptr: *const u8, len: usize) -> i64 {
    let input = to_i64_bytes(slice_bytes(ptr, len));
    cli_log_mod::cli_classify_token(&input)
}

// ── os.path.abspath ──────────────────────────────────────────────────────

fn normalize_path_bytes(raw: &[u8]) -> Vec<u8> {
    if raw.is_empty() {
        return b".".to_vec();
    }
    let init_slashes = if raw.starts_with(b"/") {
        if raw.starts_with(b"//") && !raw.starts_with(b"///") {
            2
        } else {
            1
        }
    } else {
        0
    };
    let mut stack: Vec<&[u8]> = Vec::new();
    for seg in raw.split(|&b| b == b'/') {
        if seg.is_empty() || seg == b"." {
            continue;
        }
        if seg == b".." {
            if init_slashes > 0 {
                stack.pop();
            } else if stack.last().map(|&s| s == b"..").unwrap_or(false) || stack.is_empty() {
                stack.push(b"..");
            } else {
                stack.pop();
            }
        } else {
            stack.push(seg);
        }
    }
    let mut out = Vec::with_capacity(raw.len() + 2);
    for _ in 0..init_slashes {
        out.push(b'/');
    }
    for (i, seg) in stack.iter().enumerate() {
        if i > 0 {
            out.push(b'/');
        }
        out.extend_from_slice(seg);
    }
    if out.is_empty() {
        b".".to_vec()
    } else {
        out
    }
}

#[no_mangle]
pub extern "C" fn py_os_abspath(ptr: *const u8, len: usize) -> ByteBuf {
    let raw = slice_bytes(ptr, len);
    let combined = if raw.starts_with(b"/") {
        raw.to_vec()
    } else {
        match env::current_dir() {
            Ok(cwd) => {
                let mut v = cwd.into_os_string().as_bytes().to_vec();
                if !raw.is_empty() {
                    if !v.ends_with(b"/") {
                        v.push(b'/');
                    }
                    v.extend_from_slice(raw);
                }
                v
            }
            Err(e) => return io_err_buf(e),
        }
    };
    ByteBuf::from_vec(normalize_path_bytes(&combined))
}

// ── Tempfile Rust OS FFI ─────────────────────────────────────────────────

const TEMP_CHARS: &[u8] = b"abcdefghijklmnopqrstuvwxyz0123456789_";

fn make_temp_name(attempt: u64) -> String {
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_nanos() as u64)
        .unwrap_or(0);
    let pid = std::process::id() as u64;
    let cnt = TEMP_COUNTER.fetch_add(1, Ordering::Relaxed);
    let mut state = nanos
        .wrapping_mul(6364136223846793005)
        .wrapping_add(pid ^ (cnt << 17) ^ (attempt << 31));
    let mut name = String::with_capacity(8);
    for _ in 0..8 {
        state = state
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        let idx = ((state >> 33) as usize) % TEMP_CHARS.len();
        name.push(TEMP_CHARS[idx] as char);
    }
    name
}

#[no_mangle]
pub extern "C" fn py_tempfile_gettempdir() -> ByteBuf {
    let dir = env::temp_dir();
    let s = dir.to_string_lossy();
    let trimmed = if s.len() > 1 && s.ends_with('/') {
        &s[..s.len() - 1]
    } else {
        &s
    };
    ByteBuf::from_string(trimmed.to_string())
}

#[no_mangle]
pub extern "C" fn py_tempfile_mkstemp(
    dir_ptr: *const u8,
    dir_len: usize,
    prefix_ptr: *const u8,
    prefix_len: usize,
    suffix_ptr: *const u8,
    suffix_len: usize,
    fd_out: *mut i32,
) -> ByteBuf {
    let dir_str = match unsafe { slice_to_str(dir_ptr, dir_len) } {
        Ok(s) if !s.is_empty() => s.to_string(),
        Ok(_) => env::temp_dir().to_string_lossy().to_string(),
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 dir"),
    };
    let pref = match unsafe { slice_to_str(prefix_ptr, prefix_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 prefix"),
    };
    let suf = match unsafe { slice_to_str(suffix_ptr, suffix_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 suffix"),
    };

    let base = Path::new(&dir_str);
    for attempt in 0..1000u64 {
        let candidate = base.join(format!("{}{}{}", pref, make_temp_name(attempt), suf));
        match OpenOptions::new()
            .read(true)
            .write(true)
            .create_new(true)
            .mode(0o600)
            .open(&candidate)
        {
            Ok(file) => {
                let fd = file.into_raw_fd();
                if !fd_out.is_null() {
                    unsafe { *fd_out = fd };
                }
                return ByteBuf::from_vec(candidate.into_os_string().as_bytes().to_vec());
            }
            Err(e) if e.kind() == io::ErrorKind::AlreadyExists => continue,
            Err(e) => return io_err_buf(e),
        }
    }
    ByteBuf::error(17, "No usable temporary file name found")
}

#[no_mangle]
pub extern "C" fn py_tempfile_mkdtemp(
    dir_ptr: *const u8,
    dir_len: usize,
    prefix_ptr: *const u8,
    prefix_len: usize,
    suffix_ptr: *const u8,
    suffix_len: usize,
) -> ByteBuf {
    let dir_str = match unsafe { slice_to_str(dir_ptr, dir_len) } {
        Ok(s) if !s.is_empty() => s.to_string(),
        Ok(_) => env::temp_dir().to_string_lossy().to_string(),
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 dir"),
    };
    let pref = match unsafe { slice_to_str(prefix_ptr, prefix_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 prefix"),
    };
    let suf = match unsafe { slice_to_str(suffix_ptr, suffix_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(EINVAL_CODE, "invalid UTF-8 suffix"),
    };

    let base = Path::new(&dir_str);
    let mut builder = DirBuilder::new();
    builder.mode(0o700);
    for attempt in 0..1000u64 {
        let candidate = base.join(format!("{}{}{}", pref, make_temp_name(attempt), suf));
        match builder.create(&candidate) {
            Ok(()) => {
                return ByteBuf::from_vec(candidate.into_os_string().as_bytes().to_vec());
            }
            Err(e) if e.kind() == io::ErrorKind::AlreadyExists => continue,
            Err(e) => return io_err_buf(e),
        }
    }
    ByteBuf::error(17, "No usable temporary directory name found")
}

// ── Glob Rust OS FFI (self-contained, no fnmatch dependency) ──────────────

fn glob_has_magic_bytes(s: &[u8]) -> bool {
    s.iter().any(|&b| b == b'*' || b == b'?' || b == b'[')
}

fn match_char_class(pat: &[u8], start: usize, ch: u8) -> Option<(bool, usize)> {
    let mut i = start + 1;
    if i >= pat.len() {
        return None;
    }
    let negated = pat[i] == b'!';
    if negated {
        i += 1;
    }
    let mut close = i;
    if close < pat.len() && pat[close] == b']' {
        close += 1;
    }
    while close < pat.len() && pat[close] != b']' {
        close += 1;
    }
    if close >= pat.len() {
        return None;
    }
    let mut matched = false;
    let mut j = i;
    while j < close {
        if j + 2 < close && pat[j + 1] == b'-' {
            if ch >= pat[j] && ch <= pat[j + 2] {
                matched = true;
            }
            j += 3;
        } else {
            if ch == pat[j] {
                matched = true;
            }
            j += 1;
        }
    }
    let hit = if negated { !matched } else { matched };
    Some((hit, close + 1))
}

fn glob_match_segment(pat: &[u8], name: &[u8]) -> bool {
    let mut pi = 0usize;
    let mut ni = 0usize;
    let mut star_pi: Option<usize> = None;
    let mut star_ni = 0usize;

    while ni < name.len() {
        if pi < pat.len() {
            match pat[pi] {
                b'*' => {
                    star_pi = Some(pi);
                    star_ni = ni;
                    pi += 1;
                    continue;
                }
                b'?' => {
                    pi += 1;
                    ni += 1;
                    continue;
                }
                b'[' => {
                    if let Some((hit, next_pi)) = match_char_class(pat, pi, name[ni]) {
                        if hit {
                            pi = next_pi;
                            ni += 1;
                            continue;
                        }
                    } else if name[ni] == b'[' {
                        pi += 1;
                        ni += 1;
                        continue;
                    }
                }
                c if c == name[ni] => {
                    pi += 1;
                    ni += 1;
                    continue;
                }
                _ => {}
            }
        }
        if let Some(sp) = star_pi {
            star_ni += 1;
            ni = star_ni;
            pi = sp + 1;
        } else {
            return false;
        }
    }
    while pi < pat.len() && pat[pi] == b'*' {
        pi += 1;
    }
    pi == pat.len()
}

fn join_rel_bytes(base: &[u8], seg: &[u8]) -> Vec<u8> {
    if base.is_empty() {
        seg.to_vec()
    } else if base == b"/" {
        let mut v = Vec::with_capacity(1 + seg.len());
        v.push(b'/');
        v.extend_from_slice(seg);
        v
    } else {
        let mut v = Vec::with_capacity(base.len() + 1 + seg.len());
        v.extend_from_slice(base);
        if !base.ends_with(b"/") {
            v.push(b'/');
        }
        v.extend_from_slice(seg);
        v
    }
}

fn push_glob_result(
    mut rel: Vec<u8>,
    dirs_only: bool,
    results: &mut Vec<Vec<u8>>,
    seen: &mut HashSet<Vec<u8>>,
) {
    if dirs_only && !rel.ends_with(b"/") {
        rel.push(b'/');
    }
    if seen.insert(rel.clone()) {
        results.push(rel);
    }
}

fn glob_walk_recursive(
    fs_root: Option<&Path>,
    cur_rel: &[u8],
    segs: &[Vec<u8>],
    seg_idx: usize,
    recursive: bool,
    include_hidden: bool,
    dirs_only: bool,
    results: &mut Vec<Vec<u8>>,
    seen: &mut HashSet<Vec<u8>>,
) {
    let cur_fs = if let Some(root) = fs_root {
        if cur_rel.is_empty() {
            root.to_path_buf()
        } else {
            let rel_s = std::ffi::OsStr::from_bytes(cur_rel);
            root.join(rel_s)
        }
    } else if cur_rel.is_empty() {
        PathBuf::from(".")
    } else {
        PathBuf::from(std::ffi::OsStr::from_bytes(cur_rel))
    };

    if seg_idx == segs.len() {
        if dirs_only {
            if cur_fs.is_dir() {
                push_glob_result(cur_rel.to_vec(), true, results, seen);
            }
        } else if !cur_rel.is_empty() {
            push_glob_result(cur_rel.to_vec(), false, results, seen);
        }
        return;
    }

    let seg = &segs[seg_idx];

    if recursive && seg == b"**" {
        // Match zero directories
        glob_walk_recursive(
            fs_root,
            cur_rel,
            segs,
            seg_idx + 1,
            recursive,
            include_hidden,
            dirs_only,
            results,
            seen,
        );
        // Recurse into subdirectories (and yield dirs if trailing ** or trailing **/)
        if let Ok(rd) = fs::read_dir(&cur_fs) {
            for entry in rd.flatten() {
                let name = entry.file_name();
                let nb = name.as_bytes();
                if nb == b"." || nb == b".." {
                    continue;
                }
                if !include_hidden && nb.starts_with(b".") {
                    continue;
                }
                let next_rel = join_rel_bytes(cur_rel, nb);
                let next_fs = cur_fs.join(&name);
                if seg_idx + 1 == segs.len() {
                    if !dirs_only || next_fs.is_dir() {
                        push_glob_result(next_rel.clone(), dirs_only, results, seen);
                    }
                }
                if let Ok(ft) = entry.file_type() {
                    if ft.is_dir() && !ft.is_symlink() {
                        glob_walk_recursive(
                            fs_root,
                            &next_rel,
                            segs,
                            seg_idx,
                            recursive,
                            include_hidden,
                            dirs_only,
                            results,
                            seen,
                        );
                    }
                }
            }
        }
        return;
    }

    if !glob_has_magic_bytes(seg) {
        if seg == b"." || seg == b".." {
            let next_rel = join_rel_bytes(cur_rel, seg);
            let next_fs = cur_fs.join(std::ffi::OsStr::from_bytes(seg));
            if seg_idx + 1 == segs.len() {
                if next_fs.symlink_metadata().is_ok() && (!dirs_only || next_fs.is_dir()) {
                    push_glob_result(next_rel, dirs_only, results, seen);
                }
            } else if next_fs.is_dir() {
                glob_walk_recursive(
                    fs_root,
                    &next_rel,
                    segs,
                    seg_idx + 1,
                    recursive,
                    include_hidden,
                    dirs_only,
                    results,
                    seen,
                );
            }
            return;
        }
        let next_rel = join_rel_bytes(cur_rel, seg);
        let next_fs = cur_fs.join(std::ffi::OsStr::from_bytes(seg));
        if seg_idx + 1 == segs.len() {
            if next_fs.symlink_metadata().is_ok() && (!dirs_only || next_fs.is_dir()) {
                push_glob_result(next_rel, dirs_only, results, seen);
            }
        } else if next_fs.is_dir() {
            glob_walk_recursive(
                fs_root,
                &next_rel,
                segs,
                seg_idx + 1,
                recursive,
                include_hidden,
                dirs_only,
                results,
                seen,
            );
        }
        return;
    }

    let pat_matches_dot = seg.starts_with(b".");
    if let Ok(rd) = fs::read_dir(&cur_fs) {
        for entry in rd.flatten() {
            let name = entry.file_name();
            let nb = name.as_bytes();
            if nb == b"." || nb == b".." {
                continue;
            }
            if !include_hidden && !pat_matches_dot && nb.starts_with(b".") {
                continue;
            }
            if !glob_match_segment(seg, nb) {
                continue;
            }
            let next_rel = join_rel_bytes(cur_rel, nb);
            let next_fs = cur_fs.join(&name);
            if seg_idx + 1 == segs.len() {
                if !dirs_only || next_fs.is_dir() {
                    push_glob_result(next_rel, dirs_only, results, seen);
                }
            } else if next_fs.is_dir() {
                glob_walk_recursive(
                    fs_root,
                    &next_rel,
                    segs,
                    seg_idx + 1,
                    recursive,
                    include_hidden,
                    dirs_only,
                    results,
                    seen,
                );
            }
        }
    }
}

#[no_mangle]
pub extern "C" fn py_glob_has_magic(ptr: *const u8, len: usize) -> i32 {
    if glob_has_magic_bytes(slice_bytes(ptr, len)) {
        1
    } else {
        0
    }
}

#[no_mangle]
pub extern "C" fn py_glob_search(
    root_ptr: *const u8,
    root_len: usize,
    pat_ptr: *const u8,
    pat_len: usize,
    recursive: i32,
    include_hidden: i32,
) -> ByteBuf {
    let root_bytes = slice_bytes(root_ptr, root_len);
    let pat_bytes = slice_bytes(pat_ptr, pat_len);
    if pat_bytes.is_empty() {
        return encode_byte_list(&[]);
    }

    let is_abs = pat_bytes.starts_with(b"/");
    let dirs_only = pat_bytes.ends_with(b"/");
    let segs: Vec<Vec<u8>> = pat_bytes
        .split(|&b| b == b'/')
        .filter(|s| !s.is_empty())
        .map(|s| s.to_vec())
        .collect();

    if segs.is_empty() {
        if is_abs {
            return encode_byte_list(&[b"/".to_vec()]);
        }
        return encode_byte_list(&[]);
    }

    let fs_root = if is_abs {
        None
    } else if !root_bytes.is_empty() {
        Some(Path::new(std::ffi::OsStr::from_bytes(root_bytes)))
    } else {
        None
    };
    let start_rel: &[u8] = if is_abs { b"/" } else { b"" };

    let mut results = Vec::new();
    let mut seen = HashSet::new();
    glob_walk_recursive(
        fs_root,
        start_rel,
        &segs,
        0,
        recursive != 0,
        include_hidden != 0,
        dirs_only,
        &mut results,
        &mut seen,
    );
    encode_byte_list(&results)
}
