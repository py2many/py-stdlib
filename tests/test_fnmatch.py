import fnmatch as py_fnmatch

import pytest

from stdlib import fnmatch as my_fnmatch


def test_fnmatchcase_star_qmark_and_literals():
    cases = [
        ("foo.py", "*.py"),
        ("foo.rs", "*.py"),
        ("foo.py", "foo.?y"),
        ("foo.py", "foo.?"),
        ("a", "?"),
        ("", "?"),
        ("", "*"),
        ("abc", "a*c"),
        ("ac", "a*c"),
        ("abbbc", "a*b*c"),
        ("a/b/c.txt", "*.txt"),
        ("a\nb", "a?b"),
        ("a\nb", "a*b"),
        ("FOO.PY", "*.py"),
        ("FOO.PY", "*.PY"),
    ]
    for name, pat in cases:
        assert my_fnmatch.fnmatchcase(name, pat) == py_fnmatch.fnmatchcase(name, pat), (
            name,
            pat,
        )
        assert my_fnmatch.fnmatch(name, pat) == py_fnmatch.fnmatch(name, pat), (
            name,
            pat,
        )


def test_fnmatchcase_char_classes():
    cases = [
        ("a", "[abc]"),
        ("d", "[abc]"),
        ("m", "[a-z]"),
        ("5", "[a-z]"),
        ("7", "[!0-9]"),
        ("x", "[!0-9]"),
        ("]", "[]]"),
        ("a", "[]]"),
        ("a", "[!]]"),
        ("]", "[!]]"),
        ("]", "[]a]"),
        ("a", "[]a]"),
        ("b", "[]a]"),
        ("-", "[-a]"),
        ("a", "[-a]"),
        ("-", "[a-]"),
        ("a", "[a-]"),
        ("]", "[]-a]"),
        ("^", "[]-a]"),
        ("_", "[]-a]"),
        ("a", "[]-a]"),
        ("b", "[]-a]"),
        ("[a", "[a"),
        ("[]", "[]"),
        ("a", "[]"),
        ("[!]", "[!]"),
        ("a", "[!]"),
        ("z", "[z-a]"),
    ]
    for name, pat in cases:
        assert my_fnmatch.fnmatchcase(name, pat) == py_fnmatch.fnmatchcase(name, pat), (
            name,
            pat,
        )


def test_fnmatch_bytes_and_unicode():
    for name, pat in [
        (b"hello.py", b"*.py"),
        (b"hello.txt", b"h[a-e]llo.*"),
        (b"a]b", b"a[]]b"),
        ("café.txt", "caf?.txt"),
        ("αβγ", "α?γ"),
        ("αβγ", "[!δ]*"),
    ]:
        assert my_fnmatch.fnmatchcase(name, pat) == py_fnmatch.fnmatchcase(name, pat), (
            name,
            pat,
        )


def test_fnmatch_type_error():
    with pytest.raises(TypeError):
        my_fnmatch.fnmatchcase("abc", b"abc")  # type: ignore[arg-type]


def test_filter_differential():
    names = ["foo.py", "bar.rs", "baz.py", "test_1.py", "test_12.py", "FOO.PY"]
    for pat in ["*.py", "test_?.py", "[fb]*.py", "[!t]*", "*.txt"]:
        assert my_fnmatch.filter(names, pat) == py_fnmatch.filter(names, pat)

    bnames = [b"a.txt", b"b.py", b"c.txt"]
    assert my_fnmatch.filter(bnames, b"*.txt") == py_fnmatch.filter(bnames, b"*.txt")
