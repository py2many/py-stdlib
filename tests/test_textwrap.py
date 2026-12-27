import textwrap as py_textwrap

import pytest

from stdlib import textwrap as my_textwrap


def test_wrap_and_fill_basic():
    samples = [
        "",
        "   ",
        "hello world",
        "The quick brown fox jumps over the lazy dog. " * 4,
        "supercalifragilisticexpialidocious end",
        "word1-word2-word3 word4--word5 foo\tbar\nbaz",
        "Line one.\nLine two.  Line three.\r\nLine four.",
    ]
    widths = [10, 20, 40, 70]
    for s in samples:
        for w in widths:
            assert my_textwrap.wrap(s, width=w) == py_textwrap.wrap(s, width=w)
            assert my_textwrap.fill(s, width=w) == py_textwrap.fill(s, width=w)


def test_textwrapper_options():
    text = "  alpha\tbeta gamma-delta epsilon-zeta verylongwordhere end."
    option_sets = [
        dict(width=18, initial_indent="> ", subsequent_indent="  "),
        dict(width=18, expand_tabs=False, replace_whitespace=False),
        dict(width=12, break_long_words=False),
        dict(width=14, break_on_hyphens=False),
        dict(width=18, drop_whitespace=False),
        dict(width=25, max_lines=2, placeholder="..."),
        dict(width=25, max_lines=1, placeholder=" [...]"),
        dict(width=30, tabsize=4, initial_indent="* ", subsequent_indent="- "),
    ]
    for opts in option_sets:
        mw = my_textwrap.TextWrapper(**opts)
        pw = py_textwrap.TextWrapper(**opts)
        assert mw.wrap(text) == pw.wrap(text), opts
        assert mw.fill(text) == pw.fill(text), opts


def test_textwrapper_errors():
    with pytest.raises(ValueError):
        my_textwrap.wrap("abc", width=0)
    with pytest.raises(ValueError):
        my_textwrap.wrap("abc", width=5, max_lines=1, placeholder=" [too long]")


def test_dedent_differential():
    samples = [
        "",
        "no indent",
        "    single line",
        "    line 1\n    line 2\n        line 3",
        "    line 1\n  \n    line 2\n\t\n      line 3",
        " \tline 1\n  line 2",
        " line 1\n\tline 2",
        "\n\n   a\n   b\n\n",
        "   \n   \n",
        "  a\n  b\n  c\n",
        "  hello\r\n  world\r\n",
    ]
    for s in samples:
        assert my_textwrap.dedent(s) == py_textwrap.dedent(s), repr(s)


def test_indent_differential():
    samples = [
        "",
        "hello",
        "hello\nworld",
        "hello\n\nworld\n  \nend\n",
        "a\r\nb\r\nc",
    ]
    for s in samples:
        assert my_textwrap.indent(s, "> ") == py_textwrap.indent(s, "> ")
        assert my_textwrap.indent(s, "+ ", lambda line: True) == py_textwrap.indent(
            s, "+ ", lambda line: True
        )
        assert my_textwrap.indent(
            s, "# ", lambda line: line.startswith("h")
        ) == py_textwrap.indent(s, "# ", lambda line: line.startswith("h"))


def test_shorten_differential():
    samples = [
        ("Hello  world!", 12, {}),
        ("Hello  world!", 11, {}),
        ("Hello  world!", 10, {"placeholder": "..."}),
        ("   \t\n  ", 10, {}),
        ("a b c d e f", 7, {"placeholder": ".."}),
        ("one two three four", 15, {"initial_indent": ">> "}),
    ]
    for text, width, kwargs in samples:
        assert my_textwrap.shorten(text, width, **kwargs) == py_textwrap.shorten(
            text, width, **kwargs
        )
