use std::os::raw::c_int;

use crate::ffi::common::{slice_to_str, ByteBuf};
use crate::gen::{csv_mod, json_mod};

// ──────────────────────────────────────────────────────────────────────────
// Wire format constants for JSON <-> Python bridge
// ──────────────────────────────────────────────────────────────────────────
const WIRE_NULL: u8 = 0x00;
const WIRE_FALSE: u8 = 0x01;
const WIRE_TRUE: u8 = 0x02;
const WIRE_INT: u8 = 0x03;
const WIRE_FLOAT: u8 = 0x04;
const WIRE_STR: u8 = 0x05;
const WIRE_ARRAY: u8 = 0x06;
const WIRE_OBJECT: u8 = 0x07;
const WIRE_CONST: u8 = 0x08; // 0 = NaN, 1 = Infinity, 2 = -Infinity

const MAX_JSON_DEPTH: usize = 512;

// ──────────────────────────────────────────────────────────────────────────
// Helpers for WTF-8 / UTF-8 encoding (preserves lone surrogates for Python)
// ──────────────────────────────────────────────────────────────────────────
fn push_wtf8(out: &mut Vec<u8>, cp: u32) {
    if cp < 0x80 {
        out.push(cp as u8);
    } else if cp < 0x800 {
        out.push((0xC0 | (cp >> 6)) as u8);
        out.push((0x80 | (cp & 0x3F)) as u8);
    } else if cp < 0x10000 {
        out.push((0xE0 | (cp >> 12)) as u8);
        out.push((0x80 | ((cp >> 6) & 0x3F)) as u8);
        out.push((0x80 | (cp & 0x3F)) as u8);
    } else {
        out.push((0xF0 | (cp >> 18)) as u8);
        out.push((0x80 | ((cp >> 12) & 0x3F)) as u8);
        out.push((0x80 | ((cp >> 6) & 0x3F)) as u8);
        out.push((0x80 | (cp & 0x3F)) as u8);
    }
}

/// Decode next WTF-8 scalar value (supports lone surrogates 0xD800..=0xDFFF).
fn next_wtf8(bytes: &[u8], pos: &mut usize) -> Option<u32> {
    if *pos >= bytes.len() {
        return None;
    }
    let b0 = bytes[*pos];
    if b0 < 0x80 {
        *pos += 1;
        return Some(b0 as u32);
    } else if b0 & 0xE0 == 0xC0 && *pos + 1 < bytes.len() {
        let b1 = bytes[*pos + 1];
        *pos += 2;
        return Some((((b0 & 0x1F) as u32) << 6) | ((b1 & 0x3F) as u32));
    } else if b0 & 0xF0 == 0xE0 && *pos + 2 < bytes.len() {
        let b1 = bytes[*pos + 1];
        let b2 = bytes[*pos + 2];
        *pos += 3;
        return Some(
            (((b0 & 0x0F) as u32) << 12) | (((b1 & 0x3F) as u32) << 6) | ((b2 & 0x3F) as u32),
        );
    } else if b0 & 0xF8 == 0xF0 && *pos + 3 < bytes.len() {
        let b1 = bytes[*pos + 1];
        let b2 = bytes[*pos + 2];
        let b3 = bytes[*pos + 3];
        *pos += 4;
        return Some(
            (((b0 & 0x07) as u32) << 18)
                | (((b1 & 0x3F) as u32) << 12)
                | (((b2 & 0x3F) as u32) << 6)
                | ((b3 & 0x3F) as u32),
        );
    }
    *pos += 1;
    Some(0xFFFD)
}

fn push_u32_le(out: &mut Vec<u8>, v: u32) {
    out.extend_from_slice(&v.to_le_bytes());
}

fn read_u32_le(data: &[u8], pos: &mut usize) -> Result<u32, &'static str> {
    if *pos + 4 > data.len() {
        return Err("truncated wire buffer");
    }
    let v = u32::from_le_bytes([data[*pos], data[*pos + 1], data[*pos + 2], data[*pos + 3]]);
    *pos += 4;
    Ok(v)
}

fn push_hex4_lower(out: &mut Vec<u8>, v: u16) {
    out.push(json_mod::to_hex_byte(((v >> 12) & 0xF) as i64) as u8);
    out.push(json_mod::to_hex_byte(((v >> 8) & 0xF) as i64) as u8);
    out.push(json_mod::to_hex_byte(((v >> 4) & 0xF) as i64) as u8);
    out.push(json_mod::to_hex_byte((v & 0xF) as i64) as u8);
}

