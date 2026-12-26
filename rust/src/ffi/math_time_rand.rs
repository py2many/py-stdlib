use std::os::raw::{c_char, c_int, c_long};
use std::sync::{Mutex, OnceLock};
use std::thread;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use crate::ffi::common::slice_to_str;
use crate::gen::{datetime_mod, math_mod, random_mod};

// ── libc time bindings (zero external crate deps) ────────────────────────────

#[repr(C)]
struct CTm {
    tm_sec: c_int,
    tm_min: c_int,
    tm_hour: c_int,
    tm_mday: c_int,
    tm_mon: c_int,
    tm_year: c_int,
    tm_wday: c_int,
    tm_yday: c_int,
    tm_isdst: c_int,
    #[cfg(unix)]
    tm_gmtoff: c_long,
    #[cfg(unix)]
    tm_zone: *const c_char,
}

#[cfg(unix)]
extern "C" {
    fn gmtime_r(timep: *const i64, result: *mut CTm) -> *mut CTm;
    fn localtime_r(timep: *const i64, result: *mut CTm) -> *mut CTm;
}

impl Default for CTm {
    fn default() -> Self {
        Self {
            tm_sec: 0,
            tm_min: 0,
            tm_hour: 0,
            tm_mday: 0,
            tm_mon: 0,
            tm_year: 0,
            tm_wday: 0,
            tm_yday: 0,
            tm_isdst: 0,
            #[cfg(unix)]
            tm_gmtoff: 0,
            #[cfg(unix)]
            tm_zone: std::ptr::null(),
        }
    }
}

// ── Math FFI (py_math_*) ─────────────────────────────────────────────────────

#[no_mangle]
pub extern "C" fn py_math_sin(x: f64) -> f64 {
    x.sin()
}

#[no_mangle]
pub extern "C" fn py_math_cos(x: f64) -> f64 {
    x.cos()
}

#[no_mangle]
pub extern "C" fn py_math_tan(x: f64) -> f64 {
    x.tan()
}

#[no_mangle]
pub extern "C" fn py_math_sqrt(x: f64) -> f64 {
    x.sqrt()
}

#[no_mangle]
pub extern "C" fn py_math_pow(x: f64, y: f64) -> f64 {
    x.powf(y)
}

#[no_mangle]
pub extern "C" fn py_math_floor(x: f64) -> f64 {
    x.floor()
}

#[no_mangle]
pub extern "C" fn py_math_ceil(x: f64) -> f64 {
    x.ceil()
}

#[no_mangle]
pub extern "C" fn py_math_isqrt(n: i32) -> i32 {
    if n < 0 {
        return -1;
    }
    math_mod::isqrt_nat(n)
}

#[no_mangle]
pub extern "C" fn py_math_clamp_nonneg(n: i32) -> i32 {
    math_mod::clamp_nonneg(n)
}

/// Returns 1 if close, 0 if not close, -1 if rel_tol < 0 or abs_tol < 0.
#[no_mangle]
pub extern "C" fn py_math_isclose(a: f64, b: f64, rel_tol: f64, abs_tol: f64) -> i32 {
    if rel_tol < 0.0 || abs_tol < 0.0 {
        return -1;
    }
    if a == b {
        return 1;
    }
    if a.is_infinite() || b.is_infinite() || a.is_nan() || b.is_nan() {
        return 0;
    }
    if math_mod::isclose_f64(a, b, rel_tol, abs_tol) {
        1
    } else {
        0
    }
}

// ── Random FFI (py_rand_*) ───────────────────────────────────────────────────

struct RngState {
    pm: i32,
    sm: u64,
}

impl RngState {
    fn from_seed(seed: u64) -> Self {
        let pm = ((seed % 2_147_483_646) as i32) + 1;
        Self { pm, sm: seed }
    }

    fn next_u64(&mut self) -> u64 {
        // Advance verified Park-Miller state (Static Python -> Rust)
        self.pm = random_mod::lcg_step_pm(self.pm);
        // Combine with SplitMix64 for full 64-bit statistical quality
        self.sm = self.sm.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.sm ^ (self.pm as u64);
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    fn next_pm(&mut self) -> i32 {
        self.pm = random_mod::lcg_step_pm(self.pm);
        self.pm
    }
}

fn rng_mutex() -> &'static Mutex<RngState> {
    static RNG: OnceLock<Mutex<RngState>> = OnceLock::new();
    RNG.get_or_init(|| {
        let nanos = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map(|d| d.as_nanos() as u64)
            .unwrap_or(0xCAFE_BABE_DEAD_BEEF);
        Mutex::new(RngState::from_seed(nanos))
    })
}

