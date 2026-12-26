"""Cycle-safe deep copy matching CPython's `copy.deepcopy` semantics."""

from __future__ import annotations

import dataclasses
import types
from typing import Any, Dict, Optional

_ATOMIC_TYPES = (
    type(None),
    bool,
    int,
    float,
    complex,
    str,
    bytes,
    type(Ellipsis),
    type(NotImplemented),
    range,
    types.FunctionType,
    types.BuiltinFunctionType,
    types.MethodType,
    type,
    types.CodeType,
    types.ModuleType,
)


def _keep_alive(obj: Any, memo: Dict[Any, Any]) -> None:
    try:
        memo[id(memo)].append(obj)
    except KeyError:
        memo[id(memo)] = [obj]


def _deepcopy_list(x: list, memo: Dict[Any, Any]) -> list:
    y: list = []
    memo[id(x)] = y
    for a in x:
        y.append(deepcopy(a, memo))
    return y


def _deepcopy_tuple(x: tuple, memo: Dict[Any, Any]) -> tuple:
    y = [deepcopy(a, memo) for a in x]
    # Check if a cycle already inserted a copy of x during recursive traversal
    try:
        return memo[id(x)]
    except KeyError:
        pass
    for k, j in zip(x, y):
        if k is not j:
            res = tuple(y)
            memo[id(x)] = res
            return res
    return x


def _deepcopy_dict(x: dict, memo: Dict[Any, Any]) -> dict:
    y: dict = {}
    memo[id(x)] = y
    for key, value in x.items():
        y[deepcopy(key, memo)] = deepcopy(value, memo)
    return y


def _deepcopy_set(x: set, memo: Dict[Any, Any]) -> set:
    y: set = set()
    memo[id(x)] = y
    for item in x:
        y.add(deepcopy(item, memo))
    return y


def _deepcopy_frozenset(x: frozenset, memo: Dict[Any, Any]) -> frozenset:
    y = frozenset(deepcopy(item, memo) for item in x)
    memo[id(x)] = y
    return y


def _deepcopy_bytearray(x: bytearray, memo: Dict[Any, Any]) -> bytearray:
    y = bytearray(x)
    memo[id(x)] = y
    return y


def _deepcopy_generic(x: Any, memo: Dict[Any, Any]) -> Any:
    cls = type(x)

    # Custom __deepcopy__ protocol
    copier = getattr(x, "__deepcopy__", None)
    if copier is not None:
        y = copier(memo)
        memo[id(x)] = y
        _keep_alive(x, memo)
        return y

    # Subclasses of built-in containers (e.g., Counter, defaultdict, deque)
    cls_any: Any = cls
    if isinstance(x, dict):
        # Handle defaultdict / Counter / dict subclasses
        if hasattr(x, "default_factory") and cls.__name__ == "defaultdict":
            y = cls_any(deepcopy(getattr(x, "default_factory"), memo))
        else:
            try:
                y = cls_any()
            except TypeError:
                y = cls_any.__new__(cls_any)
        memo[id(x)] = y
        for k, v in x.items():
            y[deepcopy(k, memo)] = deepcopy(v, memo)
        if hasattr(x, "__dict__") and x.__dict__:
            y.__dict__.update(deepcopy(x.__dict__, memo))
        return y

    if isinstance(x, list):
        y = cls_any.__new__(cls_any)
        memo[id(x)] = y
        y.extend(deepcopy(item, memo) for item in x)
        if hasattr(x, "__dict__") and x.__dict__:
            y.__dict__.update(deepcopy(x.__dict__, memo))
        return y

    if isinstance(x, tuple):
        # namedtuple / tuple subclass
        y_items = [deepcopy(item, memo) for item in x]
        if hasattr(cls, "_make"):
            y = cls_any._make(y_items)
        else:
            try:
                y = cls_any(y_items)
            except TypeError:
                y = tuple.__new__(cls_any, y_items)
        memo[id(x)] = y
        return y

    # General objects & dataclasses via __new__ + __dict__ / __slots__
    if dataclasses.is_dataclass(x) and not isinstance(x, type):
        y = object.__new__(cls)
        memo[id(x)] = y
        for f in dataclasses.fields(x):
            if hasattr(x, f.name):
                object.__setattr__(y, f.name, deepcopy(getattr(x, f.name), memo))
        return y

    # Fall back to __reduce_ex__ if available for tricky stdlib types
    try:
        y = object.__new__(cls)
    except TypeError:
        return x

    memo[id(x)] = y
    _keep_alive(x, memo)

    if hasattr(x, "__getstate__") and cls.__getstate__ is not object.__getstate__:
        getstate: Any = getattr(x, "__getstate__")
        state = getstate()
        new_state = deepcopy(state, memo)
        if hasattr(y, "__setstate__"):
            y.__setstate__(new_state)
        elif isinstance(new_state, dict):
            y.__dict__.update(new_state)
        return y

    if hasattr(x, "__dict__"):
        for k, v in x.__dict__.items():
            y.__dict__[deepcopy(k, memo)] = deepcopy(v, memo)

    for base in cls.__mro__:
        slots = getattr(base, "__slots__", ())
        if isinstance(slots, str):
            slots = (slots,)
        for slot in slots:
            if slot in ("__dict__", "__weakref__"):
                continue
            if hasattr(x, slot):
                object.__setattr__(y, slot, deepcopy(getattr(x, slot), memo))

    return y


def deepcopy(x: Any, memo: Optional[Dict[Any, Any]] = None) -> Any:
    """Deep copy operation on arbitrary Python objects."""
    if memo is None:
        memo = {}

    if isinstance(x, _ATOMIC_TYPES):
        return x

    d = id(x)
    if d in memo:
        return memo[d]

    cls = type(x)
    if cls is list:
        y = _deepcopy_list(x, memo)
    elif cls is dict:
        y = _deepcopy_dict(x, memo)
    elif cls is tuple:
        y = _deepcopy_tuple(x, memo)
    elif cls is set:
        y = _deepcopy_set(x, memo)
    elif cls is frozenset:
        y = _deepcopy_frozenset(x, memo)
    elif cls is bytearray:
        y = _deepcopy_bytearray(x, memo)
    elif cls is slice:
        y = slice(
            deepcopy(x.start, memo),
            deepcopy(x.stop, memo),
            deepcopy(x.step, memo),
        )
        memo[d] = y
    else:
        y = _deepcopy_generic(x, memo)

    if y is not x:
        memo[d] = y
        _keep_alive(x, memo)
    return y


def copy(x: Any) -> Any:
    """Shallow copy operation on arbitrary Python objects."""
    if isinstance(x, _ATOMIC_TYPES):
        return x
    cls = type(x)
    if cls in (list, dict, set, bytearray):
        return x.copy()
    if cls in (tuple, frozenset):
        return x
    copier = getattr(x, "__copy__", None)
    if copier is not None:
        return copier()
    y = object.__new__(cls)
    if hasattr(x, "__dict__"):
        y.__dict__.update(x.__dict__)
    return y


class Error(Exception):
    pass


error = Error

__all__ = ["deepcopy", "copy", "Error", "error"]
