# Verified logging level filtering, CLI token classification,
# and os.path.splitext split-index logic for stdlib.logging / argparse / os.path.

from ctypes import c_int64
from typing import Annotated, List

from py2many.theorem import by, lemma

ByteVal = Annotated[int, b -> 0 <= b <= 255]
LogLevel = Annotated[int, lv -> 0 <= lv <= 50]
TokenKind = Annotated[int, k -> 0 <= k <= 3]


def _is_slash(b: c_int64) -> bool:
    return b == 47


def _is_dot(b: c_int64) -> bool:
    return b == 46


def _is_dash(b: c_int64) -> bool:
    return b == 45


def _to_upper(b: c_int64) -> c_int64:
    if b >= 97 and b <= 122:
        return b - 32
    return b


def log_should_emit(record_level: c_int64, effective_level: c_int64) -> bool:
    """Return True if a record at `record_level` passes threshold `effective_level`."""
    if effective_level <= 0:
        return record_level >= 0
    return record_level >= effective_level


def log_effective_level(own_level: c_int64, parent_level: c_int64) -> c_int64:
    """Resolve logger effective level: own level if non-zero, otherwise parent level."""
    if own_level != 0:
        return own_level
    return parent_level


def _ascii_eq_ci(xs: List[c_int64], ys: List[c_int64]) -> bool:
    if len(xs) != len(ys):
        return False
    n: int = len(xs)
    i: int = 0
    while i < n:
        if _to_upper(xs[i]) != _to_upper(ys[i]):
            return False
        i = i + 1
    return True


def log_parse_level(name: List[c_int64]) -> c_int64:
    """Parse ASCII log level name into numeric level (or -1 if unknown)."""
    r: c_int64 = 0
    r = r - 1
    # "NOTSET"
    if _ascii_eq_ci(name, [78, 79, 84, 83, 69, 84]):
        r = 0
    # "DEBUG"
    elif _ascii_eq_ci(name, [68, 69, 66, 85, 71]):
        r = 10
    # "INFO"
    elif _ascii_eq_ci(name, [73, 78, 70, 79]):
        r = 20
    # "WARNING" / "WARN"
    elif _ascii_eq_ci(name, [87, 65, 82, 78, 73, 78, 71]):
        r = 30
    elif _ascii_eq_ci(name, [87, 65, 82, 78]):
        r = 30
    # "ERROR"
    elif _ascii_eq_ci(name, [69, 82, 82, 79, 82]):
        r = 40
    # "CRITICAL" / "FATAL"
    elif _ascii_eq_ci(name, [67, 82, 73, 84, 73, 67, 65, 76]):
        r = 50
    elif _ascii_eq_ci(name, [70, 65, 84, 65, 76]):
        r = 50
    return r


def cli_classify_token(tok: List[c_int64]) -> c_int64:
    """Classify a CLI argument token:
    0 = positional (incl. empty and bare '-')
    1 = short option ('-x' or '-abc')
    2 = long option ('--name' or '--name=val')
    3 = end-of-options terminator ('--')
    """
    r: c_int64 = 0
    n: int = len(tok)
    if n >= 2 and _is_dash(tok[0]):
        if _is_dash(tok[1]):
            if n == 2:
                r = 3
            else:
                r = 2
        else:
            r = 1
    return r


def path_splitext_idx(path: List[c_int64]) -> int:
    """Return index splitting `path` into (root, ext) matching POSIX os.path.splitext.

    Handles dotfiles like '.bashrc', '..bashrc', '.a.b', and dotted parent dirs '/a.b/c'.
    """
    n: int = len(path)
    has_sep: bool = False
    has_dot: bool = False
    sep_idx: int = 0
    dot_idx: int = 0
    i: int = 0
    while i < n:
        ch: c_int64 = path[i]
        if _is_slash(ch):
            has_sep = True
            sep_idx = i
        elif _is_dot(ch):
            has_dot = True
            dot_idx = i
        i = i + 1
    if has_dot and (not has_sep or dot_idx > sep_idx):
        filename_idx: int = 0
        if has_sep:
            filename_idx = sep_idx + 1
        while filename_idx < dot_idx:
            if not _is_dot(path[filename_idx]):
                return dot_idx
            filename_idx = filename_idx + 1
    return n