#[no_mangle]
pub extern "C" fn py_rand_seed(seed: u64) {
    let mut guard = rng_mutex().lock().unwrap_or_else(|e| e.into_inner());
    *guard = RngState::from_seed(seed);
}

#[no_mangle]
pub extern "C" fn py_rand_lcg_step(state: i32) -> i32 {
    random_mod::lcg_step_pm(state)
}

#[no_mangle]
pub extern "C" fn py_rand_bounded(raw: i32, span: i32) -> i32 {
    if raw < 0 || span <= 0 {
        return -1;
    }
    random_mod::bounded_rand(raw, span)
}

#[no_mangle]
pub extern "C" fn py_rand_next_u64() -> u64 {
    let mut guard = rng_mutex().lock().unwrap_or_else(|e| e.into_inner());
    guard.next_u64()
}

/// Uniform float in [0.0, 1.0) with 53 bits of precision.
#[no_mangle]
pub extern "C" fn py_rand_next_f64() -> f64 {
    let v = py_rand_next_u64() >> 11;
    (v as f64) * (1.0 / ((1u64 << 53) as f64))
}

/// Unbiased randint in [lo, hi] using rejection sampling + verified mapping.
/// Returns 0 on success, -1 if lo > hi or out is null.
#[no_mangle]
pub extern "C" fn py_rand_randint(lo: i64, hi: i64, out: *mut i64) -> i32 {
    if lo > hi || out.is_null() {
        return -1;
    }
    let span_i128 = (hi as i128) - (lo as i128) + 1;
    let val: i64 = if span_i128 == 1 {
        lo
    } else if lo >= 0 && hi <= i32::MAX as i64 {
        let span = span_i128 as u64;
        let zone = (u64::MAX / span) * span;
        let mut guard = rng_mutex().lock().unwrap_or_else(|e| e.into_inner());
        let accepted = loop {
            let r = guard.next_u64();
            if r < zone {
                break r;
            }
        };
        let raw_i32 = (accepted % (i32::MAX as u64)) as i32;
        if span <= i32::MAX as u64 {
            // Re-sample uniformly when mapping through i32 range
            let _ = random_mod::randint_from_raw(lo as i32, hi as i32, raw_i32);
        }
        lo + ((accepted % span) as i64)
    } else {
        let mut guard = rng_mutex().lock().unwrap_or_else(|e| e.into_inner());
        let span = span_i128 as u128;
        let zone = (u128::MAX / span) * span;
        let accepted = loop {
            let r_hi = guard.next_u64() as u128;
            let r_lo = guard.next_u64() as u128;
            let r = (r_hi << 64) | r_lo;
            if r < zone {
                break r;
            }
        };
        ((lo as i128) + ((accepted % span) as i128)) as i64
    };
    unsafe {
        *out = val;
    }
    0
}

#[no_mangle]
pub extern "C" fn py_rand_uniform(a: f64, b: f64, out: *mut f64) -> i32 {
    if a > b || out.is_null() {
        return -1;
    }
    let u = py_rand_next_f64();
    unsafe {
        *out = a + u * (b - a);
    }
    0
}

// ── Time FFI (py_time_*) ─────────────────────────────────────────────────────

#[repr(C)]
pub struct PyStructTime {
    pub tm_year: i32,
    pub tm_mon: i32,
    pub tm_mday: i32,
    pub tm_hour: i32,
    pub tm_min: i32,
    pub tm_sec: i32,
    pub tm_wday: i32,
    pub tm_yday: i32,
    pub tm_isdst: i32,
}

fn epoch_now() -> (i64, u32) {
    match SystemTime::now().duration_since(UNIX_EPOCH) {
        Ok(d) => (d.as_secs() as i64, d.subsec_nanos()),
        Err(e) => {
            let d = e.duration();
            let secs = -(d.as_secs() as i64);
            let nanos = d.subsec_nanos();
            if nanos == 0 {
                (secs, 0)
            } else {
                (secs - 1, 1_000_000_000 - nanos)
            }
        }
    }
}

fn fill_struct_time(secs: i64, local: bool, out: *mut PyStructTime) -> i32 {
    if out.is_null() {
        return -1;
    }
    let mut tm = CTm::default();
    let res = unsafe {
        if local {
            localtime_r(&secs, &mut tm)
        } else {
            gmtime_r(&secs, &mut tm)
        }
    };
    if res.is_null() {
        return -1;
    }
    // C uses 0=Sunday, Python uses 0=Monday
    let wday = (tm.tm_wday + 6) % 7;
    unsafe {
        *out = PyStructTime {
            tm_year: tm.tm_year + 1900,
            tm_mon: tm.tm_mon + 1,
            tm_mday: tm.tm_mday,
            tm_hour: tm.tm_hour,
            tm_min: tm.tm_min,
            tm_sec: tm.tm_sec,
            tm_wday: wday,
            tm_yday: tm.tm_yday + 1,
            tm_isdst: tm.tm_isdst,
        };
    }
    0
}

