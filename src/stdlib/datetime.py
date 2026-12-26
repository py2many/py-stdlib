from typing import Any, ClassVar, Optional, Union

from stdlib._cffi_util import load_rust_ffi

_CDEF = """
    typedef struct {
        int32_t year;
        int32_t month;
        int32_t day;
        int32_t hour;
        int32_t minute;
        int32_t second;
        int32_t microsecond;
        int32_t tz_offset_secs;
        int32_t has_tz;
    } PyDateTime;

    typedef struct {
        int64_t days;
        int32_t seconds;
        int32_t microseconds;
    } PyTimeDelta;

    int32_t py_dt_is_leap_year(int32_t year);
    int32_t py_dt_days_in_month(int32_t year, int32_t month);
    int32_t py_dt_is_valid_date(int32_t year, int32_t month, int32_t day);
    int32_t py_dt_is_valid_time(int32_t hour, int32_t minute, int32_t second, int32_t microsecond);
    int32_t py_dt_now(PyDateTime* out);
    int32_t py_dt_now_utc(PyDateTime* out);
    int32_t py_dt_timedelta_normalize(int64_t days, int64_t seconds, int64_t microseconds, PyTimeDelta* out);
    int32_t py_dt_fromisoformat(const uint8_t* ptr, size_t len, PyDateTime* out);
    int64_t py_dt_days_from_civil(int32_t year, int32_t month, int32_t day);
    int32_t py_dt_civil_from_days(int64_t days, int32_t* out_y, int32_t* out_m, int32_t* out_d);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_US_PER_SEC = 1_000_000
_SEC_PER_DAY = 86_400
_US_PER_DAY = _SEC_PER_DAY * _US_PER_SEC


def _check_int(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer, not {type(value).__name__}")
    return value


class timedelta:
    """Represents a duration, the difference between two datetime instances."""

    __slots__ = ("_days", "_seconds", "_microseconds")

    def __init__(
        self,
        days: Union[int, float] = 0,
        seconds: Union[int, float] = 0,
        microseconds: Union[int, float] = 0,
        milliseconds: Union[int, float] = 0,
        minutes: Union[int, float] = 0,
        hours: Union[int, float] = 0,
        weeks: Union[int, float] = 0,
    ) -> None:
        total_days = days + weeks * 7
        total_seconds = seconds + minutes * 60 + hours * 3600
        total_micros = microseconds + milliseconds * 1000

        # Fold fractional components into microseconds before calling Rust normalizer
        if any(isinstance(v, float) for v in (total_days, total_seconds, total_micros)):
            d_int = int(total_days)
            rem_s = (total_days - d_int) * _SEC_PER_DAY + total_seconds
            s_int = int(rem_s)
            rem_us = (rem_s - s_int) * _US_PER_SEC + total_micros
            us_int = round(rem_us)
        else:
            d_int = int(total_days)
            s_int = int(total_seconds)
            us_int = int(total_micros)

        out = _ffi.new("PyTimeDelta *")
        rc = int(_lib.py_dt_timedelta_normalize(d_int, s_int, us_int, out))
        if rc != 0:
            raise OverflowError("timedelta overflow")

        self._days = int(out[0].days)
        self._seconds = int(out[0].seconds)
        self._microseconds = int(out[0].microseconds)

    @property
    def days(self) -> int:
        return self._days

    @property
    def seconds(self) -> int:
        return self._seconds

    @property
    def microseconds(self) -> int:
        return self._microseconds

    def _to_us(self) -> int:
        return (
            self._days * _SEC_PER_DAY + self._seconds
        ) * _US_PER_SEC + self._microseconds

    def total_seconds(self) -> float:
        return (
            (self._days * _SEC_PER_DAY + self._seconds) * _US_PER_SEC
            + self._microseconds
        ) / _US_PER_SEC

    def _as_tuple(self):
        return (self._days, self._seconds, self._microseconds)

    def __bool__(self) -> bool:
        return self._days != 0 or self._seconds != 0 or self._microseconds != 0

    def __pos__(self) -> "timedelta":
        return self

    def __neg__(self) -> "timedelta":
        return timedelta(
            days=-self._days, seconds=-self._seconds, microseconds=-self._microseconds
        )

    def __abs__(self) -> "timedelta":
        if self._days < 0:
            return -self
        return self

    def __add__(self, other: object) -> "timedelta":
        if isinstance(other, timedelta):
            return timedelta(
                days=self._days + other._days,
                seconds=self._seconds + other._seconds,
                microseconds=self._microseconds + other._microseconds,
            )
        return NotImplemented

    def __radd__(self, other: object) -> "timedelta":
        return self.__add__(other)

    def __sub__(self, other: object) -> "timedelta":
        if isinstance(other, timedelta):
            return timedelta(
                days=self._days - other._days,
                seconds=self._seconds - other._seconds,
                microseconds=self._microseconds - other._microseconds,
            )
        return NotImplemented

    def __mul__(self, other: object) -> "timedelta":
        if isinstance(other, bool):
            return NotImplemented
        if isinstance(other, int):
            return timedelta(
                days=self._days * other,
                seconds=self._seconds * other,
                microseconds=self._microseconds * other,
            )
        if isinstance(other, float):
            return timedelta(microseconds=round(self._to_us() * other))
        return NotImplemented

    def __rmul__(self, other: object) -> "timedelta":
        return self.__mul__(other)

    def __eq__(self, other: object) -> bool:
        if isinstance(other, timedelta):
            return self._as_tuple() == other._as_tuple()
        return NotImplemented

    def __lt__(self, other: object) -> bool:
        if isinstance(other, timedelta):
            return self._as_tuple() < other._as_tuple()
        return NotImplemented

    def __le__(self, other: object) -> bool:
        if isinstance(other, timedelta):
            return self._as_tuple() <= other._as_tuple()
        return NotImplemented

    def __gt__(self, other: object) -> bool:
        if isinstance(other, timedelta):
            return self._as_tuple() > other._as_tuple()
        return NotImplemented

    def __ge__(self, other: object) -> bool:
        if isinstance(other, timedelta):
            return self._as_tuple() >= other._as_tuple()
        return NotImplemented

    def __hash__(self) -> int:
        return hash(self._as_tuple())

    def __repr__(self) -> str:
        args = []
        if self._days:
            args.append(f"days={self._days}")
        if self._seconds:
            args.append(f"seconds={self._seconds}")
        if self._microseconds:
            args.append(f"microseconds={self._microseconds}")
        if not args:
            args.append("0")
        return f"timedelta({', '.join(args)})"

    def __str__(self) -> str:
        mm, ss = divmod(self._seconds, 60)
        hh, mm = divmod(mm, 60)
        s = f"{hh}:{mm:02d}:{ss:02d}"
        if self._days:
            plural = "day" if abs(self._days) == 1 else "days"
            s = f"{self._days} {plural}, {s}"
        if self._microseconds:
            s = f"{s}.{self._microseconds:06d}"
        return s


class timezone:
    """Minimal fixed-offset timezone compatible with datetime.fromisoformat."""

    utc: ClassVar["timezone"]

    def __init__(self, offset: timedelta, name: Optional[str] = None) -> None:
        if not isinstance(offset, timedelta):
            raise TypeError("offset must be a timedelta")
        if abs(offset) >= timedelta(days=1):
            raise ValueError(
                "offset must be strictly between -timedelta(hours=24) and timedelta(hours=24)"
            )
        self._offset = offset
        self._name = name

    def utcoffset(self, dt: Optional["datetime"]) -> timedelta:
        return self._offset

    def tzname(self, dt: Optional["datetime"]) -> str:
        if self._name is not None:
            return self._name
        if not self._offset:
            return "UTC"
        total = int(self._offset.total_seconds())
        sign = "+" if total >= 0 else "-"
        total = abs(total)
        hh, rem = divmod(total, 3600)
        mm, ss = divmod(rem, 60)
        if ss:
            return f"UTC{sign}{hh:02d}:{mm:02d}:{ss:02d}"
        return f"UTC{sign}{hh:02d}:{mm:02d}"

    def _offset_str(self) -> str:
        total = int(self._offset.total_seconds())
        sign = "+" if total >= 0 else "-"
        total = abs(total)
        hh, rem = divmod(total, 3600)
        mm, ss = divmod(rem, 60)
        if ss:
            return f"{sign}{hh:02d}:{mm:02d}:{ss:02d}"
        return f"{sign}{hh:02d}:{mm:02d}"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, timezone):
            return self._offset == other._offset
        return NotImplemented

    def __hash__(self) -> int:
        return hash(self._offset)

    def __repr__(self) -> str:
        if self._offset == timedelta(0) and self._name is None:
            return "timezone.utc"
        return f"timezone({self._offset!r})"


timezone.utc = timezone(timedelta(0))  # type: ignore[attr-defined]


class datetime:
    """Proleptic Gregorian date and time backed by Rust + verified Static Python."""

    def __init__(
        self,
        year: int,
        month: int,
        day: int,
        hour: int = 0,
        minute: int = 0,
        second: int = 0,
        microsecond: int = 0,
        tzinfo: Optional[timezone] = None,
    ) -> None:
        year = _check_int(year, "year")
        month = _check_int(month, "month")
        day = _check_int(day, "day")
        hour = _check_int(hour, "hour")
        minute = _check_int(minute, "minute")
        second = _check_int(second, "second")
        microsecond = _check_int(microsecond, "microsecond")

        if not _lib.py_dt_is_valid_date(year, month, day):
            raise ValueError(f"invalid date: {year:04d}-{month:02d}-{day:02d}")
        if not _lib.py_dt_is_valid_time(hour, minute, second, microsecond):
            raise ValueError(
                f"invalid time: {hour:02d}:{minute:02d}:{second:02d}.{microsecond:06d}"
            )

        self.year = year
        self.month = month
        self.day = day
        self.hour = hour
        self.minute = minute
        self.second = second
        self.microsecond = microsecond
        self.tzinfo = tzinfo

    @classmethod
    def now(cls, tz: Optional[timezone] = None) -> "datetime":
        out = _ffi.new("PyDateTime *")
        if tz is None:
            rc = int(_lib.py_dt_now(out))
        else:
            rc = int(_lib.py_dt_now_utc(out))
        if rc != 0:
            raise OSError("failed to read system time")
        d = out[0]
        dt = cls(
            year=int(d.year),
            month=int(d.month),
            day=int(d.day),
            hour=int(d.hour),
            minute=int(d.minute),
            second=int(d.second),
            microsecond=int(d.microsecond),
            tzinfo=timezone.utc if tz is not None else None,  # type: ignore[attr-defined]
        )
        if tz is not None and tz != timezone.utc:  # type: ignore[attr-defined]
            dt = dt + tz.utcoffset(dt)
            dt.tzinfo = tz
        return dt

    @classmethod
    def fromisoformat(cls, date_string: str) -> "datetime":
        if not isinstance(date_string, str):
            raise TypeError("fromisoformat: argument must be str")
        raw = date_string.encode("utf-8")
        out = _ffi.new("PyDateTime *")
        rc = int(_lib.py_dt_fromisoformat(raw, len(raw), out))
        if rc != 0:
            raise ValueError(f"Invalid isoformat string: {date_string!r}")
        d = out[0]
        tz = None
        if int(d.has_tz) != 0:
            offset_s = int(d.tz_offset_secs)
            tz = timezone.utc if offset_s == 0 else timezone(timedelta(seconds=offset_s))  # type: ignore[attr-defined]
        return cls(
            year=int(d.year),
            month=int(d.month),
            day=int(d.day),
            hour=int(d.hour),
            minute=int(d.minute),
            second=int(d.second),
            microsecond=int(d.microsecond),
            tzinfo=tz,
        )

    def _to_days(self) -> int:
        return int(_lib.py_dt_days_from_civil(self.year, self.month, self.day))

    def _to_total_us_utc(self) -> int:
        days = self._to_days()
        tod_us = (
            (self.hour * 3600 + self.minute * 60 + self.second) * _US_PER_SEC
        ) + self.microsecond
        total = days * _US_PER_DAY + tod_us
        if self.tzinfo is not None:
            off = self.tzinfo.utcoffset(self)
            total -= off._to_us()
        return total

    def _cmp_key(self):
        if self.tzinfo is not None:
            return self._to_total_us_utc()
        return (
            self.year,
            self.month,
            self.day,
            self.hour,
            self.minute,
            self.second,
            self.microsecond,
        )

    def _check_comparable(self, other: "datetime") -> None:
        if (self.tzinfo is None) != (other.tzinfo is None):
            raise TypeError("can't compare offset-naive and offset-aware datetimes")

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, datetime):
            return NotImplemented
        if (self.tzinfo is None) != (other.tzinfo is None):
            return False
        return self._cmp_key() == other._cmp_key()

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, datetime):
            return NotImplemented
        self._check_comparable(other)
        k1: Any = self._cmp_key()
        k2: Any = other._cmp_key()
        return bool(k1 < k2)

    def __le__(self, other: object) -> bool:
        if not isinstance(other, datetime):
            return NotImplemented
        self._check_comparable(other)
        k1: Any = self._cmp_key()
        k2: Any = other._cmp_key()
        return bool(k1 <= k2)

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, datetime):
            return NotImplemented
        self._check_comparable(other)
        k1: Any = self._cmp_key()
        k2: Any = other._cmp_key()
        return bool(k1 > k2)

    def __ge__(self, other: object) -> bool:
        if not isinstance(other, datetime):
            return NotImplemented
        self._check_comparable(other)
        k1: Any = self._cmp_key()
        k2: Any = other._cmp_key()
        return bool(k1 >= k2)

    def __hash__(self) -> int:
        return hash((self.tzinfo is not None, self._cmp_key()))

    def __add__(self, other: object) -> "datetime":
        if not isinstance(other, timedelta):
            return NotImplemented
        days = self._to_days() + other.days
        tod_s = self.hour * 3600 + self.minute * 60 + self.second + other.seconds
        us = self.microsecond + other.microseconds
        carry_s, us = divmod(us, _US_PER_SEC)
        tod_s += carry_s
        carry_d, tod_s = divmod(tod_s, _SEC_PER_DAY)
        days += carry_d

        oy = _ffi.new("int32_t *")
        om = _ffi.new("int32_t *")
        od = _ffi.new("int32_t *")
        rc = int(_lib.py_dt_civil_from_days(days, oy, om, od))
        if rc != 0:
            raise OverflowError("date value out of range")
        hour, rem = divmod(tod_s, 3600)
        minute, second = divmod(rem, 60)
        return datetime(
            int(oy[0]), int(om[0]), int(od[0]), hour, minute, second, us, self.tzinfo
        )

    def __radd__(self, other: object) -> "datetime":
        return self.__add__(other)

    def __sub__(self, other: object):
        if isinstance(other, timedelta):
            return self.__add__(-other)
        if isinstance(other, datetime):
            self._check_comparable(other)
            if self.tzinfo is not None:
                diff_us = self._to_total_us_utc() - other._to_total_us_utc()
                return timedelta(microseconds=diff_us)
            d_diff = self._to_days() - other._to_days()
            s_diff = (
                (self.hour - other.hour) * 3600
                + (self.minute - other.minute) * 60
                + (self.second - other.second)
            )
            u_diff = self.microsecond - other.microsecond
            return timedelta(days=d_diff, seconds=s_diff, microseconds=u_diff)
        return NotImplemented

    def isoformat(self, sep: str = "T") -> str:
        base = f"{self.year:04d}-{self.month:02d}-{self.day:02d}{sep}{self.hour:02d}:{self.minute:02d}:{self.second:02d}"
        if self.microsecond:
            base = f"{base}.{self.microsecond:06d}"
        if self.tzinfo is not None:
            base = f"{base}{self.tzinfo._offset_str()}"
        return base

    def weekday(self) -> int:
        # 1970-01-01 was Thursday (weekday 3)
        return (self._to_days() + 3) % 7

    def __str__(self) -> str:
        base = f"{self.year}-{self.month:02d}-{self.day:02d} {self.hour:02d}:{self.minute:02d}:{self.second:02d}.{self.microsecond:06d}"
        if self.tzinfo is not None:
            base = f"{base}{self.tzinfo._offset_str()}"
        return base

    def __repr__(self) -> str:
        parts = [
            str(self.year),
            str(self.month),
            str(self.day),
            str(self.hour),
            str(self.minute),
            str(self.second),
            str(self.microsecond),
        ]
        if self.tzinfo is not None:
            parts.append(f"tzinfo={self.tzinfo!r}")
        return f"datetime({', '.join(parts)})"
