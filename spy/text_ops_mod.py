# Verified text, shell-quoting, and fnmatch glob cores for
# stdlib.fnmatch / stdlib.shlex / stdlib.textwrap / stdlib.string.

from ctypes import c_int64
from typing import Annotated, List

from py2many.spec import CHECKER, result
from py2many.theorem import by, lemma

ByteVal = Annotated[int, b -> 0 <= b <= 255]
NonNeg = Annotated[int, n -> n >= 0]


# ── Character classification helpers ────────────────────────────


def _is_bang(b: c_int64) -> bool:
    return match b:
        '!': True
        _: False


def _is_dash(b: c_int64) -> bool:
    return match b:
        '-': True
        _: False


def _is_rbracket(b: c_int64) -> bool:
    return match b:
        ']': True
        _: False


def _is_single_quote(b: c_int64) -> bool:
    return match b:
        39: True
        _: False


def _is_space_or_tab(b: c_int64) -> bool:
    return match b:
        32: True
        9: True
        _: False


def _is_newline(b: c_int64) -> bool:
    return match b:
        10: True
        _: False


def _is_ascii_ws(b: c_int64) -> bool:
    return match b:
        32: True
        9: True
        10: True
        11: True
        12: True
        13: True
        _: False


def is_ascii_lower(b: c_int64) -> bool:
    return b >= 97 and b <= 122


def is_ascii_upper(b: c_int64) -> bool:
    return b >= 65 and b <= 90


def is_ascii_digit_b(b: c_int64) -> bool:
    return b >= 48 and b <= 57


def is_ascii_ident_start(b: c_int64) -> bool:
    if is_ascii_lower(b):
        return True
    if is_ascii_upper(b):
        return True
    return b == 95


def is_ascii_ident_cont(b: c_int64) -> bool:
    if is_ascii_ident_start(b):
        return True
    return is_ascii_digit_b(b)


def _to_ascii_upper(b: c_int64) -> c_int64:
    if is_ascii_lower(b):
        return b - 32
    return b


def _to_ascii_lower(b: c_int64) -> c_int64:
    if is_ascii_upper(b):
        return b + 32
    return b


# ── fnmatch_bytes (glob matching with *, ?, [seq], [!seq]) ──────


def _find_class_end_plus1(pattern: List[c_int64], start: int) -> int:
    """Return closing ']' index + 1, or 0 if no valid closing ']' exists."""
    plen: int = len(pattern)
    j: int = start + 1
    if j >= plen:
        return 0
    if _is_bang(pattern[j]):
        j = j + 1
    if j < plen and _is_rbracket(pattern[j]):
        j = j + 1
    while j < plen:
        if _is_rbracket(pattern[j]):
            return j + 1
        j = j + 1
    return 0


def _match_char_class(
    pattern: List[c_int64], start: int, close_idx: int, ch: c_int64
) -> bool:
    negated: bool = False
    j: int = start + 1
    if j < close_idx:
        negated = _is_bang(pattern[j])
        if negated:
            j = j + 1
    matched: bool = False
    while j < close_idx:
        c1: c_int64 = pattern[j]
        if j + 2 < close_idx and _is_dash(pattern[j + 1]):
            c2: c_int64 = pattern[j + 2]
            if ch >= c1 and ch <= c2:
                matched = True
            j = j + 3
            continue
        if ch == c1:
            matched = True
        j = j + 1
    if negated:
        return not matched
    return matched


def _fnmatch_kind(pb: c_int64) -> int:
    return match pb:
        '*': 1
        '?': 2
        '[': 3
        _: 0


def _fnmatch_step_star(prev: List[bool], tlen: int) -> List[bool]:
    curr: List[bool] = [prev[0]]
    tj: int = 1
    while tj <= tlen:
        curr.append(prev[tj] or curr[tj - 1])
        tj = tj + 1
    return curr


def _fnmatch_step_any(prev: List[bool], tlen: int) -> List[bool]:
    curr: List[bool] = [False]
    tj: int = 1
    while tj <= tlen:
        curr.append(prev[tj - 1])
        tj = tj + 1
    return curr


