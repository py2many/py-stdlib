"""Differential tests for stdlib.pathlib against CPython pathlib."""

import os
import pathlib as std_pathlib
import tempfile

import pytest

from stdlib.pathlib import Path


def test_path_algebra_matches_cpython():
    pairs = [
        ("/a/b", "c"),
        ("/a/b/", "c"),
        ("/a", "/b"),
        ("/", "etc"),
        ("a", "b"),
        ("a/b", "c/d"),
        ("/a/b/c.tar.gz", ""),
        ("/a/b/.hidden", ""),
        ("/a/b/file.", ""),
    ]
    for a, b in pairs:
        p = Path(a) / b if b else Path(a)
        sp = std_pathlib.Path(a) / b if b else std_pathlib.Path(a)
        assert str(p) == str(sp)
        assert p.parent == Path(str(sp.parent))
        assert str(p.parent) == str(sp.parent)
        assert p.name == sp.name
        assert p.suffix == sp.suffix
        assert p.stem == sp.stem
        assert os.fspath(p) == os.fspath(sp)


def test_path_equality_hash_repr():
    p1 = Path("/tmp/foo/bar")
    p2 = Path("/tmp/foo/bar/")
    p3 = Path("/tmp/foo", "bar")
    p4 = Path("/tmp/foo/baz")
    assert p1 == p2
    assert p1 == p3
    assert p1 != p4
    assert (p1 == "/tmp/foo/bar") is False
    assert hash(p1) == hash(p2)
    assert len({p1, p2, p3, p4}) == 2
    assert "Path(" in repr(p1)


def test_path_normalize_verified_core():
    assert str(Path("a//b/./c/../d").normalize()) == "a/b/d"
    assert str(Path("/a//b/../c").normalize()) == "/a/c"
    assert str(Path("/..").normalize()) == "/"
    assert str(Path("a/..").normalize()) == "."
    assert str(Path("a/../../b").normalize()) == "../b"


def test_path_glob_match_verified_core():
    assert Path("foo.py").match_glob("*.py") is True
    assert Path("foo.rs").match_glob("*.py") is False
    assert Path("test_1.py").match_glob("test_?.py") is True
    assert Path("test_12.py").match_glob("test_?.py") is False
    assert Path("bar.txt").match_glob("[a-c]*.txt") is True
    assert Path("dog.txt").match_glob("[a-c]*.txt") is False
    assert Path("cb").match_glob("[!a]b") is True
    assert Path("ab").match_glob("[!a]b") is False
    assert Path("a[b").match_glob("a[b") is True


def test_read_write_text_and_bytes():
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "hello.txt"
        assert p.exists() is False
        n = p.write_text("héllo 🌍\nline2")
        assert n == len("héllo 🌍\nline2")
        assert p.exists() is True
        assert p.is_file() is True
        assert p.is_dir() is False
        assert p.read_text() == std_pathlib.Path(str(p)).read_text(encoding="utf-8")

        bp = Path(td) / "raw.bin"
        payload = bytes(range(256))
        assert bp.write_bytes(payload) == 256
        assert bp.read_bytes() == payload


def test_mkdir_rmdir_unlink_errors():
    with tempfile.TemporaryDirectory() as td:
        nested = Path(td) / "a" / "b" / "c"
        with pytest.raises(FileNotFoundError):
            nested.mkdir(parents=False)
        nested.mkdir(parents=True)
        assert nested.exists() and nested.is_dir()
        # exist_ok=True succeeds for existing dir
        nested.mkdir(parents=True, exist_ok=True)
        with pytest.raises(FileExistsError):
            nested.mkdir(parents=True, exist_ok=False)

        f = nested / "file.txt"
        f.write_text("data")
        # exist_ok=True still fails on existing regular file
        with pytest.raises(FileExistsError):
            f.mkdir(parents=True, exist_ok=True)

        f.unlink()
        assert not f.exists()
        f.unlink(missing_ok=True)
        with pytest.raises(FileNotFoundError):
            f.unlink()

        nested.rmdir()
        assert not nested.exists()


def test_iterdir_and_glob_differential():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        std_root = std_pathlib.Path(td)

        # Create directory tree
        (root / "sub").mkdir()
        (root / "sub" / "deep").mkdir()
        files = [
            "alpha.py",
            "beta.py",
            "test_1.py",
            "test_12.py",
            "bar.txt",
            "dog.txt",
            "sub/gamma.py",
            "sub/note.md",
            "sub/deep/delta.py",
            "sub/deep/epsilon.txt",
        ]
        for rel in files:
            (root / rel).write_text(rel)

        assert sorted(str(p) for p in root.iterdir()) == sorted(
            str(p) for p in std_root.iterdir()
        )

        patterns = [
            "*.py",
            "test_?.py",
            "[a-c]*.txt",
            "[!d]*.txt",
            "sub/*.py",
            "**/*.py",
            "**/*.txt",
            "sub/**/*.py",
            "**",
            "sub/",
        ]
        for pat in patterns:
            got = sorted(str(p) for p in root.glob(pat))
            exp = sorted(str(p) for p in std_root.glob(pat))
            assert got == exp, f"Mismatch for pattern {pat!r}: got={got}, exp={exp}"
