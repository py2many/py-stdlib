"""Higher-order functions and LRU caching backed by Static Python (Lean 4 verified) transpiled to Rust."""

from __future__ import annotations

from collections import namedtuple as _namedtuple
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from ._cffi_util import load_rust_ffi

_CDEF = """
    typedef struct PyLruTracker PyLruTracker;

    PyLruTracker* py_func_lru_new(int32_t maxsize);
    void py_func_lru_free(PyLruTracker* ptr);
    void py_func_lru_clear(PyLruTracker* ptr);
    int py_func_lru_access(PyLruTracker* ptr, int32_t key_id, int32_t* evicted_out);
    uint64_t py_func_lru_hits(const PyLruTracker* ptr);
    uint64_t py_func_lru_misses(const PyLruTracker* ptr);
    size_t py_func_lru_size(const PyLruTracker* ptr);
    int32_t py_func_reduce_sum_i32(const int32_t* items, size_t len, int32_t init);
    int32_t py_func_reduce_prod_i32(const int32_t* items, size_t len, int32_t init);
    int32_t py_func_reduce_max_i32(const int32_t* items, size_t len, int32_t init);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

CacheInfo = _namedtuple("CacheInfo", ["hits", "misses", "maxsize", "currsize"])

_INITIAL_MISSING = object()
_KWD_MARK = (object(),)


def _make_key(args: Tuple[Any, ...], kwds: Dict[str, Any], typed: bool) -> Any:
    key: Any = args
    if kwds:
        key += _KWD_MARK
        for item in sorted(kwds.items()):
            key += item
    if typed:
        key += tuple(type(v) for v in args)
        if kwds:
            key += tuple(type(v) for _, v in sorted(kwds.items()))
    return key


def _copy_wrapper_meta(wrapper: Callable, wrapped: Callable) -> None:
    for attr in (
        "__module__",
        "__name__",
        "__qualname__",
        "__doc__",
        "__annotations__",
    ):
        if hasattr(wrapped, attr):
            try:
                setattr(wrapper, attr, getattr(wrapped, attr))
            except AttributeError:
                pass
    wrapper.__wrapped__ = wrapped  # type: ignore[attr-defined]


class _LruHandle:
    __slots__ = ("ptr", "_free")

    def __init__(self, maxsize: int) -> None:
        self._free = _lib.py_func_lru_free
        self.ptr = _lib.py_func_lru_new(maxsize)

    def __del__(self) -> None:
        ptr = getattr(self, "ptr", None)
        free = getattr(self, "_free", None)
        if ptr is not None and ptr != _ffi.NULL and free is not None:
            self.ptr = _ffi.NULL
            free(ptr)


def lru_cache(maxsize: Any = 128, typed: bool = False) -> Any:
    """Least-recently-used cache decorator backed by Rust-verified eviction tracking."""
    if callable(maxsize):
        user_function = maxsize
        maxsize = 128
        return _wrap_lru(user_function, maxsize, typed)

    if maxsize is not None:
        if not isinstance(maxsize, int) or isinstance(maxsize, bool):
            raise TypeError(
                "Expected first argument to be an integer, a callable, or None"
            )
        if maxsize < 0:
            maxsize = 0

    def decorating_function(user_function: Callable[..., Any]) -> Any:
        return _wrap_lru(user_function, maxsize, typed)

    return decorating_function


def _wrap_lru(
    user_function: Callable[..., Any], maxsize: Optional[int], typed: bool
) -> Any:
    cache: Dict[Any, Any] = {}
    hits = 0
    misses = 0
    wrapper: Any
    cache_info: Callable[[], CacheInfo]
    cache_clear: Callable[[], None]

    if maxsize == 0:

        def _wrapper_zero(*args, **kwds):
            nonlocal misses
            misses += 1
            return user_function(*args, **kwds)

        def _cache_info_zero():
            return CacheInfo(hits, misses, 0, 0)

        def _cache_clear_zero():
            nonlocal hits, misses
            hits = 0
            misses = 0

        wrapper = _wrapper_zero
        cache_info = _cache_info_zero
        cache_clear = _cache_clear_zero

    elif maxsize is None:

        def _wrapper_unbounded(*args, **kwds):
            nonlocal hits, misses
            key = _make_key(args, kwds, typed)
            if key in cache:
                hits += 1
                return cache[key]
            misses += 1
            result = user_function(*args, **kwds)
            cache[key] = result
            return result

        def _cache_info_unbounded():
            return CacheInfo(hits, misses, None, len(cache))

        def _cache_clear_unbounded():
            nonlocal hits, misses
            cache.clear()
            hits = 0
            misses = 0

        wrapper = _wrapper_unbounded
        cache_info = _cache_info_unbounded
        cache_clear = _cache_clear_unbounded

    else:
        handle = _LruHandle(maxsize)
        key_to_id: Dict[Any, int] = {}
        id_to_key: Dict[int, Any] = {}
        free_ids: List[int] = []
        next_id = 0
        evicted_buf = _ffi.new("int32_t[1]")

        def _wrapper_bounded(*args, **kwds):
            nonlocal next_id
            key = _make_key(args, kwds, typed)
            kid = key_to_id.get(key)
            if kid is not None:
                rc = _lib.py_func_lru_access(handle.ptr, kid, evicted_buf)
                if rc == 0:
                    return cache[key]
            result = user_function(*args, **kwds)
            # Re-check after possible reentrant call
            existing_id = key_to_id.get(key)
            if existing_id is not None:
                _lib.py_func_lru_access(handle.ptr, existing_id, evicted_buf)
                cache[key] = result
                return result
            if free_ids:
                new_id = free_ids.pop()
            else:
                new_id = next_id
                next_id += 1
            rc = _lib.py_func_lru_access(handle.ptr, new_id, evicted_buf)
            if rc == 2:
                ev_id = int(evicted_buf[0])
                ev_key = id_to_key.pop(ev_id, None)
                if ev_key is not None:
                    key_to_id.pop(ev_key, None)
                    cache.pop(ev_key, None)
                free_ids.append(ev_id)
            key_to_id[key] = new_id
            id_to_key[new_id] = key
            cache[key] = result
            return result

        wrapper = _wrapper_bounded

        def _cache_info_bounded():
            return CacheInfo(
                int(_lib.py_func_lru_hits(handle.ptr)),
                int(_lib.py_func_lru_misses(handle.ptr)),
                maxsize,
                int(_lib.py_func_lru_size(handle.ptr)),
            )

        def _cache_clear_bounded():
            nonlocal next_id
            cache.clear()
            key_to_id.clear()
            id_to_key.clear()
            free_ids.clear()
            next_id = 0
            _lib.py_func_lru_clear(handle.ptr)

        cache_info = _cache_info_bounded
        cache_clear = _cache_clear_bounded

    _copy_wrapper_meta(wrapper, user_function)
    wrapper.cache_info = cache_info  # type: ignore[attr-defined]
    wrapper.cache_clear = cache_clear  # type: ignore[attr-defined]
    wrapper.cache_parameters = lambda: {"maxsize": maxsize, "typed": typed}  # type: ignore[attr-defined]
    return wrapper


class partial:
    """New function with partial application of the given arguments and keywords."""

    __slots__ = ("func", "args", "keywords")

    def __new__(cls, func: Callable, /, *args, **keywords):
        if not callable(func):
            raise TypeError("the first argument must be callable")
        if isinstance(func, partial):
            args = func.args + args
            keywords = {**func.keywords, **keywords}
            func = func.func
        self = super().__new__(cls)
        self.func = func
        self.args = args
        self.keywords = keywords
        return self

    def __call__(self, /, *args, **keywords):
        merged = {**self.keywords, **keywords} if keywords else self.keywords
        return self.func(*self.args, *args, **merged)

    def __repr__(self) -> str:
        parts = [repr(self.func)]
        parts.extend(repr(a) for a in self.args)
        parts.extend(f"{k}={v!r}" for k, v in self.keywords.items())
        return f"{type(self).__name__}({', '.join(parts)})"


def reduce(
    function: Callable[[Any, Any], Any],
    sequence: Iterable[Any],
    initial: Any = _INITIAL_MISSING,
) -> Any:
    """Apply a function of two arguments cumulatively to the items of a sequence."""
    it = iter(sequence)
    if initial is _INITIAL_MISSING:
        try:
            value = next(it)
        except StopIteration:
            raise TypeError(
                "reduce() of empty iterable with no initial value"
            ) from None
    else:
        value = initial
    for element in it:
        value = function(value, element)
    return value


__all__ = ["lru_cache", "partial", "reduce", "CacheInfo"]
