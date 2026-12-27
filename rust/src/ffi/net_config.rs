use crate::ffi::common::ByteBuf;
use crate::gen::{config_mod, net_parse_mod};

fn slice_to_u64_vec(ptr: *const u8, len: usize) -> Vec<u64> {
    if ptr.is_null() || len == 0 {
        return Vec::new();
    }
    unsafe { std::slice::from_raw_parts(ptr, len) }
        .iter()
        .map(|&b| b as u64)
        .collect()
}

fn u64_vec_to_bytebuf(v: Vec<u64>) -> ByteBuf {
    let bytes: Vec<u8> = v.into_iter().map(|b| (b & 0xFF) as u8).collect();
    ByteBuf::from_vec(bytes)
}

// ──────────────────────────────────────────────────────────────────────────
// RFC 3986 Percent-Encoding FFI (`net_parse_mod`)
// ──────────────────────────────────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_url_quote(
    data: *const u8,
    len: usize,
    safe: *const u8,
    safe_len: usize,
) -> ByteBuf {
    let input = slice_to_u64_vec(data, len);
    let safe_vec = slice_to_u64_vec(safe, safe_len);
    let out = net_parse_mod::url_quote_bytes(&input, &safe_vec);
    u64_vec_to_bytebuf(out)
}

#[no_mangle]
pub extern "C" fn py_url_unquote(data: *const u8, len: usize) -> ByteBuf {
    let input = slice_to_u64_vec(data, len);
    let out = net_parse_mod::url_unquote_bytes(&input);
    u64_vec_to_bytebuf(out)
}

// ──────────────────────────────────────────────────────────────────────────
// IPv4 / CIDR FFI (`net_parse_mod`)
// ──────────────────────────────────────────────────────────────────────────

/// Parse ASCII dotted-quad IPv4 bytes; returns 0..=0xFFFFFFFF or -1 on invalid input.
#[no_mangle]
pub extern "C" fn py_ipv4_parse(data: *const u8, len: usize) -> i64 {
    let input = slice_to_u64_vec(data, len);
    let val = net_parse_mod::ipv4_parse_u32(&input);
    if val > 0xFFFF_FFFF {
        -1
    } else {
        val as i64
    }
}

#[no_mangle]
pub extern "C" fn py_ipv4_format(addr: u32) -> ByteBuf {
    let out = net_parse_mod::ipv4_format_bytes(addr as u64);
    u64_vec_to_bytebuf(out)
}

#[no_mangle]
pub extern "C" fn py_ipv4_prefix_mask(plen: u32) -> u32 {
    net_parse_mod::ipv4_prefix_mask(plen as u64) as u32
}

#[no_mangle]
pub extern "C" fn py_ipv4_hostmask(plen: u32) -> u32 {
    net_parse_mod::ipv4_hostmask(plen as u64) as u32
}

#[no_mangle]
pub extern "C" fn py_ipv4_in_network(addr: u32, net_addr: u32, plen: u32) -> bool {
    net_parse_mod::ipv4_in_network(addr as u64, net_addr as u64, plen as u64)
}

#[no_mangle]
pub extern "C" fn py_ipv4_is_private(addr: u32) -> bool {
    net_parse_mod::ipv4_is_private(addr as u64)
}

#[no_mangle]
pub extern "C" fn py_ipv4_is_loopback(addr: u32) -> bool {
    net_parse_mod::ipv4_is_loopback(addr as u64)
}

#[no_mangle]
pub extern "C" fn py_ipv4_is_global(addr: u32) -> bool {
    net_parse_mod::ipv4_is_global(addr as u64)
}

#[no_mangle]
pub extern "C" fn py_ipv4_is_multicast(addr: u32) -> bool {
    net_parse_mod::ipv4_is_multicast(addr as u64)
}

// ──────────────────────────────────────────────────────────────────────────
// CSV Field Escaping FFI (`config_mod`)
// Note: named `py_csv_escape_field` to avoid symbol collision with
// `formats::py_csv_format_field` when linking `--extra-ffi formats`.
// ──────────────────────────────────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_csv_escape_field(
    field_ptr: *const u8,
    field_len: usize,
    delim: u64,
    quote: u64,
    escape: u64,
    doublequote: bool,
    quoting: u64,
    is_numeric: bool,
    term_ptr: *const u8,
    term_len: usize,
) -> ByteBuf {
    let field = slice_to_u64_vec(field_ptr, field_len);
    let term = slice_to_u64_vec(term_ptr, term_len);
    let res = config_mod::csv_escape_field_bytes(
        &field,
        delim,
        quote,
        escape,
        doublequote,
        quoting,
        is_numeric,
        &term,
    );
    if res.is_empty() {
        return ByteBuf::error(1, "internal CSV escaping error");
    }
    let code = res[0];
    if code != 0 {
        let msg = match code {
            2 => "delimiter or quotechar found in field, but escapechar is not set",
            3 => "quotechar must be set for QUOTE_ALL or QUOTE_NONNUMERIC",
            4 => "quotechar found in field, but no escape mechanism",
            _ => "CSV formatting error",
        };
        return ByteBuf::error(code as std::os::raw::c_int, msg);
    }
    let bytes: Vec<u8> = res[1..].iter().map(|&b| (b & 0xFF) as u8).collect();
    ByteBuf::from_vec(bytes)
}

// ──────────────────────────────────────────────────────────────────────────
// INI Line Classification & Key/Value Splitter FFI (`config_mod`)
// ──────────────────────────────────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_ini_classify_line(data: *const u8, len: usize) -> u32 {
    let line = slice_to_u64_vec(data, len);
    config_mod::ini_classify_line(&line) as u32
}

#[no_mangle]
pub extern "C" fn py_ini_split_kv_pos(data: *const u8, len: usize) -> u32 {
    let line = slice_to_u64_vec(data, len);
    config_mod::ini_split_kv_pos(&line) as u32
}

// ──────────────────────────────────────────────────────────────────────────
// TOML Bare-Key & Basic-String Escape FFI (`config_mod`)
// ──────────────────────────────────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_toml_is_bare_key(data: *const u8, len: usize) -> bool {
    let input = slice_to_u64_vec(data, len);
    config_mod::toml_is_bare_key(&input)
}

#[no_mangle]
pub extern "C" fn py_toml_unescape_char(b: u8) -> i32 {
    let val = config_mod::toml_unescape_basic_char(b as u64);
    if val >= 256 {
        -1
    } else {
        val as i32
    }
}
