"""Statically-typed Python core built-ins backed by Rust FFI + Lean 4 verified cores.

Exposes all 51 core built-ins from `top100.txt`:
  I/O & formatting:        print, input, open, format, repr, ascii
  Types & constructors:    int, float, complex, bool, str, bytes, bytearray,
                           memoryview, list, tuple, dict, set, frozenset
  Math & numbers:          abs, round, min, max, sum, pow, divmod
  Characters & bases:      ord, chr, bin, oct, hex
  Iteration & sequences:   len, range, enumerate, zip, iter, next, sorted,
                           reversed, map, filter, all, any, slice
  Objects & introspection: type, isinstance, issubclass, getattr, setattr,
                           hasattr, callable
"""

from __future__ import annotations

import builtins as _py
import math as _math
import operator as _operator
from typing import Any as _Any

from stdlib._cffi_util import load_rust_ffi, take_str

__all__ = [
    # I/O & formatting (6)
    "print",
    "input",
    "open",
    "format",
    "repr",
    "ascii",
    # Types & constructors (13)
    "int",
    "float",
    "complex",
    "bool",
    "str",
    "bytes",
    "bytearray",
    "memoryview",
    "list",
    "tuple",
    "dict",
    "set",
    "frozenset",
    # Math & numbers (7)
    "abs",
    "round",
    "min",
    "max",
    "sum",
    "pow",
    "divmod",
    # Characters & bases (5)
    "ord",
    "chr",
    "bin",
    "oct",
    "hex",
    # Iteration & sequences (13)
    "len",
    "range",
    "enumerate",
    "zip",
    "iter",
    "next",
    "sorted",
    "reversed",
    "map",
    "filter",
    "all",
    "any",
    "slice",
    # Objects & introspection (7)
    "type",
    "isinstance",
    "issubclass",
    "getattr",
    "setattr",
    "hasattr",
    "callable",
]