def _fnmatch_step_class(
    prev: List[bool],
    pattern: List[c_int64],
    pi: int,
    close_idx: int,
    text: List[c_int64],
    tlen: int,
) -> List[bool]:
    curr: List[bool] = [False]
    tj: int = 1
    while tj <= tlen:
        pv: bool = prev[tj - 1]
        hit: bool = False
        if pv:
            hit = _match_char_class(pattern, pi, close_idx, text[tj - 1])
        curr.append(hit)
        tj = tj + 1
    return curr


def _fnmatch_step_lit(
    prev: List[bool], pb: c_int64, text: List[c_int64], tlen: int
) -> List[bool]:
    curr: List[bool] = [False]
    tj: int = 1
    while tj <= tlen:
        pv: bool = prev[tj - 1]
        hit: bool = False
        if pv:
            hit = text[tj - 1] == pb
        curr.append(hit)
        tj = tj + 1
    return curr


def _fnmatch_step(
    prev: List[bool],
    pb_kind: int,
    pb: c_int64,
    pattern: List[c_int64],
    pi: int,
    close_p1: int,
    text: List[c_int64],
    tlen: int,
) -> List[bool]:
    return match pb_kind:
        1: _fnmatch_step_star(prev, tlen)
        2: _fnmatch_step_any(prev, tlen)
        3: _fnmatch_step_class(prev, pattern, pi, close_p1 - 1, text, tlen)
        _: _fnmatch_step_lit(prev, pb, text, tlen)


def fnmatch_bytes(pattern: List[c_int64], text: List[c_int64]) -> bool:
    """Case-sensitive fnmatch glob matcher supporting *, ?, [seq], [!seq]."""
    if CHECKER.pre:
        len(pattern) >= 0 and len(text) >= 0
    plen: int = len(pattern)
    tlen: int = len(text)
    prev: List[bool] = [True]
    ti: int = 0
    while ti < tlen:
        prev.append(False)
        ti = ti + 1
    pi: int = 0
    while pi < plen:
        pb: c_int64 = pattern[pi]
        pb_kind: int = _fnmatch_kind(pb)
        close_p1: int = 0
        eff_kind: int = pb_kind
        if pb_kind == 3:
            close_p1 = _find_class_end_plus1(pattern, pi)
            if close_p1 == 0:
                eff_kind = 0
        prev = _fnmatch_step(prev, eff_kind, pb, pattern, pi, close_p1, text, tlen)
        step: int = 1
        if eff_kind == 3:
            step = close_p1 - pi
        pi = pi + step
    return prev[tlen]


# ── POSIX shell quoting (shlex.quote) ───────────────────────────


def _is_shlex_safe_punct(b: c_int64) -> bool:
    # Matches CPython r'[^\w@%+=:,./-]' with re.ASCII:
    # @=64, %=37, +=43, ==61, :=58, ,=44, .=46, /=47, -=45
    return match b:
        64: True
        37: True
        43: True
        61: True
        58: True
        44: True
        46: True
        47: True
        45: True
        _: False


def is_shlex_safe_byte(b: c_int64) -> bool:
    if is_ascii_ident_cont(b):
        return True
    return _is_shlex_safe_punct(b)


def shlex_needs_quote(bs: List[c_int64]) -> bool:
    """Return True if bs must be POSIX single-quoted for shlex.quote."""
    n: int = len(bs)
    if n == 0:
        return True
    i: int = 0
    while i < n:
        if not is_shlex_safe_byte(bs[i]):
            return True
        i = i + 1
    return False


def shlex_quote_bytes(bs: List[c_int64]) -> List[c_int64]:
    """Return POSIX shell-quoted byte sequence matching CPython shlex.quote."""
    n: int = len(bs)
    if n == 0:
        return [39, 39]
    out: List[c_int64] = []
    if not shlex_needs_quote(bs):
        i0: int = 0
        while i0 < n:
            out.append(bs[i0])
            i0 = i0 + 1
        return out
    out.append(39)
    i: int = 0
    while i < n:
        ch: c_int64 = bs[i]
        if _is_single_quote(ch):
            # Replace ' with '"'"'
            out.append(39)
            out.append(34)
            out.append(39)
            out.append(34)
            out.append(39)
        else:
            out.append(ch)
        i = i + 1
    out.append(39)
    return out


# ── textwrap.dedent common leading whitespace margin ────────────


