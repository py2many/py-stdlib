"""Verified high-precision base-10 Decimal arithmetic backed by Rust/Static Python."""

from __future__ import annotations

from collections import namedtuple
from contextlib import contextmanager
import math as _math
import re as _re
import sys as _sys
from typing import Any

from stdlib._cffi_util import load_rust_ffi

_CDEF = """
    int64_t py_dec_pow10(int64_t exp);
    int64_t py_dec_round_half_even(int64_t num, int64_t den);
    int64_t py_dec_round_half_up(int64_t num, int64_t den);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_I64_MAX = (1 << 63) - 1
_I64_MIN_SAFE = -_I64_MAX
_HASH_MODULUS = _sys.hash_info.modulus
_HASH_INF = _sys.hash_info.inf
_HASH_NAN = hash(float("nan"))

ROUND_HALF_EVEN = "ROUND_HALF_EVEN"
ROUND_HALF_UP = "ROUND_HALF_UP"
ROUND_HALF_DOWN = "ROUND_HALF_DOWN"
ROUND_DOWN = "ROUND_DOWN"
ROUND_UP = "ROUND_UP"
ROUND_FLOOR = "ROUND_FLOOR"
ROUND_CEILING = "ROUND_CEILING"


class DecimalException(ArithmeticError):
    """Base exception class for decimal operations."""


class InvalidOperation(DecimalException):
    """Raised when an invalid decimal operation occurs."""


class DivisionByZero(DecimalException, ZeroDivisionError):
    """Raised when dividing a non-zero Decimal by zero."""


DecimalTuple = namedtuple("DecimalTuple", ["sign", "digits", "exponent"])


class Context:
    """Minimal Decimal arithmetic context."""

    def __init__(self, prec: int = 28, rounding: str = ROUND_HALF_EVEN):
        self.prec = prec
        self.rounding = rounding

    def copy(self) -> Context:
        return Context(prec=self.prec, rounding=self.rounding)


_CURRENT_CONTEXT = Context()


def getcontext() -> Context:
    return _CURRENT_CONTEXT


def setcontext(context: Context) -> None:
    global _CURRENT_CONTEXT
    _CURRENT_CONTEXT = context


@contextmanager
def localcontext(ctx: Context | None = None):
    global _CURRENT_CONTEXT
    old = _CURRENT_CONTEXT
    _CURRENT_CONTEXT = old.copy() if ctx is None else ctx.copy()
    try:
        yield _CURRENT_CONTEXT
    finally:
        _CURRENT_CONTEXT = old


_DEC_RE = _re.compile(
    r"""
    \A\s*
    (?P<sign>[-+]?)
    (?:
        (?P<int>\d+)(?:\.(?P<frac>\d*))?
        |
        \.(?P<onlyfrac>\d+)
    )
    (?:[eE](?P<exp>[-+]?\d+))?
    \s*\Z
    """,
    _re.VERBOSE,
)

_INF_RE = _re.compile(r"\A\s*(?P<sign>[-+]?)(?:inf|infinity)\s*\Z", _re.IGNORECASE)
_NAN_RE = _re.compile(
    r"\A\s*(?P<sign>[-+]?)(?P<sig>s?)nan(?P<diag>\d*)\s*\Z", _re.IGNORECASE
)


def _pow10(n: int) -> int:
    if 0 <= n <= 18:
        return int(_lib.py_dec_pow10(n))
    return 10**n


def _round_div(num: int, den: int, sign: int, rounding: str) -> int:
    """Round signed rational `(-1)^sign * num / den` (num >= 0, den > 0) to int magnitude."""
    if den <= 0:
        raise InvalidOperation("invalid denominator in rounding")
    if num == 0:
        return 0
    if (
        rounding in (ROUND_HALF_EVEN, ROUND_HALF_UP)
        and num <= _I64_MAX
        and den <= _I64_MAX
    ):
        signed_num = -num if sign else num
        if rounding == ROUND_HALF_EVEN:
            return abs(int(_lib.py_dec_round_half_even(signed_num, den)))
        return abs(int(_lib.py_dec_round_half_up(signed_num, den)))

    q, r = divmod(num, den)
    if r == 0:
        return q
    twice_r = r * 2
    if rounding == ROUND_DOWN:
        return q
    if rounding == ROUND_UP:
        return q + 1
    if rounding == ROUND_FLOOR:
        return q + 1 if sign else q
    if rounding == ROUND_CEILING:
        return q if sign else q + 1
    if rounding == ROUND_HALF_UP:
        return q + 1 if twice_r >= den else q
    if rounding == ROUND_HALF_DOWN:
        return q + 1 if twice_r > den else q
    if rounding == ROUND_HALF_EVEN:
        if twice_r > den:
            return q + 1
        if twice_r < den:
            return q
        return q + 1 if (q & 1) else q
    raise ValueError(f"Unknown rounding mode: {rounding!r}")


def _make_dec(sign: int, coeff: int, exp: int, special: str | None = None) -> Decimal:
    obj = object.__new__(Decimal)
    obj._sign = 1 if sign else 0
    obj._int = coeff
    obj._exp = exp
    obj._special = special
    return obj


def _round_to_prec(
    sign: int, coeff: int, exp: int, prec: int, rounding: str
) -> Decimal:
    if coeff == 0:
        return _make_dec(sign, 0, exp)
    digits = len(str(coeff))
    if digits <= prec:
        return _make_dec(sign, coeff, exp)
    drop = digits - prec
    scale = _pow10(drop)
    rounded = _round_div(coeff, scale, sign, rounding)
    new_exp = exp + drop
    # Rounding might carry into an extra digit (e.g. 999 -> 1000)
    if len(str(rounded)) > prec:
        rounded //= 10
        new_exp += 1
    return _make_dec(sign, rounded, new_exp)


def _to_decimal(value: Any) -> Decimal:
    if isinstance(value, Decimal):
        return value
    if type(value) is int:
        return Decimal(value)
    return NotImplemented


def _parse_dec_str(s: str) -> Decimal:
    cleaned = s.replace("_", "")
    im = _INF_RE.match(cleaned)
    if im:
        sign = 1 if im.group("sign") == "-" else 0
        return _make_dec(sign, 0, 0, "Inf")
    nm = _NAN_RE.match(cleaned)
    if nm:
        sign = 1 if nm.group("sign") == "-" else 0
        special = "sNaN" if nm.group("sig") else "NaN"
        diag = int(nm.group("diag")) if nm.group("diag") else 0
        return _make_dec(sign, diag, 0, special)
    m = _DEC_RE.match(cleaned)
    if m is None:
        raise InvalidOperation(f"Invalid literal for Decimal: {s!r}")
    sign = 1 if m.group("sign") == "-" else 0
    if m.group("onlyfrac") is not None:
        frac = m.group("onlyfrac")
        digits = frac
        exp = -len(frac)
    else:
        int_part = m.group("int")
        frac = m.group("frac") or ""
        digits = int_part + frac
        exp = -len(frac)
    exp_s = m.group("exp")
    if exp_s is not None:
        exp += int(exp_s)
    coeff = int(digits)
    return _make_dec(sign, coeff, exp)


def _from_tuple(t: tuple[Any, ...]) -> Decimal:
    if len(t) != 3:
        raise ValueError("argument must be a sequence of length 3")
    sign, digits, exp = t
    if sign not in (0, 1):
        raise ValueError("sign must be an integer with the value 0 or 1")
    if exp == "F":
        return _make_dec(sign, 0, 0, "Inf")
    if exp == "n":
        payload = int("".join(str(d) for d in digits)) if digits else 0
        return _make_dec(sign, payload, 0, "NaN")
    if exp == "N":
        payload = int("".join(str(d) for d in digits)) if digits else 0
        return _make_dec(sign, payload, 0, "sNaN")
    if not isinstance(exp, int):
        raise ValueError("exponent must be an integer or 'n', 'N', 'F'")
    if not digits:
        coeff = 0
    else:
        for d in digits:
            if not isinstance(d, int) or d < 0 or d > 9:
                raise ValueError("digits must contain integers in range(10)")
        coeff = int("".join(str(d) for d in digits))
    return _make_dec(sign, coeff, exp)


class Decimal:
    """High-precision base-10 floating point number."""

    __slots__ = ("_sign", "_int", "_exp", "_special")

    def __new__(cls, value: Any = "0"):
        if isinstance(value, Decimal):
            return value
        if isinstance(value, int):
            if value < 0:
                return _make_dec(1, -value, 0)
            return _make_dec(0, value, 0)
        if isinstance(value, str):
            return _parse_dec_str(value)
        if isinstance(value, tuple):
            return _from_tuple(value)
        if isinstance(value, float):
            if _math.isnan(value):
                return _make_dec(
                    1 if _math.copysign(1.0, value) < 0 else 0, 0, 0, "NaN"
                )
            if _math.isinf(value):
                return _make_dec(1 if value < 0 else 0, 0, 0, "Inf")
            sign = 1 if _math.copysign(1.0, value) < 0 else 0
            n, d = abs(value).as_integer_ratio()
            # d is a power of 2: d = 2^k, so n / 2^k = n * 5^k * 10^(-k)
            k = d.bit_length() - 1
            return _make_dec(sign, n * (5**k), -k)
        raise TypeError(
            f"conversion from {type(value).__name__} to Decimal is not supported"
        )

    def is_nan(self) -> bool:
        return self._special in ("NaN", "sNaN")

    def is_infinite(self) -> bool:
        return self._special == "Inf"

    def is_finite(self) -> bool:
        return self._special is None

    def is_signed(self) -> bool:
        return self._sign == 1

    def is_zero(self) -> bool:
        return self._special is None and self._int == 0

    def as_tuple(self) -> DecimalTuple:
        if self._special == "Inf":
            return DecimalTuple(self._sign, (0,), "F")
        if self._special == "NaN":
            digits = tuple(int(c) for c in str(self._int)) if self._int else ()
            return DecimalTuple(self._sign, digits, "n")
        if self._special == "sNaN":
            digits = tuple(int(c) for c in str(self._int)) if self._int else ()
            return DecimalTuple(self._sign, digits, "N")
        digits = tuple(int(c) for c in str(self._int))
        return DecimalTuple(self._sign, digits, self._exp)

    def as_integer_ratio(self) -> tuple[int, int]:
        if self.is_nan():
            raise ValueError("cannot convert NaN to integer ratio")
        if self.is_infinite():
            raise OverflowError("cannot convert Infinity to integer ratio")
        if self._int == 0:
            return (0, 1)
        num = -self._int if self._sign else self._int
        if self._exp >= 0:
            return (num * _pow10(self._exp), 1)
        den = _pow10(-self._exp)
        g = _math.gcd(num, den)
        return (num // g, den // g)

    def _signed_int(self) -> int:
        return -self._int if self._sign else self._int

    def _handle_special_binop(self, other: Decimal) -> Decimal | None:
        if self._special == "sNaN" or other._special == "sNaN":
            raise InvalidOperation("signaling NaN")
        if self.is_nan():
            return _make_dec(self._sign, self._int, 0, "NaN")
        if other.is_nan():
            return _make_dec(other._sign, other._int, 0, "NaN")
        return None

    def __pos__(self) -> Decimal:
        if self._special == "sNaN":
            raise InvalidOperation("signaling NaN")
        if self.is_nan():
            return _make_dec(self._sign, self._int, 0, "NaN")
        if self.is_zero():
            return _make_dec(0, 0, self._exp)
        return self

    def __neg__(self) -> Decimal:
        if self._special == "sNaN":
            raise InvalidOperation("signaling NaN")
        if self.is_nan():
            return _make_dec(self._sign, self._int, 0, "NaN")
        if self.is_zero():
            return _make_dec(0, 0, self._exp)
        return _make_dec(1 - self._sign, self._int, self._exp, self._special)

    def __abs__(self) -> Decimal:
        if self._special == "sNaN":
            raise InvalidOperation("signaling NaN")
        if self.is_nan():
            return _make_dec(self._sign, self._int, 0, "NaN")
        return _make_dec(0, self._int, self._exp, self._special)

    def __add__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        spec = self._handle_special_binop(o)
        if spec is not None:
            return spec
        if self.is_infinite() and o.is_infinite():
            if self._sign != o._sign:
                raise InvalidOperation("Infinity - Infinity")
            return _make_dec(self._sign, 0, 0, "Inf")
        if self.is_infinite():
            return self
        if o.is_infinite():
            return o
        ctx = getcontext()
        target_exp = min(self._exp, o._exp)
        a = self._signed_int() * _pow10(self._exp - target_exp)
        b = o._signed_int() * _pow10(o._exp - target_exp)
        total = a + b
        if total == 0:
            sign = (
                1
                if (ctx.rounding == ROUND_FLOOR and self._sign != o._sign)
                else (self._sign & o._sign)
            )
            return _make_dec(sign, 0, target_exp)
        sign = 1 if total < 0 else 0
        return _round_to_prec(sign, abs(total), target_exp, ctx.prec, ctx.rounding)

    def __radd__(self, other: Any):
        return self.__add__(other)

    def __sub__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        if o._special == "sNaN":
            raise InvalidOperation("signaling NaN")
        if o.is_nan():
            return _make_dec(o._sign, o._int, 0, "NaN")
        return self.__add__(_make_dec(1 - o._sign, o._int, o._exp, o._special))

    def __rsub__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        return o.__sub__(self)

    def __mul__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        spec = self._handle_special_binop(o)
        if spec is not None:
            return spec
        res_sign = self._sign ^ o._sign
        if self.is_infinite() or o.is_infinite():
            if self.is_zero() or o.is_zero():
                raise InvalidOperation("Infinity * 0")
            return _make_dec(res_sign, 0, 0, "Inf")
        ctx = getcontext()
        coeff = self._int * o._int
        exp = self._exp + o._exp
        return _round_to_prec(res_sign, coeff, exp, ctx.prec, ctx.rounding)

    def __rmul__(self, other: Any):
        return self.__mul__(other)

    def __truediv__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        spec = self._handle_special_binop(o)
        if spec is not None:
            return spec
        res_sign = self._sign ^ o._sign
        if self.is_infinite() and o.is_infinite():
            raise InvalidOperation("Infinity / Infinity")
        if o.is_zero():
            if self.is_zero():
                raise InvalidOperation("0 / 0")
            raise DivisionByZero("division by zero")
        if self.is_infinite():
            return _make_dec(res_sign, 0, 0, "Inf")
        if o.is_infinite():
            return _make_dec(res_sign, 0, 0)
        if self.is_zero():
            return _make_dec(res_sign, 0, self._exp - o._exp)

        ctx = getcontext()
        ideal_exp = self._exp - o._exp
        # Scale numerator so quotient has at least ctx.prec significant digits
        a_len = len(str(self._int))
        b_len = len(str(o._int))
        shift = max(0, ctx.prec - (a_len - b_len) + 2)
        num = self._int * _pow10(shift)
        den = o._int
        exp = ideal_exp - shift

        q, r = divmod(num, den)
        # Try to keep exact trailing zeros trimmed down to ideal_exp
        if r == 0:
            while exp < ideal_exp and q % 10 == 0:
                q //= 10
                exp += 1
            return _round_to_prec(res_sign, q, exp, ctx.prec, ctx.rounding)

        q_len = len(str(q))
        if q_len > ctx.prec:
            drop = q_len - ctx.prec
            scale = _pow10(drop)
            # Include exact remainder r in the rounding decision
            exact_num = num
            exact_den = den * scale
            rounded = _round_div(exact_num, exact_den, res_sign, ctx.rounding)
            new_exp = exp + drop
            if len(str(rounded)) > ctx.prec:
                rounded //= 10
                new_exp += 1
            return _make_dec(res_sign, rounded, new_exp)
        return _make_dec(res_sign, q, exp)

    def __rtruediv__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        return o.__truediv__(self)

    def _int_div_mod(self, other: Decimal) -> tuple[Decimal, Decimal]:
        spec = self._handle_special_binop(other)
        if spec is not None:
            raise InvalidOperation("NaN in integer division")
        if other.is_zero():
            if self.is_zero():
                raise InvalidOperation("0 // 0")
            raise DivisionByZero("division by zero")
        if self.is_infinite():
            if other.is_infinite():
                raise InvalidOperation("Infinity // Infinity")
            return (
                _make_dec(self._sign ^ other._sign, 0, 0, "Inf"),
                _make_dec(self._sign, 0, 0, "NaN"),
            )
        if other.is_infinite():
            return (_make_dec(self._sign ^ other._sign, 0, 0), self)
        min_exp = min(self._exp, other._exp)
        a = self._int * _pow10(self._exp - min_exp)
        b = other._int * _pow10(other._exp - min_exp)
        q, r = divmod(a, b)
        q_dec = _make_dec(self._sign ^ other._sign, q, 0)
        r_dec = _make_dec(self._sign, r, min_exp)
        return q_dec, r_dec

    def __floordiv__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        q, _ = self._int_div_mod(o)
        return q

    def __rfloordiv__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        return o.__floordiv__(self)

    def __mod__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        _, r = self._int_div_mod(o)
        return r

    def __rmod__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        return o.__mod__(self)

    def __divmod__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        return self._int_div_mod(o)

    def __rdivmod__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        return o._int_div_mod(self)

    def quantize(self, exp: Any, rounding: str | None = None) -> Decimal:
        target = _to_decimal(exp)
        if target is NotImplemented:
            raise TypeError("quantize argument must be a Decimal or int")
        if self._special == "sNaN" or target._special == "sNaN":
            raise InvalidOperation("signaling NaN")
        if self.is_nan():
            return _make_dec(self._sign, self._int, 0, "NaN")
        if target.is_nan():
            return _make_dec(target._sign, target._int, 0, "NaN")
        if self.is_infinite() or target.is_infinite():
            if self.is_infinite() and target.is_infinite():
                return self
            raise InvalidOperation("quantize with mismatched Infinity")

        mode = getcontext().rounding if rounding is None else rounding
        target_exp = target._exp
        if self._exp == target_exp:
            return self
        if self._exp > target_exp:
            scale = _pow10(self._exp - target_exp)
            return _make_dec(self._sign, self._int * scale, target_exp)
        scale = _pow10(target_exp - self._exp)
        rounded = _round_div(self._int, scale, self._sign, mode)
        return _make_dec(self._sign, rounded, target_exp)

    def normalize(self) -> Decimal:
        if self._special == "sNaN":
            raise InvalidOperation("signaling NaN")
        if self._special is not None:
            return self
        if self._int == 0:
            return _make_dec(self._sign, 0, 0)
        coeff = self._int
        exp = self._exp
        while coeff % 10 == 0:
            coeff //= 10
            exp += 1
        ctx = getcontext()
        return _round_to_prec(self._sign, coeff, exp, ctx.prec, ctx.rounding)

    def sqrt(self) -> Decimal:
        if self._special == "sNaN":
            raise InvalidOperation("signaling NaN")
        if self.is_nan():
            return self
        if self._sign == 1 and not self.is_zero():
            raise InvalidOperation("sqrt of negative Decimal")
        if self.is_infinite() or self.is_zero():
            return self
        ctx = getcontext()
        prec = ctx.prec
        exp = self._exp
        shift = 2 * prec + 4
        if (exp - shift) % 2 != 0:
            shift += 1
        scaled = self._int * _pow10(shift)
        root = _math.isqrt(scaled)
        res_exp = (exp - shift) // 2
        if root * root == scaled:
            while res_exp < exp // 2 and root % 10 == 0:
                root //= 10
                res_exp += 1
            return _round_to_prec(0, root, res_exp, prec, ctx.rounding)
        return _round_to_prec(0, root, res_exp, prec, ctx.rounding)

    def _compare_numeric(self, other: Decimal) -> int:
        if self.is_infinite() and other.is_infinite():
            if self._sign == other._sign:
                return 0
            return -1 if self._sign else 1
        if self.is_infinite():
            return -1 if self._sign else 1
        if other.is_infinite():
            return 1 if other._sign else -1
        if self.is_zero() and other.is_zero():
            return 0
        if self.is_zero():
            return 1 if other._sign else -1
        if other.is_zero():
            return -1 if self._sign else 1
        if self._sign != other._sign:
            return -1 if self._sign else 1
        # Same sign, both non-zero
        min_exp = min(self._exp, other._exp)
        a = self._signed_int() * _pow10(self._exp - min_exp)
        b = other._signed_int() * _pow10(other._exp - min_exp)
        if a < b:
            return -1
        if a > b:
            return 1
        return 0

    def __eq__(self, other: object) -> bool:
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        if self.is_nan() or o.is_nan():
            return False
        return self._compare_numeric(o) == 0

    def __lt__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        if self.is_nan() or o.is_nan():
            raise InvalidOperation("comparison involving NaN")
        return self._compare_numeric(o) < 0

    def __le__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        if self.is_nan() or o.is_nan():
            raise InvalidOperation("comparison involving NaN")
        return self._compare_numeric(o) <= 0

    def __gt__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        if self.is_nan() or o.is_nan():
            raise InvalidOperation("comparison involving NaN")
        return self._compare_numeric(o) > 0

    def __ge__(self, other: Any):
        o = _to_decimal(other)
        if o is NotImplemented:
            return NotImplemented
        if self.is_nan() or o.is_nan():
            raise InvalidOperation("comparison involving NaN")
        return self._compare_numeric(o) >= 0

    def __bool__(self) -> bool:
        if self._special == "sNaN":
            raise InvalidOperation("signaling NaN")
        return not self.is_zero()

    def __int__(self) -> int:
        if self.is_nan():
            raise ValueError("cannot convert NaN to integer")
        if self.is_infinite():
            raise OverflowError("cannot convert Infinity to integer")
        if self._exp >= 0:
            mag = self._int * _pow10(self._exp)
        else:
            mag = self._int // _pow10(-self._exp)
        return -mag if self._sign else mag

    def __float__(self) -> float:
        return float(str(self))

    def __hash__(self) -> int:
        if self._special == "Inf":
            return -_HASH_INF if self._sign else _HASH_INF
        if self.is_nan():
            if self._special == "sNaN":
                raise TypeError("Cannot hash a signaling NaN value")
            return _HASH_NAN
        if self._exp >= 0:
            h = (self._int * pow(10, self._exp, _HASH_MODULUS)) % _HASH_MODULUS
        else:
            den_inv = pow(
                pow(10, -self._exp, _HASH_MODULUS), _HASH_MODULUS - 2, _HASH_MODULUS
            )
            h = (self._int * den_inv) % _HASH_MODULUS
        res = -h if self._sign else h
        return -2 if res == -1 else res

    def __str__(self) -> str:
        prefix = "-" if self._sign else ""
        if self._special == "Inf":
            return f"{prefix}Infinity"
        if self._special == "NaN":
            diag = str(self._int) if self._int else ""
            return f"{prefix}NaN{diag}"
        if self._special == "sNaN":
            diag = str(self._int) if self._int else ""
            return f"{prefix}sNaN{diag}"

        digits = str(self._int)
        exp = self._exp
        adj_exp = exp + len(digits) - 1
        if exp <= 0 and adj_exp >= -6:
            if exp == 0:
                return f"{prefix}{digits}"
            point = len(digits) + exp
            if point > 0:
                return f"{prefix}{digits[:point]}.{digits[point:]}"
            return f"{prefix}0.{'0' * (-point)}{digits}"
        if len(digits) == 1:
            coeff_s = digits
        else:
            coeff_s = f"{digits[0]}.{digits[1:]}"
        return f"{prefix}{coeff_s}E{adj_exp:+d}"

    def __repr__(self) -> str:
        return f"Decimal('{self}')"
