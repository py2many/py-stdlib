"""Differential tests for stdlib.urllib.parse against CPython urllib.parse."""

import urllib.parse as py_parse

import pytest

from stdlib.urllib import parse as s_parse


@pytest.mark.parametrize(
    "url",
    [
        "https://user:pass@Example.COM:8080/a/b;param?k=1&v=2#frag",
        "http://[::1]:8000/test?x=hello",
        "ftp://ftp.example.com/dir/file.txt",
        "/relative/path?foo=bar#top",
        "mailto:user@example.com",
        "http://example.com",
        "http://user@example.com/path",
        "//cdn.example.com/static/app.js",
        "http://example.com:80/",
        "",
    ],
)
def test_urlparse_urlunparse_differential(url):
    got = s_parse.urlparse(url)
    exp = py_parse.urlparse(url)
    assert tuple(got) == tuple(exp)
    assert got.scheme == exp.scheme
    assert got.netloc == exp.netloc
    assert got.path == exp.path
    assert got.params == exp.params
    assert got.query == exp.query
    assert got.fragment == exp.fragment
    assert got.hostname == exp.hostname
    assert got.port == exp.port
    assert got.username == exp.username
    assert got.password == exp.password
    assert got.geturl() == exp.geturl()
    assert s_parse.urlunparse(got) == py_parse.urlunparse(exp)


def test_urlparse_invalid_port():
    res = s_parse.urlparse("http://example.com:99999/")
    with pytest.raises(ValueError):
        _ = res.port
    res2 = s_parse.urlparse("http://example.com:abc/")
    with pytest.raises(ValueError):
        _ = res2.port


@pytest.mark.parametrize(
    "base,rel",
    [
        ("http://example.com/a/b/c", "d"),
        ("http://example.com/a/b/c", "/root"),
        ("http://example.com/a/b/c", "../up"),
        ("http://example.com/a/b/c", "../../top"),
        ("http://example.com/a/b/c", "./same"),
        ("http://example.com/a/b/c?x=1", "?y=2"),
        ("http://example.com/a/b/c?x=1", "#frag"),
        ("http://example.com/a/b/c", "//other.org/x"),
        ("http://example.com/a/b/c", "https://secure.org/z"),
        ("http://example.com/a/b/c", ""),
        ("", "http://example.com/x"),
        ("http://example.com/a/b/", ".."),
        ("http://example.com/a/b/", "."),
        ("http://example.com/a/b/c", "/a/./b/../c"),
    ],
)
def test_urljoin_differential(base, rel):
    assert s_parse.urljoin(base, rel) == py_parse.urljoin(base, rel)


@pytest.mark.parametrize(
    "text,safe",
    [
        ("hello world", "/"),
        ("a/b/c?d=e&f=g", "/"),
        ("a/b/c?d=e&f=g", ""),
        ("café résumé 日本語", "/"),
        ("AZaz09-._~", ""),
        ("100% pure + simple!", ""),
        ("", "/"),
    ],
)
def test_quote_unquote_differential(text, safe):
    q = s_parse.quote(text, safe=safe)
    assert q == py_parse.quote(text, safe=safe)
    assert s_parse.unquote(q) == py_parse.unquote(q) == text

    qp = s_parse.quote_plus(text, safe=safe)
    assert qp == py_parse.quote_plus(text, safe=safe)
    assert s_parse.unquote_plus(qp) == py_parse.unquote_plus(qp) == text


def test_quote_bytes_and_unquote_invalid():
    raw = b"\x00\x7f\x80\xffhello world"
    assert s_parse.quote(raw) == py_parse.quote(raw)
    assert s_parse.unquote("abc%ZZ%20%2") == py_parse.unquote("abc%ZZ%20%2")
    assert s_parse.unquote("100% café %C3%A9") == py_parse.unquote("100% café %C3%A9")


def test_urlencode_and_parse_qs_differential():
    cases = [
        {"a": "hello world", "b": "1&2=3"},
        [("k", "v1"), ("k", "v2"), ("sp", "a + b")],
        {"empty": "", "num": 42},
    ]
    for q in cases:
        enc = s_parse.urlencode(q)
        assert enc == py_parse.urlencode(q)
        assert s_parse.parse_qs(enc) == py_parse.parse_qs(enc)
        assert s_parse.parse_qsl(enc) == py_parse.parse_qsl(enc)
        assert s_parse.parse_qs(enc, keep_blank_values=True) == py_parse.parse_qs(
            enc, keep_blank_values=True
        )

    multi = {"tag": ["py", "rust", "lean 4"], "x": "1"}
    enc_seq = s_parse.urlencode(multi, doseq=True)
    assert enc_seq == py_parse.urlencode(multi, doseq=True)
    assert s_parse.parse_qs(enc_seq) == py_parse.parse_qs(enc_seq)

    enc_quote = s_parse.urlencode({"a": "hello world"}, quote_via=s_parse.quote)
    assert enc_quote == py_parse.urlencode(
        {"a": "hello world"}, quote_via=py_parse.quote
    )

    with pytest.raises(ValueError):
        s_parse.parse_qs("a=1&b", strict_parsing=True)
    with pytest.raises(ValueError):
        s_parse.parse_qs("a=1&b=2&c=3", max_num_fields=2)
