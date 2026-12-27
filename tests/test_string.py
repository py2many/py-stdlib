import string as py_string

import pytest

from stdlib import string as my_string


def test_string_constants_exact():
    for attr in (
        "ascii_letters",
        "ascii_lowercase",
        "ascii_uppercase",
        "digits",
        "hexdigits",
        "octdigits",
        "punctuation",
        "whitespace",
        "printable",
    ):
        assert getattr(my_string, attr) == getattr(py_string, attr), attr


def test_capwords_differential():
    samples = [
        "",
        "   ",
        "hello world",
        "  hello   wORLD\tfoo\nBAR  ",
        "a",
        "123abc DEF_ghi",
        "café au lait",
    ]
    for s in samples:
        assert my_string.capwords(s) == py_string.capwords(s), repr(s)
    for s, sep in [
        ("one,two,three", ","),
        ("a::b::c", "::"),
        ("foo-BAR-baz", "-"),
        ("", ","),
    ]:
        assert my_string.capwords(s, sep) == py_string.capwords(s, sep), (s, sep)


def test_template_substitute_differential():
    cases = [
        ("$who likes $what", {"who": "tim", "what": "kung pao"}, {}),
        ("${who}s like $$${what}", {"who": "cat", "what": "100"}, {}),
        ("$a + $b = $c", {"a": 1, "b": 2}, {"b": 20, "c": 21}),
        ("no placeholders here", {}, {}),
        ("$_x1 ${_y2} $$", {"_x1": "ok", "_y2": "fine"}, {}),
        ("literal $$ only", {}, {}),
    ]
    for tmpl, mapping, kw in cases:
        mt = my_string.Template(tmpl)
        pt = py_string.Template(tmpl)
        assert mt.substitute(mapping, **kw) == pt.substitute(mapping, **kw)
        assert mt.safe_substitute(mapping, **kw) == pt.safe_substitute(mapping, **kw)
        assert mt.is_valid() == pt.is_valid()
        assert mt.get_identifiers() == pt.get_identifiers()


def test_template_safe_substitute_and_errors():
    invalid_cases = [
        "trailing $",
        "bad $123",
        "empty ${}",
        "unclosed ${foo",
        "space $ foo",
    ]
    for tmpl in invalid_cases:
        mt = my_string.Template(tmpl)
        pt = py_string.Template(tmpl)
        assert mt.safe_substitute({"foo": "bar"}) == pt.safe_substitute({"foo": "bar"})
        assert mt.is_valid() == pt.is_valid()
        with pytest.raises(ValueError):
            mt.substitute({"foo": "bar"})

    with pytest.raises(KeyError):
        my_string.Template("$missing").substitute({})

    assert my_string.Template("$a ${b}").safe_substitute(a="1") == "1 ${b}"


def test_template_custom_subclass():
    class PercentTemplate(my_string.Template):
        delimiter = "%"

    class PyPercentTemplate(py_string.Template):
        delimiter = "%"

    assert PercentTemplate("%name %%").substitute(name="x") == PyPercentTemplate(
        "%name %%"
    ).substitute(name="x")