// ──────────────────────────────────────────────────────────────────────────
// JSON FFI backed by transpiled Static Python `json_mod`
// ──────────────────────────────────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_json_escape_str(ptr: *const u8, len: usize) -> ByteBuf {
    let slice = if ptr.is_null() || len == 0 {
        &[][..]
    } else {
        unsafe { std::slice::from_raw_parts(ptr, len) }
    };
    let input: Vec<i64> = slice.iter().map(|&b| b as i64).collect();
    let escaped = json_mod::escape_json_bytes(&input);
    let out: Vec<u8> = escaped.into_iter().map(|b| (b & 0xFF) as u8).collect();
    ByteBuf::from_vec(out)
}

#[no_mangle]
pub extern "C" fn py_json_unescape_str(ptr: *const u8, len: usize) -> ByteBuf {
    let slice = if ptr.is_null() || len == 0 {
        &[][..]
    } else {
        unsafe { std::slice::from_raw_parts(ptr, len) }
    };
    let input: Vec<i64> = slice.iter().map(|&b| b as i64).collect();
    let unescaped = json_mod::unescape_json_bytes(&input);
    let out: Vec<u8> = unescaped.into_iter().map(|b| (b & 0xFF) as u8).collect();
    ByteBuf::from_vec(out)
}

#[no_mangle]
pub extern "C" fn py_json_validate(ptr: *const u8, len: usize) -> bool {
    let slice = if ptr.is_null() || len == 0 {
        &[][..]
    } else {
        unsafe { std::slice::from_raw_parts(ptr, len) }
    };
    let input: Vec<i64> = slice.iter().map(|&b| b as i64).collect();
    json_mod::json_validate(&input)
}

struct JsonParser<'a> {
    bytes: &'a [u8],
    pos: usize,
    out: Vec<u8>,
}

struct JsonErr {
    pos: usize,
    msg: &'static str,
}

impl<'a> JsonParser<'a> {
    fn new(bytes: &'a [u8]) -> Self {
        Self {
            bytes,
            pos: 0,
            out: Vec::with_capacity(bytes.len() + 16),
        }
    }

    fn skip_ws(&mut self) {
        while self.pos < self.bytes.len() && json_mod::is_json_ws(self.bytes[self.pos] as i64) {
            self.pos += 1;
        }
    }

    fn parse_hex4(&self, p: usize) -> Result<u16, JsonErr> {
        if p + 4 > self.bytes.len() {
            return Err(JsonErr {
                pos: p.saturating_sub(2),
                msg: "Invalid \\uXXXX escape",
            });
        }
        let d0 = json_mod::hex_digit_val(self.bytes[p] as i64);
        let d1 = json_mod::hex_digit_val(self.bytes[p + 1] as i64);
        let d2 = json_mod::hex_digit_val(self.bytes[p + 2] as i64);
        let d3 = json_mod::hex_digit_val(self.bytes[p + 3] as i64);
        if d0 < 0 || d1 < 0 || d2 < 0 || d3 < 0 {
            return Err(JsonErr {
                pos: p.saturating_sub(2),
                msg: "Invalid \\uXXXX escape",
            });
        }
        Ok(((d0 << 12) | (d1 << 8) | (d2 << 4) | d3) as u16)
    }

    fn parse_string_bytes(&mut self) -> Result<Vec<u8>, JsonErr> {
        let start = self.pos;
        if self.pos >= self.bytes.len() || self.bytes[self.pos] != b'"' {
            return Err(JsonErr {
                pos: self.pos,
                msg: "Expecting property name enclosed in double quotes",
            });
        }
        self.pos += 1;
        let mut s: Vec<u8> = Vec::new();
        while self.pos < self.bytes.len() {
            let b = self.bytes[self.pos];
            if b == b'"' {
                self.pos += 1;
                return Ok(s);
            }
            if b < 0x20 {
                return Err(JsonErr {
                    pos: self.pos,
                    msg: "Invalid control character at",
                });
            }
            if b == b'\\' {
                let esc_pos = self.pos;
                if self.pos + 1 >= self.bytes.len() {
                    return Err(JsonErr {
                        pos: start,
                        msg: "Unterminated string starting at",
                    });
                }
                let nxt = self.bytes[self.pos + 1];
                match nxt {
                    b'"' | b'\\' | b'/' => {
                        s.push(nxt);
                        self.pos += 2;
                    }
                    b'b' => {
                        s.push(0x08);
                        self.pos += 2;
                    }
                    b'f' => {
                        s.push(0x0C);
                        self.pos += 2;
                    }
                    b'n' => {
                        s.push(b'\n');
                        self.pos += 2;
                    }
                    b'r' => {
                        s.push(b'\r');
                        self.pos += 2;
                    }
                    b't' => {
                        s.push(b'\t');
                        self.pos += 2;
                    }
                    b'u' => {
                        let cp = self.parse_hex4(self.pos + 2)?;
                        self.pos += 6;
                        if (0xD800..=0xDBFF).contains(&cp)
                            && self.pos + 6 <= self.bytes.len()
                            && self.bytes[self.pos] == b'\\'
                            && self.bytes[self.pos + 1] == b'u'
                        {
                            if let Ok(low) = self.parse_hex4(self.pos + 2) {
                                if (0xDC00..=0xDFFF).contains(&low) {
                                    let full = 0x10000u32
                                        + (((cp - 0xD800) as u32) << 10)
                                        + ((low - 0xDC00) as u32);
                                    push_wtf8(&mut s, full);
                                    self.pos += 6;
                                    continue;
                                }
                            }
                        }
                        push_wtf8(&mut s, cp as u32);
                    }
                    _ => {
                        return Err(JsonErr {
                            pos: esc_pos,
                            msg: "Invalid \\escape",
                        });
                    }
                }
            } else {
                s.push(b);
                self.pos += 1;
            }
        }
        Err(JsonErr {
            pos: start,
            msg: "Unterminated string starting at",
        })
    }