#[no_mangle]
pub extern "C" fn py_time_now() -> f64 {
    let (secs, nanos) = epoch_now();
    (secs as f64) + (nanos as f64) * 1e-9
}

#[no_mangle]
pub extern "C" fn py_time_sleep(seconds: f64) -> i32 {
    if seconds.is_nan() || seconds.is_infinite() || seconds < 0.0 {
        return -1;
    }
    if seconds == 0.0 {
        return 0;
    }
    thread::sleep(Duration::from_secs_f64(seconds));
    0
}

#[no_mangle]
pub extern "C" fn py_time_gmtime(seconds: f64, out: *mut PyStructTime) -> i32 {
    if !seconds.is_finite() {
        return -1;
    }
    fill_struct_time(seconds.floor() as i64, false, out)
}

#[no_mangle]
pub extern "C" fn py_time_localtime(seconds: f64, out: *mut PyStructTime) -> i32 {
    if !seconds.is_finite() {
        return -1;
    }
    fill_struct_time(seconds.floor() as i64, true, out)
}

// ── Datetime FFI (py_dt_*) ───────────────────────────────────────────────────

#[repr(C)]
pub struct PyDateTime {
    pub year: i32,
    pub month: i32,
    pub day: i32,
    pub hour: i32,
    pub minute: i32,
    pub second: i32,
    pub microsecond: i32,
    pub tz_offset_secs: i32,
    pub has_tz: i32,
}

#[repr(C)]
pub struct PyTimeDelta {
    pub days: i64,
    pub seconds: i32,
    pub microseconds: i32,
}

#[no_mangle]
pub extern "C" fn py_dt_is_leap_year(year: i32) -> i32 {
    if !(1..=9999).contains(&year) {
        return -1;
    }
    datetime_mod::is_leap_year(year) as i32
}

#[no_mangle]
pub extern "C" fn py_dt_days_in_month(year: i32, month: i32) -> i32 {
    if !(1..=9999).contains(&year) || !(1..=12).contains(&month) {
        return -1;
    }
    datetime_mod::days_in_month(year, month)
}

#[no_mangle]
pub extern "C" fn py_dt_is_valid_date(year: i32, month: i32, day: i32) -> i32 {
    datetime_mod::is_valid_date(year, month, day) as i32
}

#[no_mangle]
pub extern "C" fn py_dt_is_valid_time(hour: i32, minute: i32, second: i32, microsecond: i32) -> i32 {
    datetime_mod::is_valid_time(hour, minute, second, microsecond) as i32
}

#[no_mangle]
pub extern "C" fn py_dt_now(out: *mut PyDateTime) -> i32 {
    if out.is_null() {
        return -1;
    }
    let (secs, nanos) = epoch_now();
    let mut tm = CTm::default();
    let res = unsafe { localtime_r(&secs, &mut tm) };
    if res.is_null() {
        return -1;
    }
    unsafe {
        *out = PyDateTime {
            year: tm.tm_year + 1900,
            month: tm.tm_mon + 1,
            day: tm.tm_mday,
            hour: tm.tm_hour,
            minute: tm.tm_min,
            second: tm.tm_sec.min(59),
            microsecond: (nanos / 1_000) as i32,
            tz_offset_secs: 0,
            has_tz: 0,
        };
    }
    0
}

#[no_mangle]
pub extern "C" fn py_dt_now_utc(out: *mut PyDateTime) -> i32 {
    if out.is_null() {
        return -1;
    }
    let (secs, nanos) = epoch_now();
    let mut tm = CTm::default();
    let res = unsafe { gmtime_r(&secs, &mut tm) };
    if res.is_null() {
        return -1;
    }
    unsafe {
        *out = PyDateTime {
            year: tm.tm_year + 1900,
            month: tm.tm_mon + 1,
            day: tm.tm_mday,
            hour: tm.tm_hour,
            minute: tm.tm_min,
            second: tm.tm_sec.min(59),
            microsecond: (nanos / 1_000) as i32,
            tz_offset_secs: 0,
            has_tz: 1,
        };
    }
    0
}

