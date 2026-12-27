"""Binary min-heap queue algorithm backed by Rust FFI + Lean 4 verified cores."""

from __future__ import annotations

from typing import Any, Callable, Iterable, List, Optional

from ._cffi_util import load_rust_ffi

__all__ = [
    "heappush",
    "heappop",
    "heapify",
    "heappushpop",
    "heapreplace",
    "nlargest",
    "nsmallest",
]

_CDEF = """
    void py_heapq_heapify_i64(const int64_t* xs, size_t len, int64_t* out);
    void py_heapq_heappush_i64(const int64_t* xs, size_t len, int64_t item, int64_t* out);
    int32_t py_heapq_heappop_i64(const int64_t* xs, size_t len, int64_t* popped_out, int64_t* rest_out);
    void py_heapq_heappushpop_i64(const int64_t* xs, size_t len, int64_t item, int64_t* popped_out, int64_t* out);
    int32_t py_heapq_heapreplace_i64(const int64_t* xs, size_t len, int64_t item, int64_t* popped_out, int64_t* out);
    size_t py_heapq_nsmallest_i64(const int64_t* xs, size_t len, size_t n, int64_t* out);
    size_t py_heapq_nlargest_i64(const int64_t* xs, size_t len, size_t n, int64_t* out);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_I64_MIN = -(1 << 63)
_I64_MAX = (1 << 63) - 1


def _is_i64(v: Any) -> bool:
    return type(v) is int and _I64_MIN <= v <= _I64_MAX


def _is_i64_list(xs: Any) -> bool:
    if type(xs) is not list:
        return False
    return all(_is_i64(v) for v in xs)


def _siftdown(heap: List[Any], startpos: int, pos: int) -> None:
    newitem = heap[pos]
    while pos > startpos:
        parentpos = (pos - 1) >> 1
        parent = heap[parentpos]
        if newitem < parent:
            heap[pos] = parent
            pos = parentpos
            continue
        break
    heap[pos] = newitem


def _siftup(heap: List[Any], pos: int) -> None:
    endpos = len(heap)
    startpos = pos
    newitem = heap[pos]
    childpos = 2 * pos + 1
    while childpos < endpos:
        rightpos = childpos + 1
        if rightpos < endpos and not heap[childpos] < heap[rightpos]:
            childpos = rightpos
        heap[pos] = heap[childpos]
        pos = childpos
        childpos = 2 * pos + 1
    heap[pos] = newitem
    _siftdown(heap, startpos, pos)


def heapify(x: List[Any]) -> None:
    """Transform list into a heap, in-place, in O(len(x)) time."""
    n = len(x)
    if n <= 1:
        return
    if _is_i64_list(x):
        src = _ffi.new("int64_t[]", x)
        dst = _ffi.new("int64_t[]", n)
        _lib.py_heapq_heapify_i64(src, n, dst)
        x[:] = list(dst)
        return
    for i in reversed(range(n // 2)):
        _siftup(x, i)


def heappush(heap: List[Any], item: Any) -> None:
    """Push item onto heap, maintaining the heap invariant."""
    if _is_i64(item) and _is_i64_list(heap):
        n = len(heap)
        src = _ffi.new("int64_t[]", heap) if n > 0 else _ffi.NULL
        dst = _ffi.new("int64_t[]", n + 1)
        _lib.py_heapq_heappush_i64(src, n, item, dst)
        heap[:] = list(dst)
        return
    heap.append(item)
    _siftdown(heap, 0, len(heap) - 1)


def heappop(heap: List[Any]) -> Any:
    """Pop the smallest item off the heap, maintaining the heap invariant."""
    n = len(heap)
    if n == 0:
        raise IndexError("index out of range")
    if _is_i64_list(heap):
        src = _ffi.new("int64_t[]", heap)
        popped_out = _ffi.new("int64_t*")
        rest_out = _ffi.new("int64_t[]", n - 1) if n > 1 else _ffi.NULL
        rc = _lib.py_heapq_heappop_i64(src, n, popped_out, rest_out)
        if rc != 0:
            raise IndexError("index out of range")
        if n > 1:
            heap[:] = list(rest_out)
        else:
            heap.clear()
        return int(popped_out[0])
    lastelt = heap.pop()
    if heap:
        returnitem = heap[0]
        heap[0] = lastelt
        _siftup(heap, 0)
        return returnitem
    return lastelt


def heappushpop(heap: List[Any], item: Any) -> Any:
    """Fast version of a heappush followed by a heappop."""
    n = len(heap)
    if n == 0:
        return item
    if _is_i64(item) and _is_i64_list(heap):
        src = _ffi.new("int64_t[]", heap)
        popped_out = _ffi.new("int64_t*")
        dst = _ffi.new("int64_t[]", n)
        _lib.py_heapq_heappushpop_i64(src, n, item, popped_out, dst)
        heap[:] = list(dst)
        return int(popped_out[0])
    if heap[0] < item:
        item, heap[0] = heap[0], item
        _siftup(heap, 0)
    return item


def heapreplace(heap: List[Any], item: Any) -> Any:
    """Pop and return the current smallest value, and add the new item."""
    n = len(heap)
    if n == 0:
        raise IndexError("index out of range")
    if _is_i64(item) and _is_i64_list(heap):
        src = _ffi.new("int64_t[]", heap)
        popped_out = _ffi.new("int64_t*")
        dst = _ffi.new("int64_t[]", n)
        rc = _lib.py_heapq_heapreplace_i64(src, n, item, popped_out, dst)
        if rc != 0:
            raise IndexError("index out of range")
        heap[:] = list(dst)
        return int(popped_out[0])
    returnitem = heap[0]
    heap[0] = item
    _siftup(heap, 0)
    return returnitem


def nsmallest(
    n: int, iterable: Iterable[Any], key: Optional[Callable[[Any], Any]] = None
) -> List[Any]:
    """Find the n smallest elements in a dataset."""
    if n <= 0:
        return []
    if key is None:
        data = iterable if type(iterable) is list else list(iterable)
        total = len(data)
        if total == 0:
            return []
        if _is_i64_list(data):
            limit = min(n, total)
            src = _ffi.new("int64_t[]", data)
            dst = _ffi.new("int64_t[]", limit)
            written = int(_lib.py_heapq_nsmallest_i64(src, total, limit, dst))
            return [int(dst[i]) for i in range(written)]
        if n == 1:
            return [min(data)]
        if n >= total:
            return sorted(data)
        return sorted(data)[:n]
    return sorted(iterable, key=key)[:n]


def nlargest(
    n: int, iterable: Iterable[Any], key: Optional[Callable[[Any], Any]] = None
) -> List[Any]:
    """Find the n largest elements in a dataset."""
    if n <= 0:
        return []
    if key is None:
        data = iterable if type(iterable) is list else list(iterable)
        total = len(data)
        if total == 0:
            return []
        if _is_i64_list(data):
            limit = min(n, total)
            src = _ffi.new("int64_t[]", data)
            dst = _ffi.new("int64_t[]", limit)
            written = int(_lib.py_heapq_nlargest_i64(src, total, limit, dst))
            return [int(dst[i]) for i in range(written)]
        if n == 1:
            return [max(data)]
        if n >= total:
            return sorted(data, reverse=True)
        return sorted(data, reverse=True)[:n]
    return sorted(iterable, key=key, reverse=True)[:n]
