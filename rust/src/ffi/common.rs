use std::ffi::{CStr, CString};
use std::os::raw::{c_char, c_int};
use std::ptr;

/// Owned byte buffer returned across the C ABI.
/// Always freed via `py_stdlib_free_buf`.
#[repr(C)]
pub struct ByteBuf {
    pub ptr: *mut u8,
    pub len: usize,
    pub cap: usize,
    pub err: c_int,
}

impl ByteBuf {
    pub fn from_vec(mut v: Vec<u8>) -> Self {
        let len = v.len();
        let cap = v.capacity();
        let ptr = v.as_mut_ptr();
        std::mem::forget(v);
        Self {
            ptr,
            len,
            cap,
            err: 0,
        }
    }

    pub fn from_string(s: String) -> Self {
        Self::from_vec(s.into_bytes())
    }

    pub fn error(code: c_int, msg: &str) -> Self {
        let mut buf = Self::from_vec(msg.as_bytes().to_vec());
        buf.err = code;
        buf
    }

    pub fn empty() -> Self {
        Self {
            ptr: ptr::null_mut(),
            len: 0,
            cap: 0,
            err: 0,
        }
    }
}

/// Convert a `*const c_char` + length into `&str` safely.
pub unsafe fn slice_to_str<'a>(ptr: *const u8, len: usize) -> Result<&'a str, std::str::Utf8Error> {
    if ptr.is_null() || len == 0 {
        return Ok("");
    }
    let slice = std::slice::from_raw_parts(ptr, len);
    std::str::from_utf8(slice)
}

/// Convert a NUL-terminated `*const c_char` into `&str` safely.
pub unsafe fn cstr_to_str<'a>(ptr: *const c_char) -> Option<&'a str> {
    if ptr.is_null() {
        return None;
    }
    CStr::from_ptr(ptr).to_str().ok()
}

/// Allocate a NUL-terminated C string from a Rust String (freed via `py_stdlib_free_str`).
pub fn string_to_c(s: String) -> *mut c_char {
    match CString::new(s) {
        Ok(cs) => cs.into_raw(),
        Err(_) => ptr::null_mut(),
    }
}

#[no_mangle]
pub extern "C" fn py_stdlib_free_str(ptr: *mut c_char) {
    if !ptr.is_null() {
        unsafe {
            let _ = CString::from_raw(ptr);
        }
    }
}

#[no_mangle]
pub extern "C" fn py_stdlib_free_buf(buf: ByteBuf) {
    if !buf.ptr.is_null() && buf.cap > 0 {
        unsafe {
            let _ = Vec::from_raw_parts(buf.ptr, buf.len, buf.cap);
        }
    }
}

#[no_mangle]
pub extern "C" fn py_stdlib_abi_version() -> i32 {
    1
}
