"""Verified exact rational numbers (`Fraction`) backed by Rust/Static Python."""

from __future__ import annotations

from decimal import Decimal as _Decimal
import math as _math
import numbers as _numbers
import operator as _operator
import re as _re
import sys as _sys
from typing import Any

from stdlib._cffi_util import load_rust_ffi

_CDEF = """
    int32_t py_frac_reduce(int64_t num, int64_t den, int64_t* out_num, int64_t* out_den);
    int32_t py_frac_add(int64_t n1, int64_t d1, int64_t n2, int64_t d2, int64_t* out_num, int64_t* out_den);
    int32_t py_frac_mul(int64_t n1, int64_t d1, int64_t n2, int64_t d2, int64_t* out_num, int64_t* out_den);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_I64_MAX = (1 << 63) - 1
_I64_MIN_SAFE = -_I64_MAX
_HASH_MODULUS = _sys.hash_info.modulus
_HASH_INF = _sys.hash_info.inf

_RATIONAL_FORMAT = _re.compile(
    r"""
    \A\s*
    (?P<sign>[-+]?)
    (?=\d|\.\d)
    (?P<num>\d*(?:_\d+)*)
    (?:
        (?:\s*/\s*(?P<denom>\d+(?:_\d+)*))
        |
        (?P<decimal>\.(?P<frac>\d*(?:_\d+)*))?
        (?P<exp>[eE][-+]?\d+(?:_\d+)*)?
    )
    \s*\Z
    """,
    _re.VERBOSE,
)


def _in_i64_safe(x: int) -> bool:
    return _I64_MIN_SAFE <= x <= _I64_MAX


def _reduce_pair(num: int, den: int) -> tuple[int, int]:
    if den == 0:
        raise ZeroDivisionError(f"Fraction({num}, 0)")
    if num == 0:
        return 0, 1
    if _in_i64_safe(num) and _in_i64_safe(den):
        out_n = _ffi.new("int64_t *")
        out_d = _ffi.new("int64_t *")
        if int(_lib.py_frac_reduce(num, den, out_n, out_d)) == 0:
            return int(out_n[0]), int(out_d[0])
    g = _math.gcd(num, den)
    num //= g
    den //= g
    if den < 0:
        num = -num
        den = -den
    return num, den


def _parse_str(s: str) -> tuple[int, int]:
    m = _RATIONAL_FORMAT.match(s)
    if m is None:
        raise ValueError(f"Invalid literal for Fraction: {s!r}")
    num_s = m.group("num").replace("_", "")
    denom_s = m.group("denom")
    if denom_s is not None:
        if not num_s:
            raise ValueError(f"Invalid literal for Fraction: {s!r}")
        num = int(num_s)
        den = int(denom_s.replace("_", ""))
    else:
        frac_s = (m.group("frac") or "").replace("_", "")
        if not num_s and not frac_s:
            raise ValueError(f"Invalid literal for Fraction: {s!r}")
        digits = (num_s or "0") + frac_s
        num = int(digits)
        scale = len(frac_s)
        exp_s = m.group("exp")
        if exp_s is not None:
            exp = int(exp_s[1:].replace("_", "")) - scale
        else:
            exp = -scale
        if exp >= 0:
            num *= 10**exp
            den = 1
        else:
            den = 10 ** (-exp)
    if m.group("sign") == "-":
        num = -num
    return num, den


def _make_raw(num: int, den: int) -> Fraction:
    obj = object.__new__(Fraction)
    obj._numerator = num
    obj._denominator = den
    return obj


class Fraction(_numbers.Rational):
    """Exact rational number with canonical positive reduced denominator."""

    __slots__ = ("_numerator", "_denominator")

    def __new__(cls, numerator: Any = 0, denominator: Any = None):
        if denominator is None:
            if type(numerator) is int:
                return _make_raw(numerator, 1)
            if isinstance(numerator, Fraction):
                return numerator
            if isinstance(numerator, _numbers.Rational):
                return _make_raw(
                    *_reduce_pair(int(numerator.numerator), int(numerator.denominator))
                )
            if isinstance(numerator, float):
                n, d = numerator.as_integer_ratio()
                return _make_raw(n, d)
            if isinstance(numerator, _Decimal):
                n, d = numerator.as_integer_ratio()
                return _make_raw(*_reduce_pair(n, d))
            if isinstance(numerator, str):
                n, d = _parse_str(numerator)
                return _make_raw(*_reduce_pair(n, d))
            raise TypeError("argument should be a string or a Rational instance")

        if isinstance(numerator, _numbers.Rational) and isinstance(
            denominator, _numbers.Rational
        ):
            n1, d1 = int(numerator.numerator), int(numerator.denominator)
            n2, d2 = int(denominator.numerator), int(denominator.denominator)
            if d1 == 1 and d2 == 1:
                num, den = n1, n2
            else:
                num = n1 * d2
                den = d1 * n2
            return _make_raw(*_reduce_pair(num, den))
        raise TypeError("both arguments should be Rational instances")

    @classmethod
    def from_float(cls, f: float) -> Fraction:
        if isinstance(f, int):
            return cls(f)
        if not isinstance(f, float):
            raise TypeError(f"{cls.__name__}.from_float() only takes floats, not {f!r}")
        return cls(*f.as_integer_ratio())

    @classmethod
    def from_decimal(cls, dec: Any) -> Fraction:
        if isinstance(dec, int):
            return cls(dec)
        if not isinstance(dec, _Decimal):
            raise TypeError(
                f"{cls.__name__}.from_decimal() only takes Decimals, not {dec!r}"
            )
        return cls(*dec.as_integer_ratio())

    @property
    def numerator(self) -> int:
        return self._numerator

    @property
    def denominator(self) -> int:
        return self._denominator

    def as_integer_ratio(self) -> tuple[int, int]:
        return (self._numerator, self._denominator)

    def is_integer(self) -> bool:
        return self._denominator == 1

    def limit_denominator(self, max_denominator: int = 1_000_000) -> Fraction:
        if max_denominator < 1:
            raise ValueError("max_denominator should be at least 1")
        if self._denominator <= max_denominator:
            return self
        p0, q0, p1, q1 = 0, 1, 1, 0
        n, d = self._numerator, self._denominator
        while True:
            a = n // d
            q2 = q0 + a * q1
            if q2 > max_denominator:
                break
            p0, q0, p1, q1 = p1, q1, p0 + a * p1, q2
            n, d = d, n - a * d
        k = (max_denominator - q0) // q1
        if 2 * d * (q0 + k * q1) <= self._denominator:
            return _make_raw(p1, q1)
        return _make_raw(p0 + k * p1, q0 + k * q1)

    def _add_pair(self, n2: int, d2: int) -> Fraction:
        n1, d1 = self._numerator, self._denominator
        if (
            _in_i64_safe(n1)
            and _in_i64_safe(d1)
            and _in_i64_safe(n2)
            and _in_i64_safe(d2)
        ):
            out_n = _ffi.new("int64_t *")
            out_d = _ffi.new("int64_t *")
            if int(_lib.py_frac_add(n1, d1, n2, d2, out_n, out_d)) == 0:
                return _make_raw(int(out_n[0]), int(out_d[0]))
        if d1 == d2:
            return _make_raw(*_reduce_pair(n1 + n2, d1))
        return _make_raw(*_reduce_pair(n1 * d2 + n2 * d1, d1 * d2))

    def _mul_pair(self, n2: int, d2: int) -> Fraction:
        n1, d1 = self._numerator, self._denominator
        if (
            _in_i64_safe(n1)
            and _in_i64_safe(d1)
            and _in_i64_safe(n2)
            and _in_i64_safe(d2)
        ):
            out_n = _ffi.new("int64_t *")
            out_d = _ffi.new("int64_t *")
            if int(_lib.py_frac_mul(n1, d1, n2, d2, out_n, out_d)) == 0:
                return _make_raw(int(out_n[0]), int(out_d[0]))
        g1 = _math.gcd(n1, d2)
        g2 = _math.gcd(n2, d1)
        return _make_raw((n1 // g1) * (n2 // g2), (d1 // g2) * (d2 // g1))

    def __add__(self, other: Any):
        if isinstance(other, Fraction):
            return self._add_pair(other._numerator, other._denominator)
        if isinstance(other, int):
            return self._add_pair(other, 1)
        if isinstance(other, _numbers.Rational):
            return self._add_pair(int(other.numerator), int(other.denominator))
        if isinstance(other, float):
            return float(self) + other
        return NotImplemented

    def __radd__(self, other: Any):
        return self.__add__(other)

    def __sub__(self, other: Any):
        if isinstance(other, Fraction):
            return self._add_pair(-other._numerator, other._denominator)
        if isinstance(other, int):
            return self._add_pair(-other, 1)
        if isinstance(other, _numbers.Rational):
            return self._add_pair(-int(other.numerator), int(other.denominator))
        if isinstance(other, float):
            return float(self) - other
        return NotImplemented

    def __rsub__(self, other: Any):
        if isinstance(other, int):
            return _make_raw(other, 1)._add_pair(-self._numerator, self._denominator)
        if isinstance(other, _numbers.Rational):
            return _make_raw(int(other.numerator), int(other.denominator))._add_pair(
                -self._numerator, self._denominator
            )
        if isinstance(other, float):
            return other - float(self)
        return NotImplemented

    def __mul__(self, other: Any):
        if isinstance(other, Fraction):
            return self._mul_pair(other._numerator, other._denominator)
        if isinstance(other, int):
            return self._mul_pair(other, 1)
        if isinstance(other, _numbers.Rational):
            return self._mul_pair(int(other.numerator), int(other.denominator))
        if isinstance(other, float):
            return float(self) * other
        return NotImplemented

    def __rmul__(self, other: Any):
        return self.__mul__(other)

    def __truediv__(self, other: Any):
        if isinstance(other, Fraction):
            if other._numerator == 0:
                raise ZeroDivisionError(f"Fraction({self._numerator}, 0)")
            return self._mul_pair(other._denominator, other._numerator)
        if isinstance(other, int):
            if other == 0:
                raise ZeroDivisionError(f"Fraction({self._numerator}, 0)")
            return self._mul_pair(1, other)
        if isinstance(other, _numbers.Rational):
            on = int(other.numerator)
            od = int(other.denominator)
            if on == 0:
                raise ZeroDivisionError(f"Fraction({self._numerator}, 0)")
            return self._mul_pair(od, on)
        if isinstance(other, float):
            return float(self) / other
        return NotImplemented

    def __rtruediv__(self, other: Any):
        if self._numerator == 0:
            raise ZeroDivisionError(f"Fraction({other}, 0)")
        if isinstance(other, int):
            return _make_raw(other, 1)._mul_pair(self._denominator, self._numerator)
        if isinstance(other, _numbers.Rational):
            return _make_raw(int(other.numerator), int(other.denominator))._mul_pair(
                self._denominator, self._numerator
            )
        if isinstance(other, float):
            return other / float(self)
        return NotImplemented

    def __floordiv__(self, other: Any):
        if isinstance(other, Fraction):
            return (self._numerator * other._denominator) // (
                self._denominator * other._numerator
            )
        if isinstance(other, int):
            if other == 0:
                raise ZeroDivisionError("integer division or modulo by zero")
            return self._numerator // (self._denominator * other)
        if isinstance(other, _numbers.Rational):
            return (self._numerator * int(other.denominator)) // (
                self._denominator * int(other.numerator)
            )
        if isinstance(other, float):
            return float(self) // other
        return NotImplemented

    def __rfloordiv__(self, other: Any):
        if self._numerator == 0:
            raise ZeroDivisionError("integer division or modulo by zero")
        if isinstance(other, int):
            return (other * self._denominator) // self._numerator
        if isinstance(other, _numbers.Rational):
            return (int(other.numerator) * self._denominator) // (
                int(other.denominator) * self._numerator
            )
        if isinstance(other, float):
            return other // float(self)
        return NotImplemented

    def __mod__(self, other: Any) -> Any:
        if isinstance(other, Fraction):
            q = self // other
            return self - q * other
        if isinstance(other, int):
            q = self // other
            return self - q * other
        if isinstance(other, _numbers.Rational):
            o = Fraction(other)
            return self - (self // o) * o
        if isinstance(other, float):
            return float(self) % other
        return NotImplemented

    def __rmod__(self, other: Any):
        if isinstance(other, int):
            o = _make_raw(other, 1)
            return o - (o // self) * self
        if isinstance(other, _numbers.Rational):
            o = Fraction(other)
            return o - (o // self) * self
        if isinstance(other, float):
            return other % float(self)
        return NotImplemented

    def __divmod__(self, other: Any):
        q = self // other
        return (q, self - q * other)

    def __rdivmod__(self, other: Any):
        q = self.__rfloordiv__(other)
        if q is NotImplemented:
            return NotImplemented
        return (q, self.__rmod__(other))

    def __pow__(self, exponent: Any):
        if isinstance(exponent, _numbers.Rational):
            if exponent.denominator == 1:
                exp = int(exponent.numerator)
                if exp >= 0:
                    return _make_raw(self._numerator**exp, self._denominator**exp)
                if self._numerator == 0:
                    raise ZeroDivisionError("0.0 cannot be raised to a negative power")
                p = -exp
                num = self._denominator**p
                den = self._numerator**p
                if den < 0:
                    num = -num
                    den = -den
                return _make_raw(num, den)
            return float(self) ** float(exponent)
        if isinstance(exponent, float):
            return float(self) ** exponent
        return NotImplemented

    def __rpow__(self, base: Any):
        if self._denominator == 1 and isinstance(base, int):
            exp = self._numerator
            if exp >= 0:
                return _make_raw(base**exp, 1)
            if base == 0:
                raise ZeroDivisionError("0.0 cannot be raised to a negative power")
            return _make_raw(*_reduce_pair(1, base ** (-exp)))
        return float(base) ** float(self)

    def __pos__(self) -> Fraction:
        return self

    def __neg__(self) -> Fraction:
        return _make_raw(-self._numerator, self._denominator)

    def __abs__(self) -> Fraction:
        if self._numerator < 0:
            return _make_raw(-self._numerator, self._denominator)
        return self

    def __bool__(self) -> bool:
        return self._numerator != 0

    def __int__(self) -> int:
        return self.__trunc__()

    def __trunc__(self) -> int:
        if self._numerator < 0:
            return -((-self._numerator) // self._denominator)
        return self._numerator // self._denominator

    def __floor__(self) -> int:
        return self._numerator // self._denominator

    def __ceil__(self) -> int:
        return -((-self._numerator) // self._denominator)

    def __round__(self, ndigits: int | None = None) -> Any:  # type: ignore[override]
        if ndigits is None:
            floor_v, rem = divmod(self._numerator, self._denominator)
            if rem * 2 < self._denominator:
                return floor_v
            if rem * 2 > self._denominator:
                return floor_v + 1
            return floor_v if floor_v % 2 == 0 else floor_v + 1
        shift = 10 ** abs(ndigits)
        if ndigits > 0:
            return _make_raw(round(self * shift), shift)
        return _make_raw(round(self / shift) * shift, 1)

    def __float__(self) -> float:
        return self._numerator / self._denominator

    def _cmp_ratio(self, n2: int, d2: int) -> int:
        lhs = self._numerator * d2
        rhs = n2 * self._denominator
        if lhs < rhs:
            return -1
        if lhs > rhs:
            return 1
        return 0

    def _richcmp(self, other: Any, op: Any):
        if isinstance(other, Fraction):
            return op(self._cmp_ratio(other._numerator, other._denominator), 0)
        if isinstance(other, int):
            return op(self._cmp_ratio(other, 1), 0)
        if isinstance(other, _numbers.Rational):
            return op(self._cmp_ratio(int(other.numerator), int(other.denominator)), 0)
        if isinstance(other, float):
            if _math.isnan(other):
                return op is _operator.ne
            if _math.isinf(other):
                return op(0.0, other)
            n, d = other.as_integer_ratio()
            return op(self._cmp_ratio(n, d), 0)
        return NotImplemented

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Fraction):
            return (
                self._numerator == other._numerator
                and self._denominator == other._denominator
            )
        if isinstance(other, int):
            return self._denominator == 1 and self._numerator == other
        if isinstance(other, _numbers.Rational):
            return self._numerator == int(other.numerator) and self._denominator == int(
                other.denominator
            )
        if isinstance(other, float):
            if not _math.isfinite(other):
                return False
            n, d = other.as_integer_ratio()
            return self._numerator == n and self._denominator == d
        return NotImplemented

    def __lt__(self, other: Any):
        return self._richcmp(other, _operator.lt)

    def __le__(self, other: Any):
        return self._richcmp(other, _operator.le)

    def __gt__(self, other: Any):
        return self._richcmp(other, _operator.gt)

    def __ge__(self, other: Any):
        return self._richcmp(other, _operator.ge)

    def __hash__(self) -> int:  # type: ignore[override]
        dinv = pow(self._denominator, _HASH_MODULUS - 2, _HASH_MODULUS)
        if not dinv:
            hash_ = _HASH_INF
        else:
            hash_ = (abs(self._numerator) * dinv) % _HASH_MODULUS
        result = hash_ if self._numerator >= 0 else -hash_
        return -2 if result == -1 else result

    def __str__(self) -> str:
        if self._denominator == 1:
            return str(self._numerator)
        return f"{self._numerator}/{self._denominator}"

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self._numerator}, {self._denominator})"