    fn parse_number(&mut self) -> Result<(), JsonErr> {
        let start = self.pos;
        let mut p = self.pos;
        let n = self.bytes.len();
        let mut is_float = false;
        if p < n && self.bytes[p] == b'-' {
            p += 1;
        }
        if p >= n {
            return Err(JsonErr {
                pos: start,
                msg: "Expecting value",
            });
        }
        if self.bytes[p] == b'0' {
            p += 1;
        } else if self.bytes[p].is_ascii_digit() {
            while p < n && self.bytes[p].is_ascii_digit() {
                p += 1;
            }
        } else {
            return Err(JsonErr {
                pos: start,
                msg: "Expecting value",
            });
        }
        if p < n && self.bytes[p] == b'.' {
            is_float = true;
            p += 1;
            if p >= n || !self.bytes[p].is_ascii_digit() {
                return Err(JsonErr {
                    pos: start,
                    msg: "Expecting value",
                });
            }
            while p < n && self.bytes[p].is_ascii_digit() {
                p += 1;
            }
        }
        if p < n && (self.bytes[p] == b'e' || self.bytes[p] == b'E') {
            is_float = true;
            p += 1;
            if p < n && (self.bytes[p] == b'+' || self.bytes[p] == b'-') {
                p += 1;
            }
            if p >= n || !self.bytes[p].is_ascii_digit() {
                return Err(JsonErr {
                    pos: start,
                    msg: "Expecting value",
                });
            }
            while p < n && self.bytes[p].is_ascii_digit() {
                p += 1;
            }
        }
        // Validate exact RFC 8259 grammar via Lean-verified `json_mod::validate_json_number`
        let slice_i64: Vec<i64> = self.bytes[start..p].iter().map(|&b| b as i64).collect();
        if json_mod::validate_json_number(&slice_i64, 0) != (slice_i64.len() as i32) {
            return Err(JsonErr {
                pos: start,
                msg: "Expecting value",
            });
        }
        let num_bytes = &self.bytes[start..p];
        self.out.push(if is_float { WIRE_FLOAT } else { WIRE_INT });
        push_u32_le(&mut self.out, num_bytes.len() as u32);
        self.out.extend_from_slice(num_bytes);
        self.pos = p;
        Ok(())
    }