# ── Verification helpers & Lean 4 lemmas ────────────────────────


def check_path_splitext_idx() -> bool:
    # "" -> 0
    c0: bool = path_splitext_idx([]) == 0
    # "foo.py" -> 3
    c1: bool = path_splitext_idx([102, 111, 111, 46, 112, 121]) == 3
    # ".bashrc" -> 7
    c2: bool = path_splitext_idx([46, 98, 97, 115, 104, 114, 99]) == 7
    # "..bashrc" -> 8
    c3: bool = path_splitext_idx([46, 46, 98, 97, 115, 104, 114, 99]) == 8
    # ".foo.bar" -> 4
    c4: bool = path_splitext_idx([46, 102, 111, 111, 46, 98, 97, 114]) == 4
    # "/a.b/c" -> 6
    c5: bool = path_splitext_idx([47, 97, 46, 98, 47, 99]) == 6
    # "/a.b/.c" -> 7
    c6: bool = path_splitext_idx([47, 97, 46, 98, 47, 46, 99]) == 7
    # "/a.b/.c.d" -> 7
    c7: bool = path_splitext_idx([47, 97, 46, 98, 47, 46, 99, 46, 100]) == 7
    # "a/b/c." -> 5
    c8: bool = path_splitext_idx([97, 47, 98, 47, 99, 46]) == 5
    # "a/b/.." -> 6
    c9: bool = path_splitext_idx([97, 47, 98, 47, 46, 46]) == 6
    return c0 and c1 and c2 and c3 and c4 and c5 and c6 and c7 and c8 and c9


def check_log_should_emit() -> bool:
    c1: bool = log_should_emit(20, 20)
    c2: bool = log_should_emit(30, 20)
    c3: bool = not log_should_emit(10, 20)
    c4: bool = log_should_emit(10, 0)
    c5: bool = log_should_emit(50, 40)
    c6: bool = not log_should_emit(30, 40)
    e1: bool = log_effective_level(0, 30) == 30
    e2: bool = log_effective_level(10, 30) == 10
    p1: bool = log_parse_level([100, 101, 98, 117, 103]) == 10
    p2: bool = log_parse_level([73, 78, 70, 79]) == 20
    p3: bool = log_parse_level([87, 65, 82, 78, 73, 78, 71]) == 30
    p4: bool = log_parse_level([69, 82, 82, 79, 82]) == 40
    p5: bool = log_parse_level([67, 82, 73, 84, 73, 67, 65, 76]) == 50
    neg1: c_int64 = 0
    neg1 = neg1 - 1
    p6: bool = log_parse_level([120, 121, 122]) == neg1
    return (
        c1
        and c2
        and c3
        and c4
        and c5
        and c6
        and e1
        and e2
        and p1
        and p2
        and p3
        and p4
        and p5
        and p6
    )


def check_cli_classify_token() -> bool:
    # "" -> 0
    c0: bool = cli_classify_token([]) == 0
    # "-" -> 0
    c1: bool = cli_classify_token([45]) == 0
    # "foo" -> 0
    c2: bool = cli_classify_token([102, 111, 111]) == 0
    # "-v" -> 1
    c3: bool = cli_classify_token([45, 118]) == 1
    # "-abc" -> 1
    c4: bool = cli_classify_token([45, 97, 98, 99]) == 1
    # "--" -> 3
    c5: bool = cli_classify_token([45, 45]) == 3
    # "--verbose" -> 2
    c6: bool = cli_classify_token([45, 45, 118, 101, 114, 98, 111, 115, 101]) == 2
    return c0 and c1 and c2 and c3 and c4 and c5 and c6


@lemma
@by("native_decide")
def lemma_path_splitext_idx() -> bool:
    return check_path_splitext_idx()


@lemma
@by("native_decide")
def lemma_log_should_emit() -> bool:
    return check_log_should_emit()


@lemma
@by("native_decide")
def lemma_cli_classify_token() -> bool:
    return check_cli_classify_token()