def dedent_min_indent_bytes(bs: List[c_int64]) -> int:
    """Compute length of the longest common leading [ \\t] prefix of non-blank lines."""
    if CHECKER.pre:
        len(bs) >= 0
    if CHECKER.post:
        result >= 0 and result <= len(bs)
    n: int = len(bs)
    has_margin: bool = False
    m_start: int = 0
    m_len: int = 0
    i: int = 0
    while i < n:
        line_start: int = i
        while i < n and _is_space_or_tab(bs[i]):
            i = i + 1
        ind_len: int = i - line_start
        # Check if line is blank (only spaces/tabs until '\n' or EOF)
        is_blank: bool = True
        if i < n:
            is_blank = _is_newline(bs[i])
        while i < n and not _is_newline(bs[i]):
            i = i + 1
        if i < n:
            i = i + 1
        if is_blank:
            continue
        if not has_margin:
            has_margin = True
            m_start = line_start
            m_len = ind_len
        else:
            lim: int = m_len
            if ind_len < lim:
                lim = ind_len
            k: int = 0
            while k < lim and bs[m_start + k] == bs[line_start + k]:
                k = k + 1
            m_len = k
    if m_len > n:
        return n
    else:
        return m_len


# ── string.capwords for ASCII bytes ─────────────────────────────


def capwords_bytes(bs: List[c_int64]) -> List[c_int64]:
    """Split ASCII bytes on whitespace, capitalize each word, join with ' '."""
    n: int = len(bs)
    out: List[c_int64] = []
    i: int = 0
    wrote_word: bool = False
    while i < n:
        while i < n and _is_ascii_ws(bs[i]):
            i = i + 1
        if i >= n:
            break
        if wrote_word:
            out.append(32)
        out.append(_to_ascii_upper(bs[i]))
        i = i + 1
        while i < n and not _is_ascii_ws(bs[i]):
            out.append(_to_ascii_lower(bs[i]))
            i = i + 1
        wrote_word = True
    return out


# ── Verification helpers & Lean 4 lemmas ────────────────────────


def _bytes_eq(a: List[c_int64], b: List[c_int64]) -> bool:
    if len(a) != len(b):
        return False
    i: int = 0
    n: int = len(a)
    while i < n:
        if a[i] != b[i]:
            return False
        i = i + 1
    return True


def _check_shlex_quoted_safe(bs: List[c_int64]) -> bool:
    q: List[c_int64] = shlex_quote_bytes(bs)
    nq: int = len(q)
    if nq == 0:
        return False
    if not shlex_needs_quote(bs):
        return _bytes_eq(q, bs)
    return _is_single_quote(q[0]) and _is_single_quote(q[nq - 1])


def check_fnmatch_star_qmark() -> bool:
    # "*.py" matches "foo.py", not "foo.rs"
    c1: bool = fnmatch_bytes([42, 46, 112, 121], [102, 111, 111, 46, 112, 121])
    c2: bool = not fnmatch_bytes([42, 46, 112, 121], [102, 111, 111, 46, 114, 115])
    # "a?c" matches "abc", not "ac", not "abbc"
    c3: bool = fnmatch_bytes([97, 63, 99], [97, 98, 99])
    c4: bool = not fnmatch_bytes([97, 63, 99], [97, 99])
    c5: bool = not fnmatch_bytes([97, 63, 99], [97, 98, 98, 99])
    # "*" matches empty
    c6: bool = fnmatch_bytes([42], [])
    return c1 and c2 and c3 and c4 and c5 and c6


def check_fnmatch_char_classes() -> bool:
    # "[a-z]" matches "m", not "5"
    c1: bool = fnmatch_bytes([91, 97, 45, 122, 93], [109])
    c2: bool = not fnmatch_bytes([91, 97, 45, 122, 93], [53])
    # "[!0-9]" matches "x", not "7"
    c3: bool = fnmatch_bytes([91, 33, 48, 45, 57, 93], [120])
    c4: bool = not fnmatch_bytes([91, 33, 48, 45, 57, 93], [55])
    # "[]]" matches "]" (literal ] as first char)
    c5: bool = fnmatch_bytes([91, 93, 93], [93])
    # "[!]]" matches "a", not "]"
    c6: bool = fnmatch_bytes([91, 33, 93, 93], [97])
    c7: bool = not fnmatch_bytes([91, 33, 93, 93], [93])
    # Unclosed "[" matches literal "["
    c8: bool = fnmatch_bytes([91, 97], [91, 97])
    return c1 and c2 and c3 and c4 and c5 and c6 and c7 and c8