    fn parse_value(&mut self, depth: usize) -> Result<(), JsonErr> {
        if depth > MAX_JSON_DEPTH {
            return Err(JsonErr {
                pos: self.pos,
                msg: "Maximum recursion depth exceeded",
            });
        }
        self.skip_ws();
        if self.pos >= self.bytes.len() {
            return Err(JsonErr {
                pos: self.pos,
                msg: "Expecting value",
            });
        }
        let b = self.bytes[self.pos];
        match b {
            b'"' => {
                let s = self.parse_string_bytes()?;
                self.out.push(WIRE_STR);
                push_u32_le(&mut self.out, s.len() as u32);
                self.out.extend_from_slice(&s);
                Ok(())
            }
            b'{' => self.parse_object(depth + 1),
            b'[' => self.parse_array(depth + 1),
            b't' => {
                if self.bytes[self.pos..].starts_with(b"true") {
                    self.pos += 4;
                    self.out.push(WIRE_TRUE);
                    Ok(())
                } else {
                    Err(JsonErr {
                        pos: self.pos,
                        msg: "Expecting value",
                    })
                }
            }
            b'f' => {
                if self.bytes[self.pos..].starts_with(b"false") {
                    self.pos += 5;
                    self.out.push(WIRE_FALSE);
                    Ok(())
                } else {
                    Err(JsonErr {
                        pos: self.pos,
                        msg: "Expecting value",
                    })
                }
            }
            b'n' => {
                if self.bytes[self.pos..].starts_with(b"null") {
                    self.pos += 4;
                    self.out.push(WIRE_NULL);
                    Ok(())
                } else {
                    Err(JsonErr {
                        pos: self.pos,
                        msg: "Expecting value",
                    })
                }
            }
            b'N' => {
                if self.bytes[self.pos..].starts_with(b"NaN") {
                    self.pos += 3;
                    self.out.push(WIRE_CONST);
                    self.out.push(0);
                    Ok(())
                } else {
                    Err(JsonErr {
                        pos: self.pos,
                        msg: "Expecting value",
                    })
                }
            }
            b'I' => {
                if self.bytes[self.pos..].starts_with(b"Infinity") {
                    self.pos += 8;
                    self.out.push(WIRE_CONST);
                    self.out.push(1);
                    Ok(())
                } else {
                    Err(JsonErr {
                        pos: self.pos,
                        msg: "Expecting value",
                    })
                }
            }
            b'-' => {
                if self.bytes[self.pos..].starts_with(b"-Infinity") {
                    self.pos += 9;
                    self.out.push(WIRE_CONST);
                    self.out.push(2);
                    Ok(())
                } else {
                    self.parse_number()
                }
            }
            b'0'..=b'9' => self.parse_number(),
            _ => Err(JsonErr {
                pos: self.pos,
                msg: "Expecting value",
            }),
        }
    }

    fn parse_array(&mut self, depth: usize) -> Result<(), JsonErr> {
        self.pos += 1; // skip '['
        self.out.push(WIRE_ARRAY);
        let count_pos = self.out.len();
        push_u32_le(&mut self.out, 0);
        let mut count: u32 = 0;

        self.skip_ws();
        if self.pos < self.bytes.len() && self.bytes[self.pos] == b']' {
            self.pos += 1;
            return Ok(());
        }
        loop {
            self.parse_value(depth)?;
            count += 1;
            self.skip_ws();
            if self.pos >= self.bytes.len() {
                return Err(JsonErr {
                    pos: self.pos,
                    msg: "Expecting ',' delimiter",
                });
            }
            let b = self.bytes[self.pos];
            if b == b']' {
                self.pos += 1;
                break;
            } else if b == b',' {
                self.pos += 1;
                self.skip_ws();
                if self.pos >= self.bytes.len() {
                    return Err(JsonErr {
                        pos: self.pos,
                        msg: "Expecting value",
                    });
                }
                if self.bytes[self.pos] == b']' {
                    return Err(JsonErr {
                        pos: self.pos,
                        msg: "Expecting value",
                    });
                }
            } else {
                return Err(JsonErr {
                    pos: self.pos,
                    msg: "Expecting ',' delimiter",
                });
            }
        }
        self.out[count_pos..count_pos + 4].copy_from_slice(&count.to_le_bytes());
        Ok(())
    }

    fn parse_object(&mut self, depth: usize) -> Result<(), JsonErr> {
        self.pos += 1; // skip '{'
        self.out.push(WIRE_OBJECT);
        let count_pos = self.out.len();
        push_u32_le(&mut self.out, 0);
        let mut count: u32 = 0;

        self.skip_ws();
        if self.pos < self.bytes.len() && self.bytes[self.pos] == b'}' {
            self.pos += 1;
            return Ok(());
        }
        loop {
            self.skip_ws();
            if self.pos >= self.bytes.len() || self.bytes[self.pos] != b'"' {
                return Err(JsonErr {
                    pos: self.pos,
                    msg: "Expecting property name enclosed in double quotes",
                });
            }
            let key = self.parse_string_bytes()?;
            push_u32_le(&mut self.out, key.len() as u32);
            self.out.extend_from_slice(&key);

            self.skip_ws();
            if self.pos >= self.bytes.len() || self.bytes[self.pos] != b':' {
                return Err(JsonErr {
                    pos: self.pos,
                    msg: "Expecting ':' delimiter",
                });
            }
            self.pos += 1;
            self.parse_value(depth)?;
            count += 1;

            self.skip_ws();
            if self.pos >= self.bytes.len() {
                return Err(JsonErr {
                    pos: self.pos,
                    msg: "Expecting ',' delimiter",
                });
            }
            let b = self.bytes[self.pos];
            if b == b'}' {
                self.pos += 1;
                break;
            } else if b == b',' {
                self.pos += 1;
            } else {
                return Err(JsonErr {
                    pos: self.pos,
                    msg: "Expecting ',' delimiter",
                });
            }
        }
        self.out[count_pos..count_pos + 4].copy_from_slice(&count.to_le_bytes());
        Ok(())
    }
}

