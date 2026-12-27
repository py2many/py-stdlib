import shlex as py_shlex

import pytest

from stdlib import shlex as my_shlex


def test_quote_differential():
    samples = [
        "",
        "simple",
        "abc_123/foo.py",
        "@%+=:,./-",
        "hello world",
        "it's a test",
        "'''",
        'double "quoted"',
        "a; rm -rf /",
        "line1\nline2",
        "café",
        "a'b'c",
        "$HOME",
    ]
    for s in samples:
        assert my_shlex.quote(s) == py_shlex.quote(s), repr(s)


def test_split_posix_differential():
    samples = [
        "",
        "   \t\n  ",
        "a b c",
        "echo \"hello world\" 'single quoted'",
        '"" \'\' a""b',
        "a'b'c",
        "a\\ b c\\nd e\\\nf",
        '"a\\"b\\\\c\\$d\\`e\\f"',
        "foo # not a comment",
        "cmd --flag=value -x /tmp/a.txt",
        "unicode café 日本語",
        '"hello\nworld"',
        "'a\\b\\c'",
    ]
    for s in samples:
        assert my_shlex.split(s) == py_shlex.split(s), repr(s)
        assert my_shlex.split(s, comments=True) == py_shlex.split(
            s, comments=True
        ), repr(s)


def test_split_comments_and_non_posix():
    samples = [
        "# full comment",
        "a # comment\nb c",
        "a#b\nc",
        'a "#notcomment" #yescomment',
        "a 'b' \"c d\" e",
        'a "b\\"c"',
    ]
    for s in samples:
        assert my_shlex.split(s, comments=True, posix=True) == py_shlex.split(
            s, comments=True, posix=True
        ), repr(s)
        assert my_shlex.split(s, comments=False, posix=False) == py_shlex.split(
            s, comments=False, posix=False
        ), repr(s)


def test_split_errors():
    for bad in ["'unclosed", '"unclosed', "trailing\\", '"a\\']:
        with pytest.raises(ValueError):
            py_shlex.split(bad)
        with pytest.raises(ValueError):
            my_shlex.split(bad)

    with pytest.raises(ValueError):
        my_shlex.split(None)


def test_quote_split_roundtrip():
    args = ["", "simple", "two words", "it's", 'a "b" c', "x;y$z", "line1\nline2"]
    joined = my_shlex.join(args)
    assert my_shlex.split(joined) == args
    assert joined == py_shlex.join(args)
