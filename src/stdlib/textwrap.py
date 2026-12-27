"""Text wrapping and filling, with dedent backed by Rust FFI + Lean 4 verified core."""

from __future__ import annotations

import re
from typing import Callable, List, Optional

from ._cffi_util import load_rust_ffi

__all__ = ["TextWrapper", "wrap", "fill", "dedent", "indent", "shorten"]

_CDEF = """
    size_t py_text_dedent_margin(const uint8_t* s, size_t s_len);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_whitespace = "\t\n\x0b\x0c\r "
_whitespace_only_re = re.compile(r"^[ \t]+$", re.MULTILINE)
_unicode_whitespace_trans = dict.fromkeys(map(ord, _whitespace), ord(" "))

_wordsep_re = re.compile(
    r"""
    ( # any whitespace
      %(ws)s+
    | # em-dash between words
      (?<=%(wp)s) -{2,} (?=\w)
    | # word, possibly hyphenated
      %(nws)s+? (?:
        # hyphenated word
          -(?: (?<=%(lt)s{2}-) | (?<=%(lt)s-%(lt)s-))
          (?= %(lt)s -? %(lt)s)
        | # end of word
          (?=%(ws)s|\Z)
        | # em-dash
          (?<=%(wp)s) (?=-{2,}\w)
        )
    )"""
    % {
        "ws": r"[\t\n\x0b\x0c\r ]",
        "nws": r"[^\t\n\x0b\x0c\r ]",
        "wp": r"[\w!\"'&.,?]",
        "lt": r"[\w!'\"&.,?]",
    },
    re.VERBOSE,
)

_wordsep_simple_re = re.compile(r"([\t\n\x0b\x0c\r ]+)")

_sentence_end_re = re.compile(r"[a-z]" r"[\.\!\?]" r"[\"\']?" r"\Z")


class TextWrapper:
    """Object for wrapping/filling text."""

    unicode_whitespace_trans = _unicode_whitespace_trans
    uspace = ord(" ")
    wordsep_re = _wordsep_re
    wordsep_simple_re = _wordsep_simple_re
    sentence_end_re = _sentence_end_re

    def __init__(
        self,
        width: int = 70,
        initial_indent: str = "",
        subsequent_indent: str = "",
        expand_tabs: bool = True,
        replace_whitespace: bool = True,
        fix_sentence_endings: bool = False,
        break_long_words: bool = True,
        drop_whitespace: bool = True,
        break_on_hyphens: bool = True,
        tabsize: int = 8,
        *,
        max_lines: Optional[int] = None,
        placeholder: str = " [...]",
    ) -> None:
        self.width = width
        self.initial_indent = initial_indent
        self.subsequent_indent = subsequent_indent
        self.expand_tabs = expand_tabs
        self.replace_whitespace = replace_whitespace
        self.fix_sentence_endings = fix_sentence_endings
        self.break_long_words = break_long_words
        self.drop_whitespace = drop_whitespace
        self.break_on_hyphens = break_on_hyphens
        self.tabsize = tabsize
        self.max_lines = max_lines
        self.placeholder = placeholder

    def _munge_whitespace(self, text: str) -> str:
        if self.expand_tabs:
            text = text.expandtabs(self.tabsize)
        if self.replace_whitespace:
            text = text.translate(self.unicode_whitespace_trans)
        return text

    def _split(self, text: str) -> List[str]:
        if self.break_on_hyphens is True:
            chunks = self.wordsep_re.split(text)
        else:
            chunks = self.wordsep_simple_re.split(text)
        chunks = [c for c in chunks if c]
        return chunks

    def _fix_sentence_endings(self, chunks: List[str]) -> None:
        i = 0
        patsearch = self.sentence_end_re.search
        while i < len(chunks) - 1:
            if chunks[i + 1] == " " and patsearch(chunks[i]):
                chunks[i + 1] = "  "
                i += 2
            else:
                i += 1

    def _handle_long_word(
        self, reversed_chunks: List[str], cur_line: List[str], cur_len: int, width: int
    ) -> None:
        if width < 1:
            space_left = 1
        else:
            space_left = width - cur_len
        if self.break_long_words:
            end = space_left
            chunk = reversed_chunks[-1]
            if self.max_lines is not None and len(chunk) > space_left:
                pass
            cur_line.append(chunk[:end])
            reversed_chunks[-1] = chunk[end:]
        elif not cur_line:
            cur_line.append(reversed_chunks.pop())

    def _wrap_chunks(self, chunks: List[str]) -> List[str]:
        lines: List[str] = []
        if self.width <= 0:
            raise ValueError("invalid width %r (must be > 0)" % self.width)
        if self.max_lines is not None:
            if self.max_lines > 1:
                indent = self.subsequent_indent
            else:
                indent = self.initial_indent
            if len(indent) + len(self.placeholder.lstrip()) > self.width:
                raise ValueError("placeholder too large for max width")

        chunks.reverse()
        while chunks:
            cur_line: List[str] = []
            cur_len = 0
            if lines:
                indent = self.subsequent_indent
            else:
                indent = self.initial_indent
            width = self.width - len(indent)

            if self.drop_whitespace and chunks[-1].strip() == "" and lines:
                del chunks[-1]

            while chunks:
                l = len(chunks[-1])
                if cur_len + l <= width:
                    cur_line.append(chunks.pop())
                    cur_len += l
                else:
                    break

            if chunks and len(chunks[-1]) > width:
                self._handle_long_word(chunks, cur_line, cur_len, width)
                cur_len = sum(map(len, cur_line))

            if self.drop_whitespace and cur_line and cur_line[-1].strip() == "":
                cur_len -= len(cur_line[-1])
                del cur_line[-1]

            if cur_line:
                if (
                    self.max_lines is None
                    or len(lines) + 1 < self.max_lines
                    or (
                        not chunks
                        or self.drop_whitespace
                        and len(chunks) == 1
                        and not chunks[0].strip()
                    )
                    and cur_len <= width
                ):
                    lines.append(indent + "".join(cur_line))
                else:
                    while cur_line:
                        if (
                            cur_line[-1].strip()
                            and cur_len + len(self.placeholder) <= width
                        ):
                            cur_line.append(self.placeholder)
                            lines.append(indent + "".join(cur_line))
                            break
                        cur_len -= len(cur_line[-1])
                        del cur_line[-1]
                    else:
                        if lines:
                            prev_line = lines[-1].rstrip()
                            if len(prev_line) + len(self.placeholder) <= self.width:
                                lines[-1] = prev_line + self.placeholder
                                break
                        lines.append(indent + self.placeholder.lstrip())
                    break
        return lines

    def _split_chunks(self, text: str) -> List[str]:
        text = self._munge_whitespace(text)
        return self._split(text)

    def wrap(self, text: str) -> List[str]:
        """Reformat the single paragraph in 'text' so it fits in lines of <= width."""
        chunks = self._split_chunks(text)
        if self.fix_sentence_endings:
            self._fix_sentence_endings(chunks)
        return self._wrap_chunks(chunks)

    def fill(self, text: str) -> str:
        """Reformat the single paragraph in 'text' to fit in lines of <= width."""
        return "\n".join(self.wrap(text))


def wrap(text: str, width: int = 70, **kwargs) -> List[str]:
    """Wrap a single paragraph of text, returning a list of wrapped lines."""
    w = TextWrapper(width=width, **kwargs)
    return w.wrap(text)


def fill(text: str, width: int = 70, **kwargs) -> str:
    """Fill a single paragraph of text, returning a new string."""
    w = TextWrapper(width=width, **kwargs)
    return w.fill(text)


def shorten(text: str, width: int, **kwargs) -> str:
    """Collapse and truncate the given text to fit in the given width."""
    w = TextWrapper(width=width, max_lines=1, **kwargs)
    return w.fill(" ".join(text.strip().split()))


def dedent(text: str) -> str:
    """Remove any common leading whitespace from every line in `text`."""
    text = _whitespace_only_re.sub("", text)
    if not text:
        return text
    raw = text.encode("utf-8", "surrogatepass")
    margin_len = int(_lib.py_text_dedent_margin(raw, len(raw)))
    if margin_len == 0:
        return text
    # Determine exact margin prefix from first non-empty line
    # (margin_len is in ASCII bytes: only ' ' and '\t' are counted)
    margin = ""
    for line in text.split("\n"):
        if line:
            margin = line[:margin_len]
            break
    if not margin:
        return text
    return re.sub(r"(?m)^" + re.escape(margin), "", text)


def indent(
    text: str, prefix: str, predicate: Optional[Callable[[str], bool]] = None
) -> str:
    """Adds 'prefix' to the beginning of selected lines in 'text'."""
    if predicate is None:

        def _default_pred(line: str) -> bool:
            return bool(line.strip())

        pred: Callable[[str], bool] = _default_pred
    else:
        pred = predicate

    def prefixed_lines():
        for line in text.splitlines(True):
            yield prefix + line if pred(line) else line

    return "".join(prefixed_lines())