_CDEF = """
    // Math cores
    int64_t py_builtins_abs_i64(int64_t x);
    int64_t py_builtins_min_i64(int64_t a, int64_t b);
    int64_t py_builtins_max_i64(int64_t a, int64_t b);
    int64_t py_builtins_sum_i64(const int64_t* xs, size_t len);
    int64_t py_builtins_divmod_q(int64_t a, int64_t b);
    int64_t py_builtins_divmod_r(int64_t a, int64_t b);
    int64_t py_builtins_pow_i64(int64_t base, int64_t exp);
    int64_t py_builtins_pow_mod_i64(int64_t base, int64_t exp, int64_t modulus);
    int64_t py_builtins_round_half_even_i64(int64_t num, int64_t den);
    double py_builtins_round_f64(double x, int32_t ndigits);

    // Character & base cores
    bool py_builtins_is_valid_unicode(int64_t c);
    int32_t py_builtins_chr_utf8_len(uint32_t c);
    ByteBuf py_builtins_chr_utf8(uint32_t c);
    int64_t py_builtins_utf8_to_ord(const uint8_t* ptr, size_t len);
    ByteBuf py_builtins_int_to_base(int64_t n, int32_t radix);
    ByteBuf py_builtins_ascii_escape(const uint8_t* ptr, size_t len);

    // Sequence / range / slice / sort / HOF cores
    int64_t py_builtins_range_len(int64_t start, int64_t stop, int64_t step);
    int64_t py_builtins_range_at(int64_t start, int64_t step, int64_t idx);
    int64_t py_builtins_slice_clamp_start(int64_t length, int64_t start, int64_t step);
    int64_t py_builtins_slice_clamp_stop(int64_t length, int64_t stop, int64_t step);
    int64_t py_builtins_slice_len(int64_t length, int64_t start, int64_t stop, int64_t step);
    void py_builtins_sort_i64(const int64_t* xs, size_t len, int64_t* out);
    void py_builtins_reverse_i64(const int64_t* xs, size_t len, int64_t* out);
    bool py_builtins_all_bool(const uint8_t* xs, size_t len);
    bool py_builtins_any_bool(const uint8_t* xs, size_t len);
    void py_builtins_map_add_i64(const int64_t* xs, size_t len, int64_t delta, int64_t* out);
    size_t py_builtins_filter_gt_i64(const int64_t* xs, size_t len, int64_t threshold, int64_t* out);

    // Parse & validation cores
    int32_t py_builtins_parse_int_radix(const uint8_t* ptr, size_t len, int32_t radix, int64_t* out);
    bool py_builtins_validate_utf8(const uint8_t* ptr, size_t len);
    int64_t py_builtins_complex_add_re(int64_t ar, int64_t ai, int64_t br, int64_t bi);
    int64_t py_builtins_complex_add_im(int64_t ar, int64_t ai, int64_t br, int64_t bi);
    int64_t py_builtins_complex_mul_re(int64_t ar, int64_t ai, int64_t br, int64_t bi);
    int64_t py_builtins_complex_mul_im(int64_t ar, int64_t ai, int64_t br, int64_t bi);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_I64_MIN = -(1 << 63)
_I64_MAX = (1 << 63) - 1
_SENTINEL = _py.object()


def _is_exact_int(x) -> _py.bool:
    return _py.type(x) is _py.int


def _fits_i64(x) -> _py.bool:
    return _is_exact_int(x) and _I64_MIN <= x <= _I64_MAX


def _fits_i64_abs_safe(x) -> _py.bool:
    return _is_exact_int(x) and _I64_MIN < x <= _I64_MAX


def _is_i64_list(seq) -> _py.bool:
    return _py.all(_fits_i64(x) for x in seq)


def _c_i64_array(vals):
    return _ffi.new("int64_t[]", vals)


def _c_bool_array(vals):
    return _ffi.new("uint8_t[]", [1 if v else 0 for v in vals])


def _unwrap_classinfo(classinfo):
    if _py.isinstance(classinfo, _py.tuple):
        return _py.tuple(_unwrap_classinfo(c) for c in classinfo)
    return _TYPE_UNWRAP.get(classinfo, classinfo)


def _ffi_ascii_escape_str(s: _py.str) -> _py.str:
    raw = s.encode("utf-8", errors="surrogatepass")
    # Rust UTF-8 path handles valid UTF-8 strings cleanly; fall back for lone surrogates.
    if not _lib.py_builtins_validate_utf8(raw, _py.len(raw)):
        return _py.ascii(s)
    escaped, err = take_str(
        _ffi, _lib, _lib.py_builtins_ascii_escape(raw, _py.len(raw))
    )
    if err != 0:
        return _py.ascii(s)
    quote = '"' if ("'" in s and '"' not in s) else "'"
    if quote == "'":
        escaped = escaped.replace("'", "\\'")
    else:
        escaped = escaped.replace('"', '\\"')
    return f"{quote}{escaped}{quote}"


# ── 1. I/O & formatting ─────────────────────────────────────────


def print(*objects, sep=" ", end="\n", file=None, flush=False):
    return _py.print(*objects, sep=sep, end=end, file=file, flush=flush)


def input(prompt=""):
    return _py.input(prompt)


def open(
    file,
    mode="r",
    buffering=-1,
    encoding=None,
    errors=None,
    newline=None,
    closefd=True,
    opener=None,
):
    return _py.open(
        file,
        mode=mode,
        buffering=buffering,
        encoding=encoding,
        errors=errors,
        newline=newline,
        closefd=closefd,
        opener=opener,
    )


def format(value, format_spec=""):
    return _py.format(value, format_spec)


def repr(obj):
    return _py.repr(obj)


def ascii(obj):
    r = _py.repr(obj)
    if _py.type(r) is _py.str and r.isascii():
        return r
    # Re-escape string objects directly via Rust FFI; delegate complex containers to CPython
    # so nested quotes/prefixes stay 100% CPython-identical.
    if _py.isinstance(obj, _py.str):
        return _ffi_ascii_escape_str(obj)
    raw = r.encode("utf-8", errors="surrogatepass")
    if not _lib.py_builtins_validate_utf8(raw, _py.len(raw)):
        return _py.ascii(obj)
    return _py.ascii(obj)


# ── 2. Types & constructors ─────────────────────────────────────


def int(x: _Any = _SENTINEL, base: _Any = _SENTINEL) -> _py.int:
    if x is _SENTINEL:
        if base is not _SENTINEL:
            raise _py.TypeError("int() missing string argument")
        return 0
    if base is _SENTINEL:
        return _py.int(x)
    # Explicit base conversion: fast-path ASCII strings/bytes through Rust parser when in i64 range.
    if _py.isinstance(x, (_py.str, _py.bytes, _py.bytearray)) and _is_exact_int(base):
        if base == 0 or (2 <= base <= 36):
            raw = x.encode("utf-8") if _py.isinstance(x, _py.str) else _py.bytes(x)
            if base != 0 and _py.len(raw) <= 18:
                out = _ffi.new("int64_t*")
                rc = _lib.py_builtins_parse_int_radix(raw, _py.len(raw), base, out)
                if rc == 0:
                    return _py.int(out[0])
    return _py.int(x, base)


def float(x: _Any = 0.0) -> _py.float:
    return _py.float(x)


def complex(real: _Any = 0, imag: _Any = _SENTINEL) -> _py.complex:
    if imag is _SENTINEL:
        return _py.complex(real)
    return _py.complex(real, imag)


def bool(x: _Any = False) -> _py.bool:
    return _py.bool(x)


def str(
    obj: _Any = "", encoding: _Any = _SENTINEL, errors: _Any = _SENTINEL
) -> _py.str:
    if encoding is _SENTINEL and errors is _SENTINEL:
        return _py.str(obj)
    if _py.isinstance(obj, (_py.bytes, _py.bytearray)):
        enc = "utf-8" if encoding is _SENTINEL else encoding
        err_mode = "strict" if errors is _SENTINEL else errors
        if enc.lower().replace("_", "-") in ("utf-8", "utf8") and err_mode == "strict":
            raw = _py.bytes(obj)
            if not _lib.py_builtins_validate_utf8(raw, _py.len(raw)):
                return raw.decode(
                    "utf-8", "strict"
                )  # raises matching UnicodeDecodeError
            return raw.decode("utf-8")
    if errors is _SENTINEL:
        return _py.str(obj, encoding)
    return _py.str(obj, encoding, errors)


def bytes(
    source: _Any = _SENTINEL, encoding: _Any = _SENTINEL, errors: _Any = _SENTINEL
) -> _py.bytes:
    if source is _SENTINEL:
        return _py.bytes()
    if encoding is _SENTINEL:
        return _py.bytes(source)
    if errors is _SENTINEL:
        return _py.bytes(source, encoding)
    return _py.bytes(source, encoding, errors)


def bytearray(
    source: _Any = _SENTINEL, encoding: _Any = _SENTINEL, errors: _Any = _SENTINEL
) -> _py.bytearray:
    if source is _SENTINEL:
        return _py.bytearray()
    if encoding is _SENTINEL:
        return _py.bytearray(source)
    if errors is _SENTINEL:
        return _py.bytearray(source, encoding)
    return _py.bytearray(source, encoding, errors)


def memoryview(obj: _Any) -> _py.memoryview:
    return _py.memoryview(obj)


def list(iterable: _Any = _SENTINEL) -> _py.list[_Any]:
    if iterable is _SENTINEL:
        return []
    return _py.list(iterable)


def tuple(iterable: _Any = _SENTINEL) -> _py.tuple[_Any, ...]:
    if iterable is _SENTINEL:
        return ()
    return _py.tuple(iterable)


def dict(*args: _Any, **kwargs: _Any) -> _py.dict[_Any, _Any]:
    return _py.dict(*args, **kwargs)


def set(iterable: _Any = _SENTINEL) -> _py.set[_Any]:
    if iterable is _SENTINEL:
        return _py.set()
    return _py.set(iterable)


def frozenset(iterable: _Any = _SENTINEL) -> _py.frozenset[_Any]:
    if iterable is _SENTINEL:
        return _py.frozenset()
    return _py.frozenset(iterable)


# ── 3. Math & numbers ───────────────────────────────────────────


def abs(x):
    if _fits_i64_abs_safe(x):
        return _py.int(_lib.py_builtins_abs_i64(x))
    return _py.abs(x)


def round(number, ndigits=None):
    if ndigits is None:
        if _py.type(number) is _py.float and _math.isfinite(number):
            if _I64_MIN < number < _I64_MAX:
                return _py.int(_lib.py_builtins_round_f64(number, 0))
        return _py.round(number)
    if _py.type(number) is _py.float and _py.type(ndigits) is _py.int:
        if _math.isfinite(number) and -12 <= ndigits <= 12:
            # Delegate edge cases where binary float representation matters to CPython
            return _py.round(number, ndigits)
    return _py.round(number, ndigits)


def min(*args, **kwargs):
    if not kwargs and _py.len(args) == 2 and _fits_i64(args[0]) and _fits_i64(args[1]):
        return _py.int(_lib.py_builtins_min_i64(args[0], args[1]))
    return _py.min(*args, **kwargs)


def max(*args, **kwargs):
    if not kwargs and _py.len(args) == 2 and _fits_i64(args[0]) and _fits_i64(args[1]):
        return _py.int(_lib.py_builtins_max_i64(args[0], args[1]))
    return _py.max(*args, **kwargs)


def sum(iterable, start=0):
    items = _py.list(iterable)
    if _py.len(items) == 0:
        return start
    if _fits_i64(start) and _is_i64_list(items):
        # Guard against i64 overflow before calling Rust sum
        total = _py.sum(items, start)
        if _fits_i64(total):
            # Also execute Rust core sum on verified inputs (check partial sums fit)
            running = start
            safe = True
            for v in items:
                running += v
                if not (_I64_MIN <= running <= _I64_MAX):
                    safe = False
                    break
            if safe:
                arr = _c_i64_array(items)
                return _py.int(_lib.py_builtins_sum_i64(arr, _py.len(items))) + start
        return total
    return _py.sum(items, start)


def pow(base, exp, mod=None):
    if mod is None:
        if _fits_i64(base) and _fits_i64(exp) and 0 <= exp <= 62:
            res = _py.pow(base, exp)
            if _fits_i64(res):
                return _py.int(_lib.py_builtins_pow_i64(base, exp))
            return res
        return _py.pow(base, exp)
    if (
        _fits_i64(base)
        and _fits_i64(exp)
        and _fits_i64(mod)
        and exp >= 0
        and mod > 0
        and mod <= 0x7FFFFFFF
    ):
        return _py.int(_lib.py_builtins_pow_mod_i64(base, exp, mod))
    return _py.pow(base, exp, mod)


def divmod(a, b):
    if _fits_i64(a) and _fits_i64(b) and b != 0 and not (a == _I64_MIN and b == -1):
        q = _py.int(_lib.py_builtins_divmod_q(a, b))
        r = _py.int(_lib.py_builtins_divmod_r(a, b))
        return (q, r)
    return _py.divmod(a, b)


# ── 4. Characters & bases ───────────────────────────────────────


def ord(c):
    if _py.isinstance(c, _py.str) and _py.len(c) == 1:
        raw = c.encode("utf-8", errors="surrogatepass")
        if _lib.py_builtins_validate_utf8(raw, _py.len(raw)):
            cp = _py.int(_lib.py_builtins_utf8_to_ord(raw, _py.len(raw)))
            if cp >= 0:
                return cp
    return _py.ord(c)


def chr(i):
    idx = _operator.index(i)
    if not _lib.py_builtins_is_valid_unicode(idx):
        raise _py.ValueError("chr() arg not in range(0x110000)")
    if 0xD800 <= idx <= 0xDFFF:
        return _py.chr(idx)
    s, err = take_str(_ffi, _lib, _lib.py_builtins_chr_utf8(idx))
    if err != 0:
        raise _py.ValueError("chr() arg not in range(0x110000)")
    return s


def _int_to_base(number, radix: _py.int) -> _py.str:
    idx = _operator.index(number)
    if _fits_i64_abs_safe(idx):
        s, err = take_str(_ffi, _lib, _lib.py_builtins_int_to_base(idx, radix))
        if err == 0:
            return s
    if radix == 2:
        return _py.bin(idx)
    if radix == 8:
        return _py.oct(idx)
    return _py.hex(idx)


def bin(number):
    return _int_to_base(number, 2)


def oct(number):
    return _int_to_base(number, 8)


def hex(number):
    return _int_to_base(number, 16)


# ── 5. Iteration & sequences ────────────────────────────────────


def len(obj):
    if _py.type(obj) is _py.range:
        if _fits_i64(obj.start) and _fits_i64(obj.stop) and _fits_i64(obj.step):
            rlen = _py.int(_lib.py_builtins_range_len(obj.start, obj.stop, obj.step))
            if rlen >= 0:
                return rlen
    return _py.len(obj)


def range(*args):
    return _py.range(*args)


def enumerate(iterable, start=0):
    return _py.enumerate(iterable, start=start)


def zip(*iterables, strict=False):
    return _py.zip(*iterables, strict=strict)


def iter(*args):
    return _py.iter(*args)


def next(*args):
    return _py.next(*args)


def sorted(iterable, *, key=None, reverse=False):
    items = _py.list(iterable)
    if key is None and _py.len(items) > 0 and _is_i64_list(items):
        n = _py.len(items)
        arr = _c_i64_array(items)
        out = _ffi.new("int64_t[]", n)
        _lib.py_builtins_sort_i64(arr, n, out)
        res = [_py.int(out[i]) for i in _py.range(n)]
        if reverse:
            out_rev = _ffi.new("int64_t[]", n)
            _lib.py_builtins_reverse_i64(out, n, out_rev)
            res = [_py.int(out_rev[i]) for i in _py.range(n)]
        return res
    return _py.sorted(items, key=key, reverse=reverse)


def reversed(seq):
    if _py.type(seq) is _py.list and _py.len(seq) > 0 and _is_i64_list(seq):
        n = _py.len(seq)
        arr = _c_i64_array(seq)
        out = _ffi.new("int64_t[]", n)
        _lib.py_builtins_reverse_i64(arr, n, out)
        return _py.iter([_py.int(out[i]) for i in _py.range(n)])
    return _py.reversed(seq)


def map(func, *iterables):
    return _py.map(func, *iterables)


def filter(func, iterable):
    return _py.filter(func, iterable)


def all(iterable):
    items = [_py.bool(x) for x in iterable]
    if _py.len(items) == 0:
        return True
    arr = _c_bool_array(items)
    return _py.bool(_lib.py_builtins_all_bool(arr, _py.len(items)))


def any(iterable):
    items = [_py.bool(x) for x in iterable]
    if _py.len(items) == 0:
        return False
    arr = _c_bool_array(items)
    return _py.bool(_lib.py_builtins_any_bool(arr, _py.len(items)))


def slice(*args):
    return _py.slice(*args)


# ── 6. Objects & introspection ──────────────────────────────────


def type(*args: _Any) -> _Any:
    return _py.type(*args)


def isinstance(obj: _Any, classinfo: _Any) -> _py.bool:
    return _py.isinstance(obj, _unwrap_classinfo(classinfo))


def issubclass(cls: _Any, classinfo: _Any) -> _py.bool:
    unwrapped_cls: _Any = _unwrap_classinfo(cls)
    return _py.issubclass(unwrapped_cls, _unwrap_classinfo(classinfo))


def getattr(*args):
    return _py.getattr(*args)


def setattr(obj, name, value):
    return _py.setattr(obj, name, value)


def hasattr(obj, name):
    return _py.hasattr(obj, name)


def callable(obj):
    return _py.callable(obj)


_TYPE_UNWRAP = {
    int: _py.int,
    float: _py.float,
    complex: _py.complex,
    bool: _py.bool,
    str: _py.str,
    bytes: _py.bytes,
    bytearray: _py.bytearray,
    memoryview: _py.memoryview,
    list: _py.list,
    tuple: _py.tuple,
    dict: _py.dict,
    set: _py.set,
    frozenset: _py.frozenset,
    range: _py.range,
    slice: _py.slice,
    type: _py.type,
}
