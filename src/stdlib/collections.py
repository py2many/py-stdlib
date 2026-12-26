"""Container datatypes backed by Static Python (Lean 4 verified) transpiled to Rust."""

from __future__ import annotations

import keyword
import sys
from typing import (
    Any,
    Callable,
    Dict,
    Iterable,
    Iterator,
    List,
    Mapping,
    Optional,
    Tuple,
    Union,
)

from ._cffi_util import load_rust_ffi

_CDEF = """
    int32_t py_col_ring_next(int32_t idx, int32_t cap);
    int32_t py_col_ring_prev(int32_t idx, int32_t cap);
    int32_t py_col_ring_add(int32_t idx, int32_t delta, int32_t cap);
    int32_t py_col_deque_push_len(int32_t cur_len, int32_t maxlen);
    int32_t py_col_deque_pop_len(int32_t cur_len);
    int32_t py_col_count_occurrences_i32(const int32_t* items, size_t len, int32_t target);
    size_t py_col_most_common_indices(const int32_t* counts, size_t len, int32_t k, int32_t* out);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_I32_MIN = -(1 << 31)
_I32_MAX = (1 << 31) - 1


def _repeat(elem: Any, count: int) -> Iterator[Any]:
    for _ in range(count):
        yield elem


class Counter(dict):
    """Dict subclass for counting hashable items."""

    def __init__(self, iterable=None, /, **kwds):
        super().__init__()
        self.update(iterable, **kwds)

    def __missing__(self, key):
        return 0

    def most_common(self, n: Optional[int] = None) -> List[Tuple[Any, Any]]:
        if n is not None and n <= 0:
            return []
        items = list(self.items())
        if not items:
            return []
        limit = len(items) if n is None else min(n, len(items))
        counts = [v for _, v in items]
        if all(
            isinstance(c, int) and not isinstance(c, bool) and _I32_MIN <= c <= _I32_MAX
            for c in counts
        ):
            c_arr = _ffi.new("int32_t[]", counts)
            out = _ffi.new("int32_t[]", limit)
            written = _lib.py_col_most_common_indices(c_arr, len(counts), limit, out)
            return [items[out[i]] for i in range(written)]
        items.sort(key=lambda kv: kv[1], reverse=True)
        return items[:limit]

    def elements(self) -> Iterator[Any]:
        for elem, count in self.items():
            if count > 0:
                yield from _repeat(elem, count)

    def total(self) -> Any:
        return sum(self.values())

    def update(self, iterable=None, /, **kwds) -> None:
        if iterable is not None:
            if isinstance(iterable, Mapping):
                for elem, count in iterable.items():
                    self[elem] = self.get(elem, 0) + count
            else:
                for elem in iterable:
                    self[elem] = self.get(elem, 0) + 1
        if kwds:
            self.update(kwds)

    def subtract(self, iterable=None, /, **kwds) -> None:
        if iterable is not None:
            if isinstance(iterable, Mapping):
                for elem, count in iterable.items():
                    self[elem] = self.get(elem, 0) - count
            else:
                for elem in iterable:
                    self[elem] = self.get(elem, 0) - 1
        if kwds:
            self.subtract(kwds)

    def copy(self) -> "Counter":
        return Counter(self)

    def _keep_positive(self) -> "Counter":
        for elem, count in list(self.items()):
            if not count > 0:
                del self[elem]
        return self

    def __add__(self, other):
        if not isinstance(other, Counter):
            return NotImplemented
        result = Counter()
        for elem, count in self.items():
            newcount = count + other[elem]
            if newcount > 0:
                result[elem] = newcount
        for elem, count in other.items():
            if elem not in self and count > 0:
                result[elem] = count
        return result

    def __sub__(self, other):
        if not isinstance(other, Counter):
            return NotImplemented
        result = Counter()
        for elem, count in self.items():
            newcount = count - other[elem]
            if newcount > 0:
                result[elem] = newcount
        for elem, count in other.items():
            if elem not in self and count < 0:
                result[elem] = -count
        return result

    def __or__(self, other):
        if not isinstance(other, Counter):
            return NotImplemented
        result = Counter()
        for elem, count in self.items():
            other_count = other[elem]
            newcount = other_count if count < other_count else count
            if newcount > 0:
                result[elem] = newcount
        for elem, count in other.items():
            if elem not in self and count > 0:
                result[elem] = count
        return result

    def __and__(self, other):
        if not isinstance(other, Counter):
            return NotImplemented
        result = Counter()
        for elem, count in self.items():
            other_count = other[elem]
            newcount = count if count < other_count else other_count
            if newcount > 0:
                result[elem] = newcount
        return result

    def __pos__(self):
        result = Counter()
        for elem, count in self.items():
            if count > 0:
                result[elem] = count
        return result

    def __neg__(self):
        result = Counter()
        for elem, count in self.items():
            if count < 0:
                result[elem] = -count
        return result

    def __iadd__(self, other):
        for elem, count in other.items():
            self[elem] += count
        return self._keep_positive()

    def __isub__(self, other):
        for elem, count in other.items():
            self[elem] -= count
        return self._keep_positive()

    def __repr__(self) -> str:
        if not self:
            return f"{self.__class__.__name__}()"
        items = ", ".join(f"{k!r}: {v!r}" for k, v in self.most_common())
        return f"{self.__class__.__name__}({{{items}}})"


class defaultdict(dict):
    """Dict subclass that calls a factory function to supply missing values."""

    def __init__(
        self, default_factory: Optional[Callable[[], Any]] = None, *args, **kwargs
    ):
        if default_factory is not None and not callable(default_factory):
            raise TypeError("first argument must be callable or None")
        self.default_factory = default_factory
        super().__init__(*args, **kwargs)

    def __missing__(self, key):
        if self.default_factory is None:
            raise KeyError(key)
        val = self.default_factory()
        self[key] = val
        return val

    def copy(self) -> "defaultdict":
        return type(self)(self.default_factory, self)

    def __copy__(self) -> "defaultdict":
        return self.copy()

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.default_factory!r}, {dict.__repr__(self)})"


_EMPTY = object()


class deque:
    """Double-ended queue backed by Rust-verified ring-buffer indexing."""

    def __init__(self, iterable: Iterable[Any] = (), maxlen: Optional[int] = None):
        if maxlen is not None:
            if not isinstance(maxlen, int) or isinstance(maxlen, bool):
                raise TypeError("an integer is required")
            if maxlen < 0:
                raise ValueError("maxlen must be non-negative")
        self._maxlen: Optional[int] = maxlen
        self._cap: int = maxlen if (maxlen is not None and maxlen > 0) else 8
        self._buf: List[Any] = [_EMPTY] * self._cap
        self._head: int = 0
        self._len: int = 0
        if iterable is not None:
            self.extend(iterable)

    @property
    def maxlen(self) -> Optional[int]:
        return self._maxlen

    def _grow(self) -> None:
        new_cap = self._cap * 2
        new_buf: List[Any] = [_EMPTY] * new_cap
        idx = self._head
        for i in range(self._len):
            new_buf[i] = self._buf[idx]
            idx = _lib.py_col_ring_next(idx, self._cap)
        self._buf = new_buf
        self._cap = new_cap
        self._head = 0

    def _slot(self, index: int) -> int:
        return _lib.py_col_ring_add(self._head, index, self._cap)

    def append(self, item: Any) -> None:
        if self._maxlen == 0:
            return
        if self._maxlen is not None:
            if self._len == self._maxlen:
                # Overwrite oldest at head and advance head
                self._buf[self._head] = item
                self._head = _lib.py_col_ring_next(self._head, self._cap)
                return
            tail = self._slot(self._len)
            self._buf[tail] = item
            self._len = _lib.py_col_deque_push_len(self._len, self._maxlen)
            return
        if self._len == self._cap:
            self._grow()
        tail = self._slot(self._len)
        self._buf[tail] = item
        self._len += 1

    def appendleft(self, item: Any) -> None:
        if self._maxlen == 0:
            return
        if self._maxlen is not None:
            if self._len == self._maxlen:
                self._head = _lib.py_col_ring_prev(self._head, self._cap)
                self._buf[self._head] = item
                return
            self._head = _lib.py_col_ring_prev(self._head, self._cap)
            self._buf[self._head] = item
            self._len = _lib.py_col_deque_push_len(self._len, self._maxlen)
            return
        if self._len == self._cap:
            self._grow()
        self._head = _lib.py_col_ring_prev(self._head, self._cap)
        self._buf[self._head] = item
        self._len += 1

    def pop(self) -> Any:
        if self._len == 0:
            raise IndexError("pop from an empty deque")
        tail = self._slot(self._len - 1)
        val = self._buf[tail]
        self._buf[tail] = _EMPTY
        self._len = _lib.py_col_deque_pop_len(self._len)
        return val

    def popleft(self) -> Any:
        if self._len == 0:
            raise IndexError("pop from an empty deque")
        val = self._buf[self._head]
        self._buf[self._head] = _EMPTY
        self._head = _lib.py_col_ring_next(self._head, self._cap)
        self._len = _lib.py_col_deque_pop_len(self._len)
        return val

    def extend(self, iterable: Iterable[Any]) -> None:
        for item in iterable:
            self.append(item)

    def extendleft(self, iterable: Iterable[Any]) -> None:
        for item in iterable:
            self.appendleft(item)

    def rotate(self, n: int = 1) -> None:
        if self._len <= 1:
            return
        k = n % self._len
        if k == 0:
            return
        for _ in range(k):
            self.appendleft(self.pop())

    def clear(self) -> None:
        self._buf = [_EMPTY] * self._cap
        self._head = 0
        self._len = 0

    def copy(self) -> "deque":
        return deque(self, maxlen=self._maxlen)

    def __deepcopy__(self, memo):
        from .copy import deepcopy as _dc

        y = deque(maxlen=self._maxlen)
        memo[id(self)] = y
        for item in self:
            y.append(_dc(item, memo))
        return y

    def reverse(self) -> None:
        i = 0
        j = self._len - 1
        while i < j:
            si = self._slot(i)
            sj = self._slot(j)
            self._buf[si], self._buf[sj] = self._buf[sj], self._buf[si]
            i += 1
            j -= 1

    def count(self, value: Any) -> int:
        c = 0
        for item in self:
            if item == value:
                c += 1
        return c

    def index(self, value: Any, start: int = 0, stop: Optional[int] = None) -> int:
        n = self._len
        if start < 0:
            start = max(0, n + start)
        if stop is None:
            stop = n
        elif stop < 0:
            stop = max(0, n + stop)
        stop = min(stop, n)
        for i in range(start, stop):
            if self._buf[self._slot(i)] == value:
                return i
        raise ValueError(f"{value!r} is not in deque")

    def insert(self, i: int, x: Any) -> None:
        if self._maxlen is not None and self._len >= self._maxlen:
            raise IndexError("deque already at its maximum size")
        items = list(self)
        items.insert(i, x)
        self.clear()
        self.extend(items)

    def remove(self, value: Any) -> None:
        idx = self.index(value)
        del self[idx]

    def __len__(self) -> int:
        return self._len

    def __bool__(self) -> bool:
        return self._len > 0

    def __iter__(self) -> Iterator[Any]:
        idx = self._head
        for _ in range(self._len):
            yield self._buf[idx]
            idx = _lib.py_col_ring_next(idx, self._cap)

    def __reversed__(self) -> Iterator[Any]:
        if self._len == 0:
            return
        idx = self._slot(self._len - 1)
        for _ in range(self._len):
            yield self._buf[idx]
            idx = _lib.py_col_ring_prev(idx, self._cap)

    def _norm_index(self, index: int) -> int:
        if index < 0:
            index += self._len
        if index < 0 or index >= self._len:
            raise IndexError("deque index out of range")
        return index

    def __getitem__(self, index: int) -> Any:
        return self._buf[self._slot(self._norm_index(index))]

    def __setitem__(self, index: int, value: Any) -> None:
        self._buf[self._slot(self._norm_index(index))] = value

    def __delitem__(self, index: int) -> None:
        idx = self._norm_index(index)
        items = list(self)
        del items[idx]
        self.clear()
        self.extend(items)

    def __contains__(self, value: Any) -> bool:
        for item in self:
            if item == value:
                return True
        return False

    def __eq__(self, other: Any) -> bool:
        if isinstance(other, deque):
            return self._len == other._len and all(a == b for a, b in zip(self, other))
        return NotImplemented

    def __repr__(self) -> str:
        items_repr = repr(list(self))
        if self._maxlen is not None:
            return f"deque({items_repr}, maxlen={self._maxlen})"
        return f"deque({items_repr})"


def namedtuple(
    typename: str,
    field_names: Union[str, Iterable[str]],
    *,
    rename: bool = False,
    defaults: Optional[Iterable[Any]] = None,
    module: Optional[str] = None,
) -> Any:
    """Returns a new subclass of tuple with named fields."""
    if isinstance(field_names, str):
        names = field_names.replace(",", " ").split()
    else:
        names = [str(f) for f in field_names]

    typename = str(typename)
    if rename:
        seen_names = set()
        for idx, name in enumerate(names):
            if (
                not name.isidentifier()
                or keyword.iskeyword(name)
                or name.startswith("_")
                or name in seen_names
            ):
                names[idx] = f"_{idx}"
            seen_names.add(names[idx])

    for name in [typename] + names:
        if type(name) is not str:
            raise TypeError("Type names and field names must be strings")
        if not name.isidentifier():
            raise ValueError(
                f"Type names and field names must be valid identifiers: {name!r}"
            )
        if keyword.iskeyword(name):
            raise ValueError(
                f"Type names and field names cannot be a keyword: {name!r}"
            )

    seen = set()
    for name in names:
        if name.startswith("_") and not rename:
            raise ValueError(f"Field names cannot start with an underscore: {name!r}")
        if name in seen:
            raise ValueError(f"Encountered duplicate field name: {name!r}")
        seen.add(name)

    fields_tuple = tuple(names)
    num_fields = len(fields_tuple)

    field_defaults: Dict[str, Any] = {}
    default_values: Tuple[Any, ...] = ()
    if defaults is not None:
        default_values = tuple(defaults)
        if len(default_values) > num_fields:
            raise TypeError("Got more default values than field names")
        field_defaults = dict(
            zip(fields_tuple[num_fields - len(default_values) :], default_values)
        )

    def __new__(cls, *args, **kwargs):
        if len(args) > num_fields:
            raise TypeError(
                f"{typename}.__new__() takes {num_fields + 1} positional arguments but {len(args) + 1} were given"
            )
        vals = list(args)
        for i in range(len(args), num_fields):
            fname = fields_tuple[i]
            if fname in kwargs:
                vals.append(kwargs.pop(fname))
            elif fname in field_defaults:
                vals.append(field_defaults[fname])
            else:
                raise TypeError(
                    f"{typename}.__new__() missing required argument: {fname!r}"
                )
        if kwargs:
            bad = next(iter(kwargs))
            raise TypeError(
                f"{typename}.__new__() got an unexpected keyword argument {bad!r}"
            )
        return tuple.__new__(cls, vals)

    @classmethod
    def _make(cls, iterable: Iterable[Any]):
        result = tuple.__new__(cls, iterable)
        if len(result) != num_fields:
            raise TypeError(f"Expected {num_fields} arguments, got {len(result)}")
        return result

    def _replace(self, **kwds):
        new_vals = []
        for idx, fname in enumerate(fields_tuple):
            if fname in kwds:
                new_vals.append(kwds.pop(fname))
            else:
                new_vals.append(self[idx])
        if kwds:
            raise ValueError(f"Got unexpected field names: {list(kwds)!r}")
        return type(self)._make(new_vals)

    def _asdict(self) -> Dict[str, Any]:
        return dict(zip(fields_tuple, self))

    def __repr__(self) -> str:
        inner = ", ".join(f"{f}={v!r}" for f, v in zip(fields_tuple, self))
        return f"{type(self).__name__}({inner})"

    def __getnewargs__(self) -> Tuple[Any, ...]:
        return tuple(self)

    namespace: Dict[str, Any] = {
        "__slots__": (),
        "_fields": fields_tuple,
        "_field_defaults": field_defaults,
        "__new__": __new__,
        "_make": _make,
        "_replace": _replace,
        "_asdict": _asdict,
        "__repr__": __repr__,
        "__getnewargs__": __getnewargs__,
    }
    for idx, fname in enumerate(fields_tuple):
        namespace[fname] = property(lambda self, i=idx: self[i])

    cls = type(typename, (tuple,), namespace)
    if module is None:
        try:
            module = sys._getframe(1).f_globals.get("__name__", "__main__")
        except (AttributeError, ValueError):
            module = None
    if module is not None:
        cls.__module__ = module
    return cls


__all__ = ["Counter", "defaultdict", "deque", "namedtuple"]
