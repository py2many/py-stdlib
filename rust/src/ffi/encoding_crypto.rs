use std::fs::File;
use std::io::Read;
use std::os::raw::c_int;
use std::ptr;

use crate::ffi::common::ByteBuf;
use crate::gen::{base64_mod, crypto_ext_mod};

fn hex_encode(bytes: &[u8]) -> String {
    let input: Vec<u64> = bytes.iter().map(|&b| b as u64).collect();
    let encoded = base64_mod::hex_encode_bytes(&input);
    let out: Vec<u8> = encoded.into_iter().map(|b| (b & 0xFF) as u8).collect();
    unsafe { String::from_utf8_unchecked(out) }
}

fn u8_slice_to_u64_vec(data: *const u8, len: usize) -> Vec<u64> {
    if data.is_null() || len == 0 {
        return Vec::new();
    }
    unsafe { std::slice::from_raw_parts(data, len) }
        .iter()
        .map(|&b| b as u64)
        .collect()
}

fn u64_vec_to_bytebuf(v: Vec<u64>) -> ByteBuf {
    let bytes: Vec<u8> = v.into_iter().map(|b| (b & 0xFF) as u8).collect();
    ByteBuf::from_vec(bytes)
}

fn read_urandom(n: usize) -> Result<Vec<u8>, std::io::Error> {
    if n == 0 {
        return Ok(Vec::new());
    }
    let mut file = File::open("/dev/urandom")?;
    let mut buf = vec![0u8; n];
    file.read_exact(&mut buf)?;
    Ok(buf)
}

// ──────────────────────────────────────────────────────────────────────────
// Base64 / Base32 / Hex / CRC-32 / Adler-32 (`base64_mod`)
// ──────────────────────────────────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_b64_encode(data: *const u8, len: usize, urlsafe: c_int) -> ByteBuf {
    let input = u8_slice_to_u64_vec(data, len);
    let encoded = base64_mod::b64_encode_bytes(&input, urlsafe != 0);
    u64_vec_to_bytebuf(encoded)
}

#[no_mangle]
pub extern "C" fn py_b64_decode(
    data: *const u8,
    len: usize,
    urlsafe: c_int,
    validate: c_int,
) -> ByteBuf {
    let us = urlsafe != 0;
    let strict = validate != 0;
    let raw = if data.is_null() || len == 0 {
        &[][..]
    } else {
        unsafe { std::slice::from_raw_parts(data, len) }
    };

    let mut filtered: Vec<u64> = Vec::with_capacity(raw.len());
    for &b in raw {
        let code = base64_mod::b64_decode_char(b as u64, us);
        if code == 255 {
            if strict {
                return ByteBuf::error(-1, "Non-base64 digit found");
            }
            continue;
        }
        filtered.push(b as u64);
    }

    if filtered.is_empty() {
        return ByteBuf::empty();
    }
    if (filtered.len() % 4) != 0 {
        return ByteBuf::error(-1, "Incorrect padding");
    }

    // Reject '=' padding anywhere before the last two characters of the final block.
    let n = filtered.len();
    for (idx, &ch) in filtered.iter().enumerate() {
        if ch == (b'=' as u64) && idx < n - 2 {
            return ByteBuf::error(-1, "Incorrect padding");
        }
    }

    let decoded = base64_mod::b64_decode_bytes(&filtered, us);
    if decoded.is_empty() {
        return ByteBuf::error(-1, "Incorrect padding");
    }
    u64_vec_to_bytebuf(decoded)
}

#[no_mangle]
pub extern "C" fn py_b32_encode(data: *const u8, len: usize) -> ByteBuf {
    let input = u8_slice_to_u64_vec(data, len);
    let encoded = base64_mod::b32_encode_bytes(&input);
    u64_vec_to_bytebuf(encoded)
}