def check_shlex_needs_quote() -> bool:
    # "" needs quoting
    c1: bool = shlex_needs_quote([])
    # "abc_123/foo.py" is safe
    c2: bool = not shlex_needs_quote(
        [97, 98, 99, 95, 49, 50, 51, 47, 102, 111, 111, 46, 112, 121]
    )
    # "a b" needs quoting
    c3: bool = shlex_needs_quote([97, 32, 98])
    # "a;b" needs quoting
    c4: bool = shlex_needs_quote([97, 59, 98])
    # "@%+=:,./-" are all safe
    c5: bool = not shlex_needs_quote([64, 37, 43, 61, 58, 44, 46, 47, 45])
    return c1 and c2 and c3 and c4 and c5


def check_shlex_quote_safety() -> bool:
    # "" -> "''"
    c1: bool = _bytes_eq(shlex_quote_bytes([]), [39, 39])
    # "abc" -> "abc"
    c2: bool = _bytes_eq(shlex_quote_bytes([97, 98, 99]), [97, 98, 99])
    # "a b" -> "'a b'"
    c3: bool = _bytes_eq(shlex_quote_bytes([97, 32, 98]), [39, 97, 32, 98, 39])
    # "a'b" -> "'a'\"'\"'b'"
    c4: bool = _bytes_eq(
        shlex_quote_bytes([97, 39, 98]),
        [39, 97, 39, 34, 39, 34, 39, 98, 39],
    )
    c5: bool = _check_shlex_quoted_safe([])
    c6: bool = _check_shlex_quoted_safe([97, 32, 98])
    c7: bool = _check_shlex_quoted_safe([97, 39, 98])
    return c1 and c2 and c3 and c4 and c5 and c6 and c7


def check_capwords_cases() -> bool:
    # "  hello   wORLD\t!" -> "Hello World !"
    c1: bool = _bytes_eq(
        capwords_bytes([32, 32, 104, 101, 108, 108, 111, 32, 32, 32, 119, 79, 82, 76, 68, 9, 33]),
        [72, 101, 108, 108, 111, 32, 87, 111, 114, 108, 100, 32, 33],
    )
    # "" -> ""
    c2: bool = _bytes_eq(capwords_bytes([]), [])
    # "   \t\n  " -> ""
    c3: bool = _bytes_eq(capwords_bytes([32, 32, 32, 9, 10, 32, 32]), [])
    # "a" -> "A"
    c4: bool = _bytes_eq(capwords_bytes([97]), [65])
    return c1 and c2 and c3 and c4


def check_dedent_margin_cases() -> bool:
    # "  a\n    b\n  \n   c" -> 2
    c1: bool = (
        dedent_min_indent_bytes(
            [32, 32, 97, 10, 32, 32, 32, 32, 98, 10, 32, 32, 10, 32, 32, 32, 99]
        )
        == 2
    )
    # " \ta\n  b" -> 1 (common prefix is " ")
    c2: bool = dedent_min_indent_bytes([32, 9, 97, 10, 32, 32, 98]) == 1
    # " a\n\tb" -> 0
    c3: bool = dedent_min_indent_bytes([32, 97, 10, 9, 98]) == 0
    # "" -> 0
    c4: bool = dedent_min_indent_bytes([]) == 0
    return c1 and c2 and c3 and c4


@lemma
@by("native_decide")
def lemma_fnmatch_star_qmark() -> bool:
    return check_fnmatch_star_qmark()


@lemma
@by("native_decide")
def lemma_fnmatch_char_classes() -> bool:
    return check_fnmatch_char_classes()


@lemma
@by("native_decide")
def lemma_shlex_needs_quote() -> bool:
    return check_shlex_needs_quote()


@lemma
@by("native_decide")
def lemma_shlex_quote_safety() -> bool:
    return check_shlex_quote_safety()


@lemma
@by("native_decide")
def lemma_capwords_bytes() -> bool:
    return check_capwords_cases()


@lemma
@by("native_decide")
def lemma_dedent_margin() -> bool:
    return check_dedent_margin_cases()