#[no_mangle]
pub extern "C" fn py_json_parse_to_wire(ptr: *const u8, len: usize) -> ByteBuf {
    let slice = if ptr.is_null() || len == 0 {
        &[][..]
    } else {
        unsafe { std::slice::from_raw_parts(ptr, len) }
    };
    let mut parser = JsonParser::new(slice);
    if let Err(e) = parser.parse_value(0) {
        let msg = format!("{}|{}", e.pos, e.msg);
        return ByteBuf::error(1, &msg);
    }
    parser.skip_ws();
    if parser.pos != slice.len() {
        let msg = format!("{}|Extra data", parser.pos);
        return ByteBuf::error(1, &msg);
    }
    ByteBuf::from_vec(parser.out)
}

struct JsonFormatter<'a> {
    wire: &'a [u8],
    pos: usize,
    out: Vec<u8>,
    ensure_ascii: bool,
    allow_nan: bool,
    sort_keys: bool,
    indent: Option<&'a [u8]>,
    item_sep: &'a [u8],
    key_sep: &'a [u8],
}

impl<'a> JsonFormatter<'a> {
    fn write_newline_indent(&mut self, level: usize) {
        if let Some(ind) = self.indent {
            self.out.push(b'\n');
            for _ in 0..level {
                self.out.extend_from_slice(ind);
            }
        }
    }

    fn write_escaped_str(&mut self, raw: &[u8]) {
        self.out.push(b'"');
        if !self.ensure_ascii {
            // Escape quotes, backslashes, and control chars via verified `json_mod::escape_json_bytes`
            let needs_esc = raw.iter().any(|&b| b == b'"' || b == b'\\' || b < 0x20);
            if needs_esc {
                let input: Vec<i64> = raw.iter().map(|&b| b as i64).collect();
                let esc = json_mod::escape_json_bytes(&input);
                for v in esc {
                    self.out.push((v & 0xFF) as u8);
                }
            } else {
                self.out.extend_from_slice(raw);
            }
        } else {
            let mut p = 0usize;
            while let Some(cp) = next_wtf8(raw, &mut p) {
                match cp {
                    0x22 => self.out.extend_from_slice(b"\\\""),
                    0x5C => self.out.extend_from_slice(b"\\\\"),
                    0x08 => self.out.extend_from_slice(b"\\b"),
                    0x0C => self.out.extend_from_slice(b"\\f"),
                    0x0A => self.out.extend_from_slice(b"\\n"),
                    0x0D => self.out.extend_from_slice(b"\\r"),
                    0x09 => self.out.extend_from_slice(b"\\t"),
                    0x00..=0x1F => {
                        self.out.extend_from_slice(b"\\u");
                        push_hex4_lower(&mut self.out, cp as u16);
                    }
                    0x20..=0x7F => self.out.push(cp as u8),
                    0x80..=0xFFFF => {
                        self.out.extend_from_slice(b"\\u");
                        push_hex4_lower(&mut self.out, cp as u16);
                    }
                    _ => {
                        let v = cp - 0x10000;
                        let hi = 0xD800 + ((v >> 10) as u16);
                        let lo = 0xDC00 + ((v & 0x3FF) as u16);
                        self.out.extend_from_slice(b"\\u");
                        push_hex4_lower(&mut self.out, hi);
                        self.out.extend_from_slice(b"\\u");
                        push_hex4_lower(&mut self.out, lo);
                    }
                }
            }
        }
        self.out.push(b'"');
    }

