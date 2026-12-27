"""Helpers for computing deltas between objects, backed by Rust FFI + Lean 4."""

from __future__ import annotations

from collections import namedtuple
from heapq import nlargest as _nlargest
from typing import Any, Callable, Iterable, Iterator, List, Optional, Sequence, Tuple

from ._cffi_util import load_rust_ffi

__all__ = ["Match", "SequenceMatcher", "unified_diff", "get_close_matches"]

Match = namedtuple("Match", "a b size")

_CDEF = """
    int32_t py_difflib_longest_match_i64(
        const int64_t* a, size_t a_len,
        const int64_t* b, size_t b_len,
        size_t alo, size_t ahi,
        size_t blo, size_t bhi,
        int64_t* out_triple
    );
    size_t py_difflib_matching_blocks_i64(
        const int64_t* a, size_t a_len,
        const int64_t* b, size_t b_len,
        int64_t* out_triples, size_t max_blocks
    );
    int64_t py_difflib_lcs_match_count_i64(
        const int64_t* a, size_t a_len,
        const int64_t* b, size_t b_len
    );
    int64_t py_difflib_edit_distance_i64(
        const int64_t* a, size_t a_len,
        const int64_t* b, size_t b_len
    );
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_I64_MIN = -(1 << 63)
_I64_MAX = (1 << 63) - 1


def _to_i64_seq(seq: Sequence[Any]) -> Optional[List[int]]:
    if isinstance(seq, str):
        return [ord(ch) for ch in seq]
    if isinstance(seq, (bytes, bytearray)):
        return list(seq)
    if isinstance(seq, (list, tuple)):
        out: List[int] = []
        for x in seq:
            if type(x) is int and _I64_MIN <= x <= _I64_MAX:
                out.append(x)
            else:
                return None
        return out
    return None


def _calculate_ratio(matches: int, length: int) -> float:
    if length:
        return 2.0 * matches / length
    return 1.0


class SequenceMatcher:
    """Flexible class for comparing pairs of sequences of any hashable type."""

    def __init__(
        self,
        isjunk: Optional[Callable[[Any], bool]] = None,
        a: Sequence[Any] = "",
        b: Sequence[Any] = "",
        autojunk: bool = True,
    ) -> None:
        self.isjunk = isjunk
        self.a: Sequence[Any] = None  # type: ignore[assignment]
        self.b: Sequence[Any] = None  # type: ignore[assignment]
        self.autojunk = autojunk
        self.matching_blocks: Optional[List[Match]] = None
        self.opcodes: Optional[List[Tuple[str, int, int, int, int]]] = None
        self.b2j: dict[Any, List[int]] = {}
        self.fullbcount: Optional[dict[Any, int]] = None
        self.bpopular: set[Any] = set()
        self.bjunk: set[Any] = set()
        self._a_i64: Optional[List[int]] = None
        self._b_i64: Optional[List[int]] = None
        self._a_arr: Any = None
        self._b_arr: Any = None
        self.set_seqs(a, b)

    def set_seqs(self, a: Sequence[Any], b: Sequence[Any]) -> None:
        self.set_seq1(a)
        self.set_seq2(b)

    def set_seq1(self, a: Sequence[Any]) -> None:
        if a is self.a:
            return
        self.a = a
        self.matching_blocks = None
        self.opcodes = None
        self._a_i64 = _to_i64_seq(a) if self.isjunk is None else None
        self._a_arr = (
            _ffi.new("int64_t[]", self._a_i64)
            if self._a_i64 is not None and len(self._a_i64) > 0
            else None
        )

    def set_seq2(self, b: Sequence[Any]) -> None:
        if b is self.b:
            return
        self.b = b
        self.matching_blocks = None
        self.opcodes = None
        self.fullbcount = None
        self._b_i64 = _to_i64_seq(b) if self.isjunk is None else None
        self._b_arr = (
            _ffi.new("int64_t[]", self._b_i64)
            if self._b_i64 is not None and len(self._b_i64) > 0
            else None
        )
        self.__chain_b()

    def __chain_b(self) -> None:
        b = self.b
        b2j: dict[Any, List[int]] = {}
        self.b2j = b2j
        for i, elt in enumerate(b):
            indices = b2j.setdefault(elt, [])
            indices.append(i)

        self.bjunk = junk = set()
        isjunk = self.isjunk
        if isjunk:
            for elt in b2j.keys():
                if isjunk(elt):
                    junk.add(elt)
            for elt in junk:
                del b2j[elt]

        self.bpopular = popular = set()
        n = len(b)
        if self.autojunk and n >= 200:
            ntest = n // 100 + 1
            for elt, idxs in b2j.items():
                if len(idxs) > ntest:
                    popular.add(elt)
            for elt in popular:
                del b2j[elt]

    def _can_use_ffi(self) -> bool:
        return (
            self.isjunk is None
            and not self.bpopular
            and self._a_i64 is not None
            and self._b_i64 is not None
        )

    def find_longest_match(
        self,
        alo: int = 0,
        ahi: Optional[int] = None,
        blo: int = 0,
        bhi: Optional[int] = None,
    ) -> Match:
        a, b = self.a, self.b
        if ahi is None:
            ahi = len(a)
        if bhi is None:
            bhi = len(b)
        if self._can_use_ffi():
            assert self._a_i64 is not None and self._b_i64 is not None
            la = len(self._a_i64)
            lb = len(self._b_i64)
            a_ptr = self._a_arr if self._a_arr is not None else _ffi.NULL
            b_ptr = self._b_arr if self._b_arr is not None else _ffi.NULL
            out = _ffi.new("int64_t[3]")
            _lib.py_difflib_longest_match_i64(
                a_ptr,
                la,
                b_ptr,
                lb,
                max(0, alo),
                max(0, ahi),
                max(0, blo),
                max(0, bhi),
                out,
            )
            return Match(int(out[0]), int(out[1]), int(out[2]))

        b2j, isbjunk = self.b2j, self.bjunk.__contains__
        besti, bestj, bestsize = alo, blo, 0
        j2len: dict[int, int] = {}
        nothing: List[int] = []
        for i in range(alo, ahi):
            j2lenget = j2len.get
            newj2len: dict[int, int] = {}
            for j in b2j.get(a[i], nothing):
                if j < blo:
                    continue
                if j >= bhi:
                    break
                k = newj2len[j] = j2lenget(j - 1, 0) + 1
                if k > bestsize:
                    besti, bestj, bestsize = i - k + 1, j - k + 1, k
            j2len = newj2len

        while (
            besti > alo
            and bestj > blo
            and not isbjunk(b[bestj - 1])
            and a[besti - 1] == b[bestj - 1]
        ):
            besti, bestj, bestsize = besti - 1, bestj - 1, bestsize + 1
        while (
            besti + bestsize < ahi
            and bestj + bestsize < bhi
            and not isbjunk(b[bestj + bestsize])
            and a[besti + bestsize] == b[bestj + bestsize]
        ):
            bestsize += 1

        while (
            besti > alo
            and bestj > blo
            and isbjunk(b[bestj - 1])
            and a[besti - 1] == b[bestj - 1]
        ):
            besti, bestj, bestsize = besti - 1, bestj - 1, bestsize + 1
        while (
            besti + bestsize < ahi
            and bestj + bestsize < bhi
            and isbjunk(b[bestj + bestsize])
            and a[besti + bestsize] == b[bestj + bestsize]
        ):
            bestsize = bestsize + 1

        return Match(besti, bestj, bestsize)

    def get_matching_blocks(self) -> List[Match]:
        if self.matching_blocks is not None:
            return self.matching_blocks
        la, lb = len(self.a), len(self.b)
        if self._can_use_ffi():
            assert self._a_i64 is not None and self._b_i64 is not None
            max_blocks = min(la, lb) + 1
            out = _ffi.new("int64_t[]", max_blocks * 3)
            a_ptr = self._a_arr if self._a_arr is not None else _ffi.NULL
            b_ptr = self._b_arr if self._b_arr is not None else _ffi.NULL
            count = int(
                _lib.py_difflib_matching_blocks_i64(
                    a_ptr, la, b_ptr, lb, out, max_blocks
                )
            )
            non_adjacent: List[Match] = []
            i1 = j1 = k1 = 0
            for idx in range(count):
                i2 = int(out[idx * 3])
                j2 = int(out[idx * 3 + 1])
                k2 = int(out[idx * 3 + 2])
                if k2 == 0:
                    continue
                if i1 + k1 == i2 and j1 + k1 == j2:
                    k1 += k2
                else:
                    if k1:
                        non_adjacent.append(Match(i1, j1, k1))
                    i1, j1, k1 = i2, j2, k2
            if k1:
                non_adjacent.append(Match(i1, j1, k1))
            non_adjacent.append(Match(la, lb, 0))
            self.matching_blocks = non_adjacent
            return self.matching_blocks

        queue = [(0, la, 0, lb)]
        matching_blocks: List[Tuple[int, int, int]] = []
        while queue:
            alo, ahi, blo, bhi = queue.pop()
            i, j, k = x = self.find_longest_match(alo, ahi, blo, bhi)
            if k:
                matching_blocks.append(x)
                if alo < i and blo < j:
                    queue.append((alo, i, blo, j))
                if i + k < ahi and j + k < bhi:
                    queue.append((i + k, ahi, j + k, bhi))
        matching_blocks.sort()

        i1 = j1 = k1 = 0
        non_adjacent = []
        for i2, j2, k2 in matching_blocks:
            if i1 + k1 == i2 and j1 + k1 == j2:
                k1 += k2
            else:
                if k1:
                    non_adjacent.append(Match(i1, j1, k1))
                i1, j1, k1 = i2, j2, k2
        if k1:
            non_adjacent.append(Match(i1, j1, k1))
        non_adjacent.append(Match(la, lb, 0))
        self.matching_blocks = non_adjacent
        return self.matching_blocks

    def get_opcodes(self) -> List[Tuple[str, int, int, int, int]]:
        if self.opcodes is not None:
            return self.opcodes
        i = j = 0
        answer: List[Tuple[str, int, int, int, int]] = []
        self.opcodes = answer
        for ai, bj, size in self.get_matching_blocks():
            tag = ""
            if i < ai and j < bj:
                tag = "replace"
            elif i < ai:
                tag = "delete"
            elif j < bj:
                tag = "insert"
            if tag:
                answer.append((tag, i, ai, j, bj))
            i, j = ai + size, bj + size
            if size:
                answer.append(("equal", ai, i, bj, j))
        return answer

    def get_grouped_opcodes(
        self, n: int = 3
    ) -> Iterator[List[Tuple[str, int, int, int, int]]]:
        codes = self.get_opcodes()
        if not codes:
            codes = [("equal", 0, 1, 0, 1)]
        if codes[0][0] == "equal":
            tag, i1, i2, j1, j2 = codes[0]
            codes[0] = tag, max(i1, i2 - n), i2, max(j1, j2 - n), j2
        if codes[-1][0] == "equal":
            tag, i1, i2, j1, j2 = codes[-1]
            codes[-1] = tag, i1, min(i2, i1 + n), j1, min(j2, j1 + n)
        nn = n + n
        group: List[Tuple[str, int, int, int, int]] = []
        for tag, i1, i2, j1, j2 in codes:
            if tag == "equal" and i2 - i1 > nn:
                group.append((tag, i1, min(i2, i1 + n), j1, min(j2, j1 + n)))
                yield group
                group = []
                i1, j1 = max(i1, i2 - n), max(j1, j2 - n)
            group.append((tag, i1, i2, j1, j2))
        if group and not (len(group) == 1 and group[0][0] == "equal"):
            yield group

    def ratio(self) -> float:
        if self._can_use_ffi() and self.matching_blocks is None:
            assert self._a_i64 is not None and self._b_i64 is not None
            la, lb = len(self._a_i64), len(self._b_i64)
            if la + lb == 0:
                return 1.0
            a_ptr = self._a_arr if self._a_arr is not None else _ffi.NULL
            b_ptr = self._b_arr if self._b_arr is not None else _ffi.NULL
            matches = int(_lib.py_difflib_lcs_match_count_i64(a_ptr, la, b_ptr, lb))
            return _calculate_ratio(matches, la + lb)
        matches = sum(triple[-1] for triple in self.get_matching_blocks())
        return _calculate_ratio(matches, len(self.a) + len(self.b))

    def quick_ratio(self) -> float:
        if self.fullbcount is None:
            self.fullbcount = fullbcount = {}
            for elt in self.b:
                fullbcount[elt] = fullbcount.get(elt, 0) + 1
        fullbcount = self.fullbcount
        avail: dict[Any, int] = {}
        availhas, matches = avail.__contains__, 0
        for elt in self.a:
            if availhas(elt):
                numb = avail[elt]
            else:
                numb = fullbcount.get(elt, 0)
            avail[elt] = numb - 1
            if numb > 0:
                matches += 1
        return _calculate_ratio(matches, len(self.a) + len(self.b))

    def real_quick_ratio(self) -> float:
        la, lb = len(self.a), len(self.b)
        return _calculate_ratio(min(la, lb), la + lb)


def _format_range_unified(start: int, stop: int) -> str:
    beginning = start + 1
    length = stop - start
    if length == 1:
        return "{}".format(beginning)
    if not length:
        beginning -= 1
    return "{},{}".format(beginning, length)


def unified_diff(
    a: Sequence[str],
    b: Sequence[str],
    fromfile: str = "",
    tofile: str = "",
    fromfiledate: str = "",
    tofiledate: str = "",
    n: int = 3,
    lineterm: str = "\n",
) -> Iterator[str]:
    """Compare two sequences of lines; generate the delta as a unified diff."""
    started = False
    for group in SequenceMatcher(None, a, b).get_grouped_opcodes(n):
        if not started:
            started = True
            fromdate = "\t{}".format(fromfiledate) if fromfiledate else ""
            todate = "\t{}".format(tofiledate) if tofiledate else ""
            yield "--- {}{}{}".format(fromfile, fromdate, lineterm)
            yield "+++ {}{}{}".format(tofile, todate, lineterm)
        first, last = group[0], group[-1]
        file1_range = _format_range_unified(first[1], last[2])
        file2_range = _format_range_unified(first[3], last[4])
        yield "@@ -{} +{} @@{}".format(file1_range, file2_range, lineterm)
        for tag, i1, i2, j1, j2 in group:
            if tag == "equal":
                for line in a[i1:i2]:
                    yield " " + line
                continue
            if tag in {"replace", "delete"}:
                for line in a[i1:i2]:
                    yield "-" + line
            if tag in {"replace", "insert"}:
                for line in b[j1:j2]:
                    yield "+" + line


def get_close_matches(
    word: Sequence[Any],
    possibilities: Iterable[Sequence[Any]],
    n: int = 3,
    cutoff: float = 0.6,
) -> List[Sequence[Any]]:
    """Use SequenceMatcher to return list of the best 'good enough' matches."""
    if not n > 0:
        raise ValueError("n must be > 0: %r" % (n,))
    if not 0.0 <= cutoff <= 1.0:
        raise ValueError("cutoff must be in [0.0, 1.0]: %r" % (cutoff,))
    result: List[Tuple[float, Sequence[Any]]] = []
    s = SequenceMatcher()
    s.set_seq2(word)
    for x in possibilities:
        s.set_seq1(x)
        if (
            s.real_quick_ratio() >= cutoff
            and s.quick_ratio() >= cutoff
            and s.ratio() >= cutoff
        ):
            result.append((s.ratio(), x))
    result = _nlargest(n, result)
    return [x for _score, x in result]