#[no_mangle]
pub extern "C" fn py_b32_decode(
    data: *const u8,
    len: usize,
    casefold: c_int,
    map01: u8,
) -> ByteBuf {
    if len == 0 {
        return ByteBuf::empty();
    }
    if data.is_null() {
        return ByteBuf::error(-1, "Non-base32 digit found");
    }
    let raw = unsafe { std::slice::from_raw_parts(data, len) };
    let mut normalized: Vec<u64> = Vec::with_capacity(raw.len());
    for &b in raw {
        let mut ch = b;
        if map01 != 0 {
            if ch == b'0' {
                ch = b'O';
            } else if ch == b'1' {
                ch = map01;
            }
        }
        if casefold != 0 && ch >= b'a' && ch <= b'z' {
            ch -= 32;
        }
        if base64_mod::b32_decode_char(ch as u64) == 255 {
            return ByteBuf::error(-1, "Non-base32 digit found");
        }
        normalized.push(ch as u64);
    }

    if (normalized.len() % 8) != 0 {
        return ByteBuf::error(-1, "Incorrect padding");
    }

    let decoded = base64_mod::b32_decode_bytes(&normalized);
    if decoded.is_empty() {
        return ByteBuf::error(-1, "Incorrect padding");
    }
    u64_vec_to_bytebuf(decoded)
}

#[no_mangle]
pub extern "C" fn py_hex_encode(data: *const u8, len: usize) -> ByteBuf {
    let input = u8_slice_to_u64_vec(data, len);
    let encoded = base64_mod::hex_encode_bytes(&input);
    u64_vec_to_bytebuf(encoded)
}

#[no_mangle]
pub extern "C" fn py_hex_decode(data: *const u8, len: usize) -> ByteBuf {
    if len == 0 {
        return ByteBuf::empty();
    }
    if (len % 2) != 0 {
        return ByteBuf::error(-1, "Odd-length string");
    }
    if data.is_null() {
        return ByteBuf::error(-2, "Non-hexadecimal digit found");
    }
    let raw = unsafe { std::slice::from_raw_parts(data, len) };
    let mut input: Vec<u64> = Vec::with_capacity(len);
    for &b in raw {
        if base64_mod::hex_nibble_decode(b as u64) == 255 {
            return ByteBuf::error(-2, "Non-hexadecimal digit found");
        }
        input.push(b as u64);
    }
    let decoded = base64_mod::hex_decode_bytes(&input);
    u64_vec_to_bytebuf(decoded)
}

#[no_mangle]
pub extern "C" fn py_crc32(value: u32, data: *const u8, len: usize) -> u32 {
    let input = u8_slice_to_u64_vec(data, len);
    (base64_mod::crc32_update(value as u64, &input) & 0xFFFF_FFFF) as u32
}

#[no_mangle]
pub extern "C" fn py_adler32(value: u32, data: *const u8, len: usize) -> u32 {
    let input = u8_slice_to_u64_vec(data, len);
    (base64_mod::adler32_update(value as u64, &input) & 0xFFFF_FFFF) as u32
}

// ──────────────────────────────────────────────────────────────────────────
// MD5 (RFC 1321) backed by `crypto_ext_mod`
// ──────────────────────────────────────────────────────────────────────────

#[derive(Clone)]
pub struct PyMd5 {
    state: Vec<u64>,
    buf: Vec<u8>,
    total_len: u64,
}

impl PyMd5 {
    fn new() -> Self {
        Self {
            state: crypto_ext_mod::md5_init(),
            buf: Vec::with_capacity(64),
            total_len: 0,
        }
    }

    fn compress_block(state: &mut Vec<u64>, block: &[u8]) {
        let block_u64: Vec<u64> = block.iter().map(|&b| b as u64).collect();
        *state = crypto_ext_mod::md5_compress(state, &block_u64);
    }

    fn update(&mut self, data: &[u8]) {
        if data.is_empty() {
            return;
        }
        self.total_len = self.total_len.wrapping_add(data.len() as u64);
        let mut offset = 0usize;
        if !self.buf.is_empty() {
            let need = 64 - self.buf.len();
            let take = need.min(data.len());
            self.buf.extend_from_slice(&data[..take]);
            offset += take;
            if self.buf.len() == 64 {
                Self::compress_block(&mut self.state, &self.buf);
                self.buf.clear();
            }
        }
        while offset + 64 <= data.len() {
            Self::compress_block(&mut self.state, &data[offset..offset + 64]);
            offset += 64;
        }
        if offset < data.len() {
            self.buf.extend_from_slice(&data[offset..]);
        }
    }

    fn finalize_bytes(&self) -> [u8; 16] {
        let mut state = self.state.clone();
        let mut tail = self.buf.clone();
        tail.push(0x80);
        while (tail.len() % 64) != 56 {
            tail.push(0);
        }
        let bit_len: u64 = self.total_len.wrapping_mul(8);
        tail.extend_from_slice(&bit_len.to_le_bytes());
        for chunk in tail.chunks_exact(64) {
            Self::compress_block(&mut state, chunk);
        }
        let bytes_u64 = crypto_ext_mod::md5_state_to_bytes(&state);
        let mut out = [0u8; 16];
        for i in 0..16 {
            out[i] = (bytes_u64[i] & 0xFF) as u8;
        }
        out
    }
}