    fn format_value(&mut self, level: usize) -> Result<(), &'static str> {
        if self.pos >= self.wire.len() {
            return Err("truncated wire buffer");
        }
        let tag = self.wire[self.pos];
        self.pos += 1;
        match tag {
            WIRE_NULL => {
                self.out.extend_from_slice(b"null");
                Ok(())
            }
            WIRE_FALSE => {
                self.out.extend_from_slice(b"false");
                Ok(())
            }
            WIRE_TRUE => {
                self.out.extend_from_slice(b"true");
                Ok(())
            }
            WIRE_INT | WIRE_FLOAT => {
                let n = read_u32_le(self.wire, &mut self.pos)? as usize;
                if self.pos + n > self.wire.len() {
                    return Err("truncated wire number");
                }
                self.out.extend_from_slice(&self.wire[self.pos..self.pos + n]);
                self.pos += n;
                Ok(())
            }
            WIRE_STR => {
                let n = read_u32_le(self.wire, &mut self.pos)? as usize;
                if self.pos + n > self.wire.len() {
                    return Err("truncated wire string");
                }
                let raw = &self.wire[self.pos..self.pos + n];
                self.pos += n;
                self.write_escaped_str(raw);
                Ok(())
            }
            WIRE_CONST => {
                if self.pos >= self.wire.len() {
                    return Err("truncated wire constant");
                }
                let kind = self.wire[self.pos];
                self.pos += 1;
                if !self.allow_nan {
                    return Err("Out of range float values are not JSON compliant");
                }
                match kind {
                    0 => self.out.extend_from_slice(b"NaN"),
                    1 => self.out.extend_from_slice(b"Infinity"),
                    2 => self.out.extend_from_slice(b"-Infinity"),
                    _ => return Err("unknown wire constant"),
                }
                Ok(())
            }
            WIRE_ARRAY => {
                let count = read_u32_le(self.wire, &mut self.pos)? as usize;
                if count == 0 {
                    self.out.extend_from_slice(b"[]");
                    return Ok(());
                }
                self.out.push(b'[');
                let next_level = level + 1;
                if self.indent.is_some() {
                    self.write_newline_indent(next_level);
                }
                for i in 0..count {
                    if i > 0 {
                        self.out.extend_from_slice(self.item_sep);
                        if self.indent.is_some() {
                            self.write_newline_indent(next_level);
                        }
                    }
                    self.format_value(next_level)?;
                }
                if self.indent.is_some() {
                    self.write_newline_indent(level);
                }
                self.out.push(b']');
                Ok(())
            }
            WIRE_OBJECT => {
                let count = read_u32_le(self.wire, &mut self.pos)? as usize;
                if count == 0 {
                    self.out.extend_from_slice(b"{}");
                    return Ok(());
                }
                self.out.push(b'{');
                let next_level = level + 1;
                if self.sort_keys {
                    // Record (key_slice, val_start_pos), format after skipping
                    let mut entries: Vec<(&'a [u8], usize)> = Vec::with_capacity(count);
                    for _ in 0..count {
                        let klen = read_u32_le(self.wire, &mut self.pos)? as usize;
                        if self.pos + klen > self.wire.len() {
                            return Err("truncated wire object key");
                        }
                        let key = &self.wire[self.pos..self.pos + klen];
                        self.pos += klen;
                        let val_start = self.pos;
                        self.skip_value()?;
                        entries.push((key, val_start));
                    }
                    let end_pos = self.pos;
                    entries.sort_by(|a, b| a.0.cmp(b.0));
                    if self.indent.is_some() {
                        self.write_newline_indent(next_level);
                    }
                    for (i, (key, val_start)) in entries.iter().enumerate() {
                        if i > 0 {
                            self.out.extend_from_slice(self.item_sep);
                            if self.indent.is_some() {
                                self.write_newline_indent(next_level);
                            }
                        }
                        self.write_escaped_str(key);
                        self.out.extend_from_slice(self.key_sep);
                        self.pos = *val_start;
                        self.format_value(next_level)?;
                    }
                    self.pos = end_pos;
                } else {
                    if self.indent.is_some() {
                        self.write_newline_indent(next_level);
                    }
                    for i in 0..count {
                        if i > 0 {
                            self.out.extend_from_slice(self.item_sep);
                            if self.indent.is_some() {
                                self.write_newline_indent(next_level);
                            }
                        }
                        let klen = read_u32_le(self.wire, &mut self.pos)? as usize;
                        if self.pos + klen > self.wire.len() {
                            return Err("truncated wire object key");
                        }
                        let key = &self.wire[self.pos..self.pos + klen];
                        self.pos += klen;
                        self.write_escaped_str(key);
                        self.out.extend_from_slice(self.key_sep);
                        self.format_value(next_level)?;
                    }
                }
                if self.indent.is_some() {
                    self.write_newline_indent(level);
                }
                self.out.push(b'}');
                Ok(())
            }
            _ => Err("unknown wire tag"),
        }
    }

