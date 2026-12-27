"""Standard operators as functions with Rust FFI fast paths for numeric ops."""

from __future__ import annotations

from typing import Any, Callable, Tuple

from ._cffi_util import load_rust_ffi

__all__ = [
    "itemgetter",
    "attrgetter",
    "methodcaller",
    "add",
    "sub",
    "mul",
    "truediv",
    "floordiv",
    "mod",
    "neg",
    "eq",
    "ne",
    "lt",
    "le",
    "gt",
    "ge",
    "truth",
    "not_",
    "getitem",
]

_CDEF = """
    int32_t py_op_add_i64_checked(int64_t a, int64_t b, int64_t* out);
    int32_t py_op_sub_i64_checked(int64_t a, int64_t b, int64_t* out);
    int32_t py_op_mul_i64_checked(int64_t a, int64_t b, int64_t* out);
    double py_op_add_f64(double a, double b);
    double py_op_sub_f64(double a, double b);
    double py_op_mul_f64(double a, double b);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_I64_MIN = -(1 << 63)
_I64_MAX = (1 << 63) - 1


def _is_i64(v: Any) -> bool:
    return type(v) is int and _I64_MIN <= v <= _I64_MAX


class itemgetter:
    """Return a callable object that fetches the given item(s) from its operand."""

    __slots__ = ("_items", "_call")

    def __init__(self, item: Any, *items: Any) -> None:
        if not items:
            self._items: Tuple[Any, ...] = (item,)

            def _single(obj: Any) -> Any:
                return obj[item]

            self._call: Callable[[Any], Any] = _single
        else:
            all_items = (item,) + items
            self._items = all_items

            def _multi(obj: Any) -> Tuple[Any, ...]:
                return tuple(obj[i] for i in all_items)

            self._call = _multi

    def __call__(self, obj: Any) -> Any:
        return self._call(obj)

    def __repr__(self) -> str:
        args = ", ".join(repr(x) for x in self._items)
        return f"operator.itemgetter({args})"


def _resolve_attr(obj: Any, attr: str) -> Any:
    for name in attr.split("."):
        obj = getattr(obj, name)
    return obj


class attrgetter:
    """Return a callable object that fetches the given attribute(s) from its operand."""

    __slots__ = ("_attrs", "_call")

    def __init__(self, attr: str, *attrs: str) -> None:
        if not isinstance(attr, str):
            raise TypeError("attribute name must be a string")
        for extra in attrs:
            if not isinstance(extra, str):
                raise TypeError("attribute name must be a string")
        if not attrs:
            self._attrs: Tuple[str, ...] = (attr,)

            def _single(obj: Any) -> Any:
                return _resolve_attr(obj, attr)

            self._call: Callable[[Any], Any] = _single
        else:
            all_attrs = (attr,) + attrs
            self._attrs = all_attrs

            def _multi(obj: Any) -> Tuple[Any, ...]:
                return tuple(_resolve_attr(obj, a) for a in all_attrs)

            self._call = _multi

    def __call__(self, obj: Any) -> Any:
        return self._call(obj)

    def __repr__(self) -> str:
        args = ", ".join(repr(x) for x in self._attrs)
        return f"operator.attrgetter({args})"


class methodcaller:
    """Return a callable object that calls the given method on its operand."""

    __slots__ = ("_name", "_args", "_kwargs")

    def __init__(self, name: str, /, *args: Any, **kwargs: Any) -> None:
        if not isinstance(name, str):
            raise TypeError("method name must be a string")
        self._name = name
        self._args = args
        self._kwargs = kwargs

    def __call__(self, obj: Any) -> Any:
        return getattr(obj, self._name)(*self._args, **self._kwargs)

    def __repr__(self) -> str:
        parts = [repr(self._name)]
        parts.extend(repr(a) for a in self._args)
        parts.extend(f"{k}={v!r}" for k, v in self._kwargs.items())
        return f"operator.methodcaller({', '.join(parts)})"


def add(a: Any, b: Any) -> Any:
    """Same as a + b."""
    if _is_i64(a) and _is_i64(b):
        out = _ffi.new("int64_t*")
        if _lib.py_op_add_i64_checked(a, b, out) == 0:
            return int(out[0])
    elif type(a) is float and type(b) is float:
        return float(_lib.py_op_add_f64(a, b))
    return a + b


def sub(a: Any, b: Any) -> Any:
    """Same as a - b."""
    if _is_i64(a) and _is_i64(b):
        out = _ffi.new("int64_t*")
        if _lib.py_op_sub_i64_checked(a, b, out) == 0:
            return int(out[0])
    elif type(a) is float and type(b) is float:
        return float(_lib.py_op_sub_f64(a, b))
    return a - b


def mul(a: Any, b: Any) -> Any:
    """Same as a * b."""
    if _is_i64(a) and _is_i64(b):
        out = _ffi.new("int64_t*")
        if _lib.py_op_mul_i64_checked(a, b, out) == 0:
            return int(out[0])
    elif type(a) is float and type(b) is float:
        return float(_lib.py_op_mul_f64(a, b))
    return a * b


def truediv(a: Any, b: Any) -> Any:
    """Same as a / b."""
    return a / b


def floordiv(a: Any, b: Any) -> Any:
    """Same as a // b."""
    return a // b


def mod(a: Any, b: Any) -> Any:
    """Same as a % b."""
    return a % b


def neg(a: Any) -> Any:
    """Same as -a."""
    return -a


def eq(a: Any, b: Any) -> Any:
    """Same as a == b."""
    return a == b


def ne(a: Any, b: Any) -> Any:
    """Same as a != b."""
    return a != b


def lt(a: Any, b: Any) -> Any:
    """Same as a < b."""
    return a < b


def le(a: Any, b: Any) -> Any:
    """Same as a <= b."""
    return a <= b


def gt(a: Any, b: Any) -> Any:
    """Same as a > b."""
    return a > b


def ge(a: Any, b: Any) -> Any:
    """Same as a >= b."""
    return a >= b


def truth(a: Any) -> bool:
    """Return True if a is true, False otherwise."""
    return bool(a)


def not_(a: Any) -> bool:
    """Same as not a."""
    return not a


def getitem(a: Any, b: Any) -> Any:
    """Same as a[b]."""
    return a[b]
