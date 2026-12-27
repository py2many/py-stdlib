"""Differential tests for stdlib.configparser against CPython configparser."""

import configparser as py_cp
import io

import pytest

from stdlib import configparser as s_cp

SAMPLE_INI = """
# Top-level comment
; Semicolon comment
[DEFAULT]
base = /srv
shared = yes
port = 8080

[app]
name = myapp
dir = %(base)s/%(name)s
ratio = 0.75
enabled = true
disabled = off
alt_delim : colon_value
multiline = line one
    line two
    line three
pct = 100%%

[empty]
"""


def test_read_string_and_getters_differential():
    sc = s_cp.ConfigParser()
    pc = py_cp.ConfigParser()
    sc.read_string(SAMPLE_INI)
    pc.read_string(SAMPLE_INI)

    assert sc.sections() == pc.sections()
    for sec in pc.sections():
        assert sc.has_section(sec) == pc.has_section(sec)
        assert sc.options(sec) == pc.options(sec)
        for opt in pc.options(sec):
            assert sc.has_option(sec, opt) == pc.has_option(sec, opt)
            assert sc.get(sec, opt) == pc.get(sec, opt)
            assert sc.get(sec, opt, raw=True) == pc.get(sec, opt, raw=True)
            assert sc[sec][opt] == pc[sec][opt]

    assert sc.getint("DEFAULT", "port") == pc.getint("DEFAULT", "port")
    assert sc.getfloat("app", "ratio") == pc.getfloat("app", "ratio")
    assert sc.getboolean("app", "enabled") is pc.getboolean("app", "enabled")
    assert sc.getboolean("app", "disabled") is pc.getboolean("app", "disabled")
    assert sc.getboolean("app", "shared") is pc.getboolean("app", "shared")
    assert sc.get("app", "missing", fallback="fb") == "fb"
    assert sc.get("no_such", "opt", fallback=None) is None


def test_read_dict_mutate_and_write_roundtrip():
    data = {
        "DEFAULT": {"host": "localhost"},
        "db": {"url": "http://%(host)s:5432", "pool": 5},
    }
    sc = s_cp.ConfigParser()
    pc = py_cp.ConfigParser()
    sc.read_dict(data)
    pc.read_dict(data)

    sc.add_section("cache")
    pc.add_section("cache")
    sc.set("cache", "ttl", "60")
    pc.set("cache", "ttl", "60")

    sbuf, pbuf = io.StringIO(), io.StringIO()
    sc.write(sbuf)
    pc.write(pbuf)
    assert sbuf.getvalue() == pbuf.getvalue()

    sc2 = s_cp.ConfigParser()
    sc2.read_string(sbuf.getvalue())
    assert sc2["db"]["url"] == "http://localhost:5432"
    assert sc2.getint("cache", "ttl") == 60

    assert sc2.remove_option("cache", "ttl") is True
    assert sc2.remove_option("cache", "ttl") is False
    assert sc2.remove_section("cache") is True
    assert sc2.remove_section("cache") is False


def test_read_file_on_disk(tmp_path):
    p = tmp_path / "settings.ini"
    p.write_text(SAMPLE_INI, encoding="utf-8")

    sc = s_cp.ConfigParser()
    pc = py_cp.ConfigParser()
    assert sc.read([str(p), str(tmp_path / "missing.ini")]) == pc.read(
        [str(p), str(tmp_path / "missing.ini")]
    )
    assert sc["app"]["dir"] == "/srv/myapp"


def test_mapping_protocol_and_errors():
    sc = s_cp.ConfigParser()
    sc["sec"] = {"k": "v"}
    assert "sec" in sc
    assert "DEFAULT" in sc
    assert len(sc) == 2
    assert list(sc) == ["DEFAULT", "sec"]
    assert sc["sec"]["k"] == "v"
    del sc["sec"]
    assert "sec" not in sc

    with pytest.raises(s_cp.NoSectionError):
        sc.get("nope", "k")
    with pytest.raises(s_cp.InterpolationDepthError):
        cyc = s_cp.ConfigParser()
        cyc.read_string("[s]\na = %(b)s\nb = %(a)s\n")
        cyc.get("s", "a")
    with pytest.raises(s_cp.MissingSectionHeaderError):
        bad = s_cp.ConfigParser()
        bad.read_string("orphan = 1\n")