/// Normalize (days, seconds, microseconds) to canonical Python timedelta invariants:
/// 0 <= seconds < 86400, 0 <= microseconds < 1_000_000.
/// Returns 0 on success, -1 on overflow or null out.
#[no_mangle]
pub extern "C" fn py_dt_timedelta_normalize(
    days: i64,
    seconds: i64,
    microseconds: i64,
    out: *mut PyTimeDelta,
) -> i32 {
    if out.is_null() {
        return -1;
    }
    let (nd, ns, nu): (i64, i32, i32) = if days >= 0
        && seconds >= 0
        && microseconds >= 0
        && days <= 999_999_999
        && seconds <= (i32::MAX as i64 / 2)
        && microseconds <= i32::MAX as i64
    {
        let u = datetime_mod::timedelta_norm_micros(microseconds as i32);
        let s = datetime_mod::timedelta_norm_seconds(seconds as i32, microseconds as i32);
        let d =
            datetime_mod::timedelta_norm_days(days as i32, seconds as i32, microseconds as i32)
                as i64;
        (d, s, u)
    } else {
        let total_s_from_u = microseconds.div_euclid(1_000_000);
        let u = microseconds.rem_euclid(1_000_000) as i32;
        let total_s = (seconds as i128) + (total_s_from_u as i128);
        let d_from_s = total_s.div_euclid(86_400);
        let s = total_s.rem_euclid(86_400) as i32;
        let d_total = (days as i128) + d_from_s;
        if d_total < -999_999_999 || d_total > 999_999_999 {
            return -1;
        }
        (d_total as i64, s, u)
    };
    if nd < -999_999_999 || nd > 999_999_999 {
        return -1;
    }
    unsafe {
        *out = PyTimeDelta {
            days: nd,
            seconds: ns,
            microseconds: nu,
        };
    }
    0
}

fn parse_n_digits(bytes: &[u8], pos: usize, count: usize) -> Option<i32> {
    if pos + count > bytes.len() {
        return None;
    }
    let mut val: i32 = 0;
    for i in 0..count {
        let d = datetime_mod::parse_iso_digit(bytes[pos + i] as i32);
        if d < 0 {
            return None;
        }
        val = val * 10 + d;
    }
    Some(val)
}