#[no_mangle]
pub extern "C" fn py_md5_new() -> *mut PyMd5 {
    Box::into_raw(Box::new(PyMd5::new()))
}

#[no_mangle]
pub extern "C" fn py_md5_free(ctx: *mut PyMd5) {
    if !ctx.is_null() {
        unsafe {
            let _ = Box::from_raw(ctx);
        }
    }
}

#[no_mangle]
pub extern "C" fn py_md5_copy(ctx: *const PyMd5) -> *mut PyMd5 {
    if ctx.is_null() {
        return ptr::null_mut();
    }
    Box::into_raw(Box::new(unsafe { (*ctx).clone() }))
}

#[no_mangle]
pub extern "C" fn py_md5_update(ctx: *mut PyMd5, data: *const u8, len: usize) {
    if ctx.is_null() || data.is_null() || len == 0 {
        return;
    }
    unsafe {
        (*ctx).update(std::slice::from_raw_parts(data, len));
    }
}

#[no_mangle]
pub extern "C" fn py_md5_digest(ctx: *const PyMd5, out: *mut u8) -> c_int {
    if ctx.is_null() || out.is_null() {
        return -1;
    }
    let digest = unsafe { (*ctx).finalize_bytes() };
    unsafe {
        ptr::copy_nonoverlapping(digest.as_ptr(), out, 16);
    }
    0
}

#[no_mangle]
pub extern "C" fn py_md5_hexdigest(ctx: *const PyMd5) -> ByteBuf {
    if ctx.is_null() {
        return ByteBuf::error(-1, "null md5 context");
    }
    ByteBuf::from_string(hex_encode(&unsafe { (*ctx).finalize_bytes() }))
}

// ──────────────────────────────────────────────────────────────────────────
// SHA-1 (FIPS 180-4) backed by `crypto_ext_mod`
// ──────────────────────────────────────────────────────────────────────────

#[derive(Clone)]
pub struct PySha1 {
    state: Vec<u64>,
    buf: Vec<u8>,
    total_len: u64,
}

impl PySha1 {
    fn new() -> Self {
        Self {
            state: crypto_ext_mod::sha1_init(),
            buf: Vec::with_capacity(64),
            total_len: 0,
        }
    }

    fn compress_block(state: &mut Vec<u64>, block: &[u8]) {
        let block_u64: Vec<u64> = block.iter().map(|&b| b as u64).collect();
        *state = crypto_ext_mod::sha1_compress(state, &block_u64);
    }

    fn update(&mut self, data: &[u8]) {
        if data.is_empty() {
            return;
        }
        self.total_len = self.total_len.wrapping_add(data.len() as u64);
        let mut offset = 0usize;
        if !self.buf.is_empty() {
            let need = 64 - self.buf.len();
            let take = need.min(data.len());
            self.buf.extend_from_slice(&data[..take]);
            offset += take;
            if self.buf.len() == 64 {
                Self::compress_block(&mut self.state, &self.buf);
                self.buf.clear();
            }
        }
        while offset + 64 <= data.len() {
            Self::compress_block(&mut self.state, &data[offset..offset + 64]);
            offset += 64;
        }
        if offset < data.len() {
            self.buf.extend_from_slice(&data[offset..]);
        }
    }

    fn finalize_bytes(&self) -> [u8; 20] {
        let mut state = self.state.clone();
        let mut tail = self.buf.clone();
        tail.push(0x80);
        while (tail.len() % 64) != 56 {
            tail.push(0);
        }
        let bit_len: u64 = self.total_len.wrapping_mul(8);
        tail.extend_from_slice(&bit_len.to_be_bytes());
        for chunk in tail.chunks_exact(64) {
            Self::compress_block(&mut state, chunk);
        }
        let bytes_u64 = crypto_ext_mod::sha1_state_to_bytes(&state);
        let mut out = [0u8; 20];
        for i in 0..20 {
            out[i] = (bytes_u64[i] & 0xFF) as u8;
        }
        out
    }
}

#[no_mangle]
pub extern "C" fn py_sha1_new() -> *mut PySha1 {
    Box::into_raw(Box::new(PySha1::new()))
}

