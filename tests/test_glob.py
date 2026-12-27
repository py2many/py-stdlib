import glob as cp_glob
import os
import tempfile

from stdlib import glob as st_glob


def _make_tree(root: str) -> None:
    os.makedirs(os.path.join(root, "sub", "deep"))
    os.makedirs(os.path.join(root, ".hidden_dir"))
    files = [
        "a.py",
        "b.py",
        "c.txt",
        "test_1.py",
        "test_2.py",
        "test_10.py",
        ".secret",
        ".hidden.py",
        "sub/x.py",
        "sub/y.txt",
        "sub/.subhidden.py",
        "sub/deep/z.py",
        ".hidden_dir/inside.py",
    ]
    for rel in files:
        with open(os.path.join(root, rel), "w") as f:
            f.write(rel)


def test_has_magic_differential():
    cases = [
        "",
        "foo.py",
        "*.py",
        "file?.txt",
        "[a-z].c",
        "dir/sub/name",
        "a[0]b",
        b"*.bin",
        b"plain.bin",
    ]
    for c in cases:
        assert st_glob.has_magic(c) == cp_glob.has_magic(c)


def test_escape_differential():
    cases = [
        "plain.txt",
        "a*b?c[d]",
        "dir/file[1].py",
        "",
        b"a*b?c[d]",
    ]
    for c in cases:
        assert st_glob.escape(c) == cp_glob.escape(c)


def test_glob_patterns_differential():
    with tempfile.TemporaryDirectory() as tmp:
        _make_tree(tmp)
        patterns = [
            "*.py",
            "test_?.py",
            "[ab].py",
            "[!a].py",
            ".*",
            ".*.py",
            "sub/*.py",
            "**/*.py",
            "**",
            "*/",
            "a.py",
            "missing_*.xyz",
        ]
        for pat in patterns:
            for rec in (False, True):
                got = sorted(st_glob.glob(pat, root_dir=tmp, recursive=rec))
                exp = sorted(cp_glob.glob(pat, root_dir=tmp, recursive=rec))
                assert (
                    got == exp
                ), f"Mismatch for pat={pat!r} recursive={rec}: {got} != {exp}"


def test_iglob_and_abs_pattern():
    with tempfile.TemporaryDirectory() as tmp:
        _make_tree(tmp)
        pat = os.path.join(tmp, "*.py")
        got = sorted(st_glob.iglob(pat))
        exp = sorted(cp_glob.iglob(pat))
        assert got == exp

        rec_pat = os.path.join(tmp, "**", "*.py")
        got_rec = sorted(st_glob.glob(rec_pat, recursive=True))
        exp_rec = sorted(cp_glob.glob(rec_pat, recursive=True))
        assert got_rec == exp_rec


def test_glob_include_hidden():
    with tempfile.TemporaryDirectory() as tmp:
        _make_tree(tmp)
        got = sorted(st_glob.glob("*.py", root_dir=tmp, include_hidden=True))
        exp = sorted(cp_glob.glob("*.py", root_dir=tmp, include_hidden=True))
        assert got == exp


def test_glob_bytes_pattern():
    with tempfile.TemporaryDirectory() as tmp:
        _make_tree(tmp)
        got = sorted(st_glob.glob(b"*.py", root_dir=tmp.encode("utf-8")))
        exp = sorted(cp_glob.glob(b"*.py", root_dir=tmp.encode("utf-8")))
        assert got == exp