    fn skip_value(&mut self) -> Result<(), &'static str> {
        if self.pos >= self.wire.len() {
            return Err("truncated wire buffer");
        }
        let tag = self.wire[self.pos];
        self.pos += 1;
        match tag {
            WIRE_NULL | WIRE_FALSE | WIRE_TRUE => Ok(()),
            WIRE_CONST => {
                self.pos += 1;
                Ok(())
            }
            WIRE_INT | WIRE_FLOAT | WIRE_STR => {
                let n = read_u32_le(self.wire, &mut self.pos)? as usize;
                if self.pos + n > self.wire.len() {
                    return Err("truncated wire bytes");
                }
                self.pos += n;
                Ok(())
            }
            WIRE_ARRAY => {
                let count = read_u32_le(self.wire, &mut self.pos)? as usize;
                for _ in 0..count {
                    self.skip_value()?;
                }
                Ok(())
            }
            WIRE_OBJECT => {
                let count = read_u32_le(self.wire, &mut self.pos)? as usize;
                for _ in 0..count {
                    let klen = read_u32_le(self.wire, &mut self.pos)? as usize;
                    if self.pos + klen > self.wire.len() {
                        return Err("truncated wire key");
                    }
                    self.pos += klen;
                    self.skip_value()?;
                }
                Ok(())
            }
            _ => Err("unknown wire tag"),
        }
    }
}

#[no_mangle]
pub extern "C" fn py_json_format_from_wire(
    wire_ptr: *const u8,
    wire_len: usize,
    ensure_ascii: bool,
    allow_nan: bool,
    sort_keys: bool,
    has_indent: bool,
    indent_ptr: *const u8,
    indent_len: usize,
    item_sep_ptr: *const u8,
    item_sep_len: usize,
    key_sep_ptr: *const u8,
    key_sep_len: usize,
) -> ByteBuf {
    let wire = if wire_ptr.is_null() || wire_len == 0 {
        return ByteBuf::error(1, "empty wire buffer");
    } else {
        unsafe { std::slice::from_raw_parts(wire_ptr, wire_len) }
    };
    let indent = if has_indent {
        if indent_ptr.is_null() || indent_len == 0 {
            Some(&[][..])
        } else {
            Some(unsafe { std::slice::from_raw_parts(indent_ptr, indent_len) })
        }
    } else {
        None
    };
    let item_sep = if item_sep_ptr.is_null() || item_sep_len == 0 {
        b", " as &[u8]
    } else {
        unsafe { std::slice::from_raw_parts(item_sep_ptr, item_sep_len) }
    };
    let key_sep = if key_sep_ptr.is_null() || key_sep_len == 0 {
        b": " as &[u8]
    } else {
        unsafe { std::slice::from_raw_parts(key_sep_ptr, key_sep_len) }
    };

    let mut fmt = JsonFormatter {
        wire,
        pos: 0,
        out: Vec::with_capacity(wire.len() * 2),
        ensure_ascii,
        allow_nan,
        sort_keys,
        indent,
        item_sep,
        key_sep,
    };
    if let Err(msg) = fmt.format_value(0) {
        return ByteBuf::error(1, msg);
    }
    ByteBuf::from_vec(fmt.out)
}

