from typing import NamedTuple, Optional

from stdlib._cffi_util import load_rust_ffi

_CDEF = """
    typedef struct {
        int32_t tm_year;
        int32_t tm_mon;
        int32_t tm_mday;
        int32_t tm_hour;
        int32_t tm_min;
        int32_t tm_sec;
        int32_t tm_wday;
        int32_t tm_yday;
        int32_t tm_isdst;
    } PyStructTime;

    double py_time_now(void);
    int32_t py_time_sleep(double seconds);
    int32_t py_time_gmtime(double seconds, PyStructTime* out);
    int32_t py_time_localtime(double seconds, PyStructTime* out);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

CLOCK_REALTIME: int = 0


class struct_time(NamedTuple):
    tm_year: int  # Year, e.g., 2023
    tm_mon: int  # Month, 1-12
    tm_mday: int  # Day of the month, 1-31
    tm_hour: int  # Hour, 0-23
    tm_min: int  # Minute, 0-59
    tm_sec: int  # Second, 0-61 (60 and 61 are leap seconds)
    tm_wday: int  # Day of the week, 0-6 (0 is Monday)
    tm_yday: int  # Day of the year, 1-366
    tm_isdst: int  # Daylight savings flag, -1, 0, or 1


def _to_struct_time(st) -> struct_time:
    return struct_time(
        tm_year=int(st.tm_year),
        tm_mon=int(st.tm_mon),
        tm_mday=int(st.tm_mday),
        tm_hour=int(st.tm_hour),
        tm_min=int(st.tm_min),
        tm_sec=int(st.tm_sec),
        tm_wday=int(st.tm_wday),
        tm_yday=int(st.tm_yday),
        tm_isdst=int(st.tm_isdst),
    )


def time() -> float:
    """Equivalent to time.time() in Python."""
    return float(_lib.py_time_now())


def sleep(seconds: float) -> None:
    """Equivalent to time.sleep() in Python."""
    rc = int(_lib.py_time_sleep(float(seconds)))
    if rc != 0:
        raise ValueError("sleep length must be non-negative")


def gmtime(seconds: Optional[float] = None) -> struct_time:
    """Equivalent to time.gmtime() in Python."""
    if seconds is None:
        seconds = time()
    out = _ffi.new("PyStructTime *")
    rc = int(_lib.py_time_gmtime(float(seconds), out))
    if rc != 0:
        raise OSError("gmtime conversion failed")
    return _to_struct_time(out[0])


def localtime(seconds: Optional[float] = None) -> struct_time:
    """Equivalent to time.localtime() in Python."""
    if seconds is None:
        seconds = time()
    out = _ffi.new("PyStructTime *")
    rc = int(_lib.py_time_localtime(float(seconds), out))
    if rc != 0:
        raise OSError("localtime conversion failed")
    return _to_struct_time(out[0])