#[no_mangle]
pub extern "C" fn py_sha1_free(ctx: *mut PySha1) {
    if !ctx.is_null() {
        unsafe {
            let _ = Box::from_raw(ctx);
        }
    }
}

#[no_mangle]
pub extern "C" fn py_sha1_copy(ctx: *const PySha1) -> *mut PySha1 {
    if ctx.is_null() {
        return ptr::null_mut();
    }
    Box::into_raw(Box::new(unsafe { (*ctx).clone() }))
}

#[no_mangle]
pub extern "C" fn py_sha1_update(ctx: *mut PySha1, data: *const u8, len: usize) {
    if ctx.is_null() || data.is_null() || len == 0 {
        return;
    }
    unsafe {
        (*ctx).update(std::slice::from_raw_parts(data, len));
    }
}

#[no_mangle]
pub extern "C" fn py_sha1_digest(ctx: *const PySha1, out: *mut u8) -> c_int {
    if ctx.is_null() || out.is_null() {
        return -1;
    }
    let digest = unsafe { (*ctx).finalize_bytes() };
    unsafe {
        ptr::copy_nonoverlapping(digest.as_ptr(), out, 20);
    }
    0
}

#[no_mangle]
pub extern "C" fn py_sha1_hexdigest(ctx: *const PySha1) -> ByteBuf {
    if ctx.is_null() {
        return ByteBuf::error(-1, "null sha1 context");
    }
    ByteBuf::from_string(hex_encode(&unsafe { (*ctx).finalize_bytes() }))
}

// ──────────────────────────────────────────────────────────────────────────
// SHA-512 (FIPS 180-4) backed by `crypto_ext_mod`
// ──────────────────────────────────────────────────────────────────────────

#[derive(Clone)]
pub struct PySha512 {
    state: Vec<u64>,
    buf: Vec<u8>,
    total_len: u64,
}

impl PySha512 {
    fn new() -> Self {
        Self {
            state: crypto_ext_mod::sha512_init(),
            buf: Vec::with_capacity(128),
            total_len: 0,
        }
    }

    fn compress_block(state: &mut Vec<u64>, block: &[u8]) {
        let block_u64: Vec<u64> = block.iter().map(|&b| b as u64).collect();
        *state = crypto_ext_mod::sha512_compress(state, &block_u64);
    }

    fn update(&mut self, data: &[u8]) {
        if data.is_empty() {
            return;
        }
        self.total_len = self.total_len.wrapping_add(data.len() as u64);
        let mut offset = 0usize;
        if !self.buf.is_empty() {
            let need = 128 - self.buf.len();
            let take = need.min(data.len());
            self.buf.extend_from_slice(&data[..take]);
            offset += take;
            if self.buf.len() == 128 {
                Self::compress_block(&mut self.state, &self.buf);
                self.buf.clear();
            }
        }
        while offset + 128 <= data.len() {
            Self::compress_block(&mut self.state, &data[offset..offset + 128]);
            offset += 128;
        }
        if offset < data.len() {
            self.buf.extend_from_slice(&data[offset..]);
        }
    }

    fn finalize_bytes(&self) -> [u8; 64] {
        let mut state = self.state.clone();
        let mut tail = self.buf.clone();
        tail.push(0x80);
        while (tail.len() % 128) != 112 {
            tail.push(0);
        }
        let bit_len: u128 = (self.total_len as u128).wrapping_mul(8);
        tail.extend_from_slice(&bit_len.to_be_bytes());
        for chunk in tail.chunks_exact(128) {
            Self::compress_block(&mut state, chunk);
        }
        let bytes_u64 = crypto_ext_mod::sha512_state_to_bytes(&state);
        let mut out = [0u8; 64];
        for i in 0..64 {
            out[i] = (bytes_u64[i] & 0xFF) as u8;
        }
        out
    }
}

#[no_mangle]
pub extern "C" fn py_sha512_new() -> *mut PySha512 {
    Box::into_raw(Box::new(PySha512::new()))
}

#[no_mangle]
pub extern "C" fn py_sha512_free(ctx: *mut PySha512) {
    if !ctx.is_null() {
        unsafe {
            let _ = Box::from_raw(ctx);
        }
    }
}

#[no_mangle]
pub extern "C" fn py_sha512_copy(ctx: *const PySha512) -> *mut PySha512 {
    if ctx.is_null() {
        return ptr::null_mut();
    }
    Box::into_raw(Box::new(unsafe { (*ctx).clone() }))
}