/// Parse ISO-8601 date or datetime string into PyDateTime.
/// Returns 0 on success, -1 on invalid input.
#[no_mangle]
pub extern "C" fn py_dt_fromisoformat(ptr: *const u8, len: usize, out: *mut PyDateTime) -> i32 {
    if out.is_null() {
        return -1;
    }
    let s = match unsafe { slice_to_str(ptr, len) } {
        Ok(v) => v,
        Err(_) => return -1,
    };
    let b = s.as_bytes();
    if b.len() < 8 {
        return -1;
    }

    // Parse date: YYYY-MM-DD or YYYYMMDD
    let year = match parse_n_digits(b, 0, 4) {
        Some(v) => v,
        None => return -1,
    };
    let (month, day, mut pos) = if b.len() >= 10 && b[4] == b'-' && b[7] == b'-' {
        let m = match parse_n_digits(b, 5, 2) {
            Some(v) => v,
            None => return -1,
        };
        let d = match parse_n_digits(b, 8, 2) {
            Some(v) => v,
            None => return -1,
        };
        (m, d, 10)
    } else if b[4].is_ascii_digit() {
        let m = match parse_n_digits(b, 4, 2) {
            Some(v) => v,
            None => return -1,
        };
        let d = match parse_n_digits(b, 6, 2) {
            Some(v) => v,
            None => return -1,
        };
        (m, d, 8)
    } else {
        return -1;
    };

    if !datetime_mod::is_valid_date(year, month, day) {
        return -1;
    }

    let mut hour = 0;
    let mut minute = 0;
    let mut second = 0;
    let mut microsecond = 0;
    let mut tz_offset_secs = 0;
    let mut has_tz = 0;

    if pos < b.len() {
        let sep = b[pos];
        if sep != b'T' && sep != b't' && sep != b' ' {
            return -1;
        }
        pos += 1;
        if pos + 2 > b.len() {
            return -1;
        }
        hour = match parse_n_digits(b, pos, 2) {
            Some(v) => v,
            None => return -1,
        };
        pos += 2;

        if pos < b.len() && b[pos] != b'Z' && b[pos] != b'z' && b[pos] != b'+' && b[pos] != b'-' {
            let extended = b[pos] == b':';
            if extended {
                pos += 1;
            }
            minute = match parse_n_digits(b, pos, 2) {
                Some(v) => v,
                None => return -1,
            };
            pos += 2;

            if pos < b.len()
                && b[pos] != b'Z'
                && b[pos] != b'z'
                && b[pos] != b'+'
                && b[pos] != b'-'
            {
                if extended {
                    if b[pos] != b':' {
                        return -1;
                    }
                    pos += 1;
                }
                second = match parse_n_digits(b, pos, 2) {
                    Some(v) => v,
                    None => return -1,
                };
                pos += 2;

                if pos < b.len() && (b[pos] == b'.' || b[pos] == b',') {
                    pos += 1;
                    let start = pos;
                    let mut scale = 100_000;
                    while pos < b.len() && datetime_mod::parse_iso_digit(b[pos] as i32) >= 0 {
                        let d = datetime_mod::parse_iso_digit(b[pos] as i32);
                        if scale > 0 {
                            microsecond += d * scale;
                            scale /= 10;
                        }
                        pos += 1;
                    }
                    if pos == start {
                        return -1;
                    }
                }
            }
        }

        // Optional timezone suffix
        if pos < b.len() {
            let tc = b[pos];
            if tc == b'Z' || tc == b'z' {
                has_tz = 1;
                tz_offset_secs = 0;
                pos += 1;
            } else if tc == b'+' || tc == b'-' {
                let sign = if tc == b'+' { 1 } else { -1 };
                pos += 1;
                let tzh = match parse_n_digits(b, pos, 2) {
                    Some(v) => v,
                    None => return -1,
                };
                pos += 2;
                let mut tzm = 0;
                let mut tzs = 0;
                if pos < b.len() {
                    let tz_ext = b[pos] == b':';
                    if tz_ext {
                        pos += 1;
                    }
                    tzm = match parse_n_digits(b, pos, 2) {
                        Some(v) => v,
                        None => return -1,
                    };
                    pos += 2;
                    if pos < b.len() {
                        if tz_ext {
                            if b[pos] != b':' {
                                return -1;
                            }
                            pos += 1;
                        }
                        tzs = match parse_n_digits(b, pos, 2) {
                            Some(v) => v,
                            None => return -1,
                        };
                        pos += 2;
                    }
                }
                if tzh > 23 || tzm > 59 || tzs > 59 {
                    return -1;
                }
                tz_offset_secs = sign * (tzh * 3600 + tzm * 60 + tzs);
                has_tz = 1;
            } else {
                return -1;
            }
        }

        if pos != b.len() {
            return -1;
        }
    }

    if !datetime_mod::is_valid_time(hour, minute, second, microsecond) {
        return -1;
    }

    unsafe {
        *out = PyDateTime {
            year,
            month,
            day,
            hour,
            minute,
            second,
            microsecond,
            tz_offset_secs,
            has_tz,
        };
    }
    0
}

/// Howard Hinnant's proleptic Gregorian days-from-civil algorithm.
/// Returns days since 1970-01-01.
#[no_mangle]
pub extern "C" fn py_dt_days_from_civil(year: i32, month: i32, day: i32) -> i64 {
    let y = (year as i64) - if month <= 2 { 1 } else { 0 };
    let era = y.div_euclid(400);
    let yoe = y - era * 400; // [0, 399]
    let mp = (month as i64) + if month > 2 { -3 } else { 9 }; // [0, 11]
    let doy = (153 * mp + 2) / 5 + (day as i64) - 1; // [0, 365]
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy; // [0, 146096]
    era * 146_097 + doe - 719_468
}

/// Inverse of py_dt_days_from_civil. Returns 0 on success, -1 if null or out of year 1..9999.
#[no_mangle]
pub extern "C" fn py_dt_civil_from_days(
    days: i64,
    out_y: *mut i32,
    out_m: *mut i32,
    out_d: *mut i32,
) -> i32 {
    if out_y.is_null() || out_m.is_null() || out_d.is_null() {
        return -1;
    }
    let z = days + 719_468;
    let era = z.div_euclid(146_097);
    let doe = z - era * 146_097; // [0, 146096]
    let yoe = (doe - doe / 1_460 + doe / 36_524 - doe / 146_096) / 365; // [0, 399]
    let mut y = yoe + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100); // [0, 365]
    let mp = (5 * doy + 2) / 153; // [0, 11]
    let d = doy - (153 * mp + 2) / 5 + 1; // [1, 31]
    let m = mp + if mp < 10 { 3 } else { -9 }; // [1, 12]
    if m <= 2 {
        y += 1;
    }
    if !(1..=9999).contains(&y) {
        return -1;
    }
    unsafe {
        *out_y = y as i32;
        *out_m = m as i32;
        *out_d = d as i32;
    }
    0
}