// ──────────────────────────────────────────────────────────────────────────
// CSV FFI backed by transpiled Static Python `csv_mod`
// ──────────────────────────────────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_csv_parse_row(
    line_ptr: *const u8,
    line_len: usize,
    delim: i64,
    quote: i64,
    escape: i64,
    doublequote: bool,
    skipinitialspace: bool,
    quoting: i64,
    strict: bool,
    field_limit: i64,
) -> ByteBuf {
    let line = match unsafe { slice_to_str(line_ptr, line_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(9, "invalid UTF-8 in CSV row"),
    };
    let codes: Vec<i64> = line.chars().map(|c| c as i64).collect();
    let res = csv_mod::csv_parse_row(
        &codes,
        delim,
        quote,
        escape,
        doublequote,
        skipinitialspace,
        quoting,
        strict,
        field_limit,
    );
    if res.is_empty() {
        return ByteBuf::error(9, "internal CSV parser error");
    }
    let err_code = res[0];
    if err_code != 0 {
        let detail = if err_code == 3 && res.len() > 1 {
            char::from_u32(res[1] as u32)
                .map(|c| c.to_string())
                .unwrap_or_default()
        } else {
            String::new()
        };
        return ByteBuf::error(err_code as c_int, &detail);
    }

    // Encode fields as length-prefixed UTF-8: [u32 LE len][utf8_bytes]...
    let mut out: Vec<u8> = Vec::with_capacity(line_len + 16);
    let mut idx = 1usize;
    let mut field_str = String::new();
    while idx < res.len() {
        let flen = res[idx] as usize;
        idx += 1;
        field_str.clear();
        let end = (idx + flen).min(res.len());
        while idx < end {
            if let Some(ch) = char::from_u32(res[idx] as u32) {
                field_str.push(ch);
            }
            idx += 1;
        }
        let fb = field_str.as_bytes();
        push_u32_le(&mut out, fb.len() as u32);
        out.extend_from_slice(fb);
    }
    ByteBuf::from_vec(out)
}

#[no_mangle]
pub extern "C" fn py_csv_needs_quote(
    field_ptr: *const u8,
    field_len: usize,
    delim: i64,
    quote: i64,
    term_ptr: *const u8,
    term_len: usize,
) -> bool {
    let field = match unsafe { slice_to_str(field_ptr, field_len) } {
        Ok(s) => s,
        Err(_) => return false,
    };
    let term = match unsafe { slice_to_str(term_ptr, term_len) } {
        Ok(s) => s,
        Err(_) => return false,
    };
    let f_codes: Vec<i64> = field.chars().map(|c| c as i64).collect();
    let t_codes: Vec<i64> = term.chars().map(|c| c as i64).collect();
    csv_mod::csv_needs_quote(&f_codes, delim, quote, &t_codes)
}

#[no_mangle]
pub extern "C" fn py_csv_format_field(
    field_ptr: *const u8,
    field_len: usize,
    delim: i64,
    quote: i64,
    escape: i64,
    doublequote: bool,
    quoting: i64,
    is_numeric: bool,
    term_ptr: *const u8,
    term_len: usize,
) -> ByteBuf {
    let field = match unsafe { slice_to_str(field_ptr, field_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(1, "invalid UTF-8"),
    };
    let term = match unsafe { slice_to_str(term_ptr, term_len) } {
        Ok(s) => s,
        Err(_) => return ByteBuf::error(1, "invalid UTF-8"),
    };
    let f_codes: Vec<i64> = field.chars().map(|c| c as i64).collect();
    let t_codes: Vec<i64> = term.chars().map(|c| c as i64).collect();
    let has_quote = quote >= 0;
    let has_escape = escape >= 0;
    let quote_ch = if has_quote {
        char::from_u32(quote as u32)
    } else {
        None
    };
    let escape_ch = if has_escape {
        char::from_u32(escape as u32)
    } else {
        None
    };
    let delim_ch = char::from_u32(delim as u32).unwrap_or(',');

    // QUOTE_NONE = 3
    if quoting == 3 {
        if let Some(esc) = escape_ch {
            let mut out = String::with_capacity(field.len() + 4);
            for ch in field.chars() {
                if ch == esc || ch == delim_ch || Some(ch) == quote_ch {
                    out.push(esc);
                }
                out.push(ch);
            }
            return ByteBuf::from_string(out);
        } else {
            if csv_mod::csv_needs_quote(&f_codes, delim, quote, &t_codes) {
                return ByteBuf::error(
                    2,
                    "delimiter or quotechar found in field, but escapechar is not set for QUOTE_NONE",
                );
            }
            return ByteBuf::from_string(field.to_string());
        }
    }

    let mut needs_quoting = false;
    match quoting {
        // QUOTE_ALL = 1
        1 => {
            if quote_ch.is_none() {
                return ByteBuf::error(3, "quotechar must be set for QUOTE_ALL");
            }
            needs_quoting = true;
        }
        // QUOTE_MINIMAL = 0
        0 => {
            if has_quote && csv_mod::csv_needs_quote(&f_codes, delim, quote, &t_codes) {
                needs_quoting = true;
            }
        }
        // QUOTE_NONNUMERIC = 2
        2 => {
            if quote_ch.is_none() {
                return ByteBuf::error(3, "quotechar must be set for QUOTE_NONNUMERIC");
            }
            if !is_numeric || csv_mod::csv_needs_quote(&f_codes, delim, quote, &t_codes) {
                needs_quoting = true;
            }
        }
        _ => {}
    }

    if needs_quoting {
        let qc = quote_ch.unwrap();
        let mut out = String::with_capacity(field.len() + 4);
        out.push(qc);
        if doublequote {
            for ch in field.chars() {
                if ch == qc {
                    out.push(qc);
                }
                out.push(ch);
            }
        } else if let Some(esc) = escape_ch {
            for ch in field.chars() {
                if ch == esc || ch == qc {
                    out.push(esc);
                }
                out.push(ch);
            }
        } else {
            if field.contains(qc) {
                return ByteBuf::error(
                    4,
                    "quotechar found in field, but no escape mechanism (doublequote=False, escapechar=None)",
                );
            }
            out.push_str(field);
        }
        out.push(qc);
        ByteBuf::from_string(out)
    } else {
        ByteBuf::from_string(field.to_string())
    }
}
