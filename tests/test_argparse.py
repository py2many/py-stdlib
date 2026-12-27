import argparse as cp_ap

import pytest

from stdlib import argparse as st_ap


def _build_parser(mod):
    p = mod.ArgumentParser(prog="tool", description="Demo CLI")
    p.add_argument("input", help="input path")
    p.add_argument("-v", "--verbose", action="count", default=0, help="verbosity")
    p.add_argument("-q", "--quiet", action="store_true", help="quiet mode")
    p.add_argument(
        "--no-color", dest="color", action="store_false", help="disable color"
    )
    p.add_argument("--mode", choices=["fast", "slow"], default="fast", help="run mode")
    p.add_argument("-n", "--num", type=int, default=1, help="count")
    p.add_argument("-t", "--tag", action="append", default=[], help="tags")
    p.add_argument("--flag", action="store_const", const="ON", default="OFF")
    p.add_argument("--pair", nargs=2, type=int, metavar=("A", "B"))
    return p


def test_parse_args_differential():
    argv = [
        "file.txt",
        "-vv",
        "-q",
        "--no-color",
        "--mode=slow",
        "-n5",
        "-t",
        "alpha",
        "--tag=beta",
        "--flag",
        "--pair",
        "10",
        "20",
    ]
    ns_st = _build_parser(st_ap).parse_args(argv)
    ns_cp = _build_parser(cp_ap).parse_args(argv)
    assert vars(ns_st) == vars(ns_cp)


def test_defaults_and_required():
    for mod in (st_ap, cp_ap):
        p = mod.ArgumentParser(prog="req")
        p.add_argument("--token", required=True)
        p.add_argument("item")
        ns = p.parse_args(["--token", "abc", "x"])
        assert ns.token == "abc"
        assert ns.item == "x"
        with pytest.raises(SystemExit):
            p.parse_args(["x"])


def test_nargs_variants():
    argv_cases = [
        ["a"],
        ["a", "b", "c"],
        ["a", "b", "c", "d"],
    ]
    for argv in argv_cases:
        results = []
        for mod in (st_ap, cp_ap):
            p = mod.ArgumentParser(prog="na")
            p.add_argument("first")
            p.add_argument("opt", nargs="?", default="DEF")
            p.add_argument("rest", nargs="*")
            results.append(vars(p.parse_args(argv)))
        assert results[0] == results[1]

    # nargs='+'
    for mod in (st_ap, cp_ap):
        p = mod.ArgumentParser(prog="plus")
        p.add_argument("vals", nargs="+", type=int)
        assert p.parse_args(["1", "2", "3"]).vals == [1, 2, 3]
        with pytest.raises(SystemExit):
            p.parse_args([])


def test_terminator_and_negative_numbers():
    for mod in (st_ap, cp_ap):
        p = mod.ArgumentParser(prog="neg")
        p.add_argument("nums", nargs="+", type=int)
        p.add_argument("-v", action="store_true")
        assert vars(p.parse_args(["-v", "-1", "-2"])) == {"nums": [-1, -2], "v": True}
    p = st_ap.ArgumentParser(prog="term")
    p.add_argument("items", nargs="*")
    assert p.parse_args(["--", "-not-a-flag", "--also-not"]).items == [
        "-not-a-flag",
        "--also-not",
    ]


def test_parse_known_args_and_format_help():
    p = st_ap.ArgumentParser(prog="known", description="My description")
    p.add_argument("-a", action="store_true", help="enable a")
    p.add_argument("name", help="user name")
    ns, unknown = p.parse_known_args(["-a", "alice", "--extra", "123"])
    assert ns.a is True
    assert ns.name == "alice"
    assert unknown == ["--extra", "123"]
    help_text = p.format_help()
    assert "usage: known" in help_text
    assert "My description" in help_text
    assert "enable a" in help_text
    assert "user name" in help_text


def test_subparsers_differential():
    results = []
    for mod in (st_ap, cp_ap):
        p = mod.ArgumentParser(prog="git")
        p.add_argument("-v", action="store_true")
        sub = p.add_subparsers(dest="cmd", required=True)
        pc = sub.add_parser("commit", help="record changes")
        pc.add_argument("-m", "--message", required=True)
        pa = sub.add_parser("add", help="stage files")
        pa.add_argument("files", nargs="+")
        results.append(
            (
                vars(p.parse_args(["-v", "commit", "-m", "hi"])),
                vars(p.parse_args(["add", "a.py", "b.py"])),
            )
        )
    assert results[0] == results[1]


def test_exit_on_error_false_raises_argument_error():
    p = st_ap.ArgumentParser(prog="err", exit_on_error=False)
    p.add_argument("--mode", choices=["a", "b"])
    with pytest.raises(st_ap.ArgumentError):
        p.parse_args(["--mode", "c"])