#[no_mangle]
pub extern "C" fn py_sha512_update(ctx: *mut PySha512, data: *const u8, len: usize) {
    if ctx.is_null() || data.is_null() || len == 0 {
        return;
    }
    unsafe {
        (*ctx).update(std::slice::from_raw_parts(data, len));
    }
}

#[no_mangle]
pub extern "C" fn py_sha512_digest(ctx: *const PySha512, out: *mut u8) -> c_int {
    if ctx.is_null() || out.is_null() {
        return -1;
    }
    let digest = unsafe { (*ctx).finalize_bytes() };
    unsafe {
        ptr::copy_nonoverlapping(digest.as_ptr(), out, 64);
    }
    0
}

#[no_mangle]
pub extern "C" fn py_sha512_hexdigest(ctx: *const PySha512) -> ByteBuf {
    if ctx.is_null() {
        return ByteBuf::error(-1, "null sha512 context");
    }
    ByteBuf::from_string(hex_encode(&unsafe { (*ctx).finalize_bytes() }))
}

// ──────────────────────────────────────────────────────────────────────────
// HMAC pad / Constant-time compare / CSPRNG / UUID (`crypto_ext_mod`)
// ──────────────────────────────────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_hmac_pad_key(
    key: *const u8,
    key_len: usize,
    block_size: usize,
    pad_byte: u8,
) -> ByteBuf {
    let k = u8_slice_to_u64_vec(key, key_len);
    let padded = crypto_ext_mod::hmac_pad_key(&k, block_size as i32, pad_byte as u64);
    u64_vec_to_bytebuf(padded)
}

#[no_mangle]
pub extern "C" fn py_ct_compare_bytes(
    a: *const u8,
    a_len: usize,
    b: *const u8,
    b_len: usize,
) -> c_int {
    let va = u8_slice_to_u64_vec(a, a_len);
    let vb = u8_slice_to_u64_vec(b, b_len);
    if crypto_ext_mod::ct_compare_bytes(&va, &vb) {
        1
    } else {
        0
    }
}

#[no_mangle]
pub extern "C" fn py_csprng_bytes(n: usize) -> ByteBuf {
    match read_urandom(n) {
        Ok(buf) => ByteBuf::from_vec(buf),
        Err(e) => ByteBuf::error(-1, &e.to_string()),
    }
}

#[no_mangle]
pub extern "C" fn py_uuid_set_version_variant(raw16: *const u8, version: u8) -> ByteBuf {
    if raw16.is_null() {
        return ByteBuf::error(-1, "null uuid bytes");
    }
    let input = u8_slice_to_u64_vec(raw16, 16);
    let out = crypto_ext_mod::uuid_set_version_variant(&input, version as u64);
    u64_vec_to_bytebuf(out)
}

#[no_mangle]
pub extern "C" fn py_uuid_format(raw16: *const u8) -> ByteBuf {
    if raw16.is_null() {
        return ByteBuf::error(-1, "null uuid bytes");
    }
    let input = u8_slice_to_u64_vec(raw16, 16);
    let formatted = crypto_ext_mod::uuid_format_bytes(&input);
    u64_vec_to_bytebuf(formatted)
}

#[no_mangle]
pub extern "C" fn py_uuid4_bytes() -> ByteBuf {
    let raw = match read_urandom(16) {
        Ok(b) => b,
        Err(e) => return ByteBuf::error(-1, &e.to_string()),
    };
    let input: Vec<u64> = raw.into_iter().map(|b| b as u64).collect();
    let out = crypto_ext_mod::uuid_set_version_variant(&input, 4);
    u64_vec_to_bytebuf(out)
}

#[no_mangle]
pub extern "C" fn py_uuid5_bytes(
    ns16: *const u8,
    name: *const u8,
    name_len: usize,
) -> ByteBuf {
    if ns16.is_null() {
        return ByteBuf::error(-1, "null namespace uuid bytes");
    }
    let ns_slice = unsafe { std::slice::from_raw_parts(ns16, 16) };
    let mut h = PySha1::new();
    h.update(ns_slice);
    if !name.is_null() && name_len > 0 {
        h.update(unsafe { std::slice::from_raw_parts(name, name_len) });
    }
    let digest = h.finalize_bytes();
    let first16: Vec<u64> = digest[..16].iter().map(|&b| b as u64).collect();
    let out = crypto_ext_mod::uuid_set_version_variant(&first16, 5);
    u64_vec_to_bytebuf(out)
}
