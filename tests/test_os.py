import os
import tempfile

from stdlib import pathlib
from stdlib.os import (  # replace 'your_module' with the actual name of your module
    chdir,
    getcwd,
    listdir,
    mkdir,
    remove,
    rename,
    rmdir,
    walk,
)


def path_exists(path: pathlib.Path) -> bool:
    return path.exists()


def test_mkdir():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = pathlib.Path(tmpdir)
        path = tmpdir_path / "new_dir"
        mkdir(str(path))
        assert path_exists(path) == True


def test_rmdir():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = pathlib.Path(tmpdir)
        path = tmpdir_path / "new_dir"
        mkdir(str(path))
        rmdir(str(path))
        assert path_exists(path) == False


def test_remove():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = pathlib.Path(tmpdir)
        path = tmpdir_path / "new_file"
        with open(str(path), "w") as f:
            f.write("Hello, world!")
        remove(str(path))
        assert path_exists(path) == False


def test_rename():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = pathlib.Path(tmpdir)
        src_path = tmpdir_path / "src_file"
        dst_path = tmpdir_path / "dst_file"
        with open(str(src_path), "w") as f:
            f.write("Hello, world!")
        rename(str(src_path), str(dst_path))
        assert path_exists(dst_path) == True
        assert path_exists(src_path) == False


def test_listdir():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = pathlib.Path(tmpdir)
        path1 = tmpdir_path / "file1"
        path2 = tmpdir_path / "file2"
        with open(str(path1), "w") as f:
            f.write("Hello, world!")
        with open(str(path2), "w") as f:
            f.write("Goodbye, world!")
        files = listdir(tmpdir_path)
        assert len(files) == 2
        # Check if the filenames are in the list
        assert path1.name in {f.name for f in files}
        assert path2.name in {f.name for f in files}


def test_walk():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = pathlib.Path(tmpdir)
        path1 = tmpdir_path / "file1"
        path2 = tmpdir_path / "dir1" / "file2"
        path2.parent.mkdir()  # Create the parent directory
        with open(str(path1), "w") as f:
            f.write("Hello, world!")
        with open(str(path2), "w") as f:
            f.write("Goodbye, world!")
        for root, dirs, files in walk(str(tmpdir_path)):
            if root == tmpdir_path:
                assert len(files) == 1
                assert len(dirs) == 1
            elif root == tmpdir_path / "dir1":
                assert len(files) == 1
                assert len(dirs) == 0


def test_chdir():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = pathlib.Path(tmpdir)
        original_dir = getcwd()
        chdir(str(tmpdir_path))
        assert getcwd() == str(tmpdir_path)
        chdir(str(original_dir))


def test_getcwd():
    assert getcwd() == os.getcwd()


# ── Differential tests for top100 os APIs ─────────────────────────────────


def test_getenv_differential(monkeypatch):
    from stdlib.os import getenv

    key = "PY_STDLIB_TEST_ENV_KEY_XYZ"
    monkeypatch.setenv(key, "value_42")
    assert getenv(key) == os.getenv(key) == "value_42"
    monkeypatch.delenv(key, raising=False)
    assert getenv(key) is None
    assert getenv(key, "fallback") == os.getenv(key, "fallback") == "fallback"


def test_listdir_str_differential():
    with tempfile.TemporaryDirectory() as tmpdir:
        for name in ("a.txt", "b.txt", "subdir"):
            full = os.path.join(tmpdir, name)
            if name == "subdir":
                os.mkdir(full)
            else:
                with open(full, "w") as f:
                    f.write(name)
        got = listdir(tmpdir)
        assert all(isinstance(x, str) for x in got)
        assert sorted(got) == sorted(os.listdir(tmpdir))


def test_makedirs_differential():
    import pytest

    from stdlib.os import makedirs

    with tempfile.TemporaryDirectory() as tmpdir:
        deep = os.path.join(tmpdir, "x", "y", "z")
        makedirs(deep)
        assert os.path.isdir(deep)
        makedirs(deep, exist_ok=True)
        with pytest.raises(FileExistsError):
            makedirs(deep, exist_ok=False)


def test_walk_differential():
    with tempfile.TemporaryDirectory() as tmpdir:
        os.makedirs(os.path.join(tmpdir, "d1", "d2"))
        for rel in ("f1", "d1/f2", "d1/d2/f3"):
            with open(os.path.join(tmpdir, rel), "w") as f:
                f.write(rel)
        got = sorted((r, sorted(d), sorted(f)) for r, d, f in walk(tmpdir))
        exp = sorted((r, sorted(d), sorted(f)) for r, d, f in os.walk(tmpdir))
        assert got == exp


def test_os_errors():
    import pytest

    with tempfile.TemporaryDirectory() as tmpdir:
        missing = os.path.join(tmpdir, "missing")
        with pytest.raises(FileNotFoundError):
            remove(missing)
        with pytest.raises(FileNotFoundError):
            rmdir(missing)
        with pytest.raises(FileNotFoundError):
            listdir(missing)


# ── Differential tests for Wave 2 os.path APIs ────────────────────────────


def test_os_path_join_differential():
    from stdlib import os as st_os

    cases = [
        ("a", "b"),
        ("a/", "b"),
        ("/a", "/b"),
        ("a", "b", "c"),
        ("", "b"),
        ("a", ""),
        ("/", "a"),
        ("a/b", "", "c"),
    ]
    for args in cases:
        assert st_os.path.join(*args) == os.path.join(*args)
    assert st_os.path.sep == os.path.sep == "/"


def test_os_path_splitext_differential():
    from stdlib import os as st_os

    cases = [
        "",
        "foo",
        "foo.py",
        "foo.tar.gz",
        ".bashrc",
        "..bashrc",
        ".foo.bar",
        "/a.b/c",
        "/a.b/.c",
        "/a.b/.c.d",
        "a/b/c.",
        "a/b/..",
        b"dir/file.bin",
        b".hidden",
    ]
    for p in cases:
        assert st_os.path.splitext(p) == os.path.splitext(p)


def test_os_path_dirname_basename_split_normpath():
    from stdlib import os as st_os

    cases = [
        "",
        "/",
        "//",
        "///",
        "foo",
        "/foo",
        "/foo/",
        "/a/b/c",
        "a/b/c/",
        "a//b/./c/../d",
        "/a//b/../c",
        "/..",
        "a/..",
        "a/../../b",
    ]
    for p in cases:
        assert st_os.path.dirname(p) == os.path.dirname(p)
        assert st_os.path.basename(p) == os.path.basename(p)
        assert st_os.path.split(p) == os.path.split(p)
        assert st_os.path.normpath(p) == os.path.normpath(p)
        assert st_os.path.isabs(p) == os.path.isabs(p)


def test_os_path_abspath_and_predicates():
    from stdlib import os as st_os

    for rel in (".", "foo", "a/b/../c", "/tmp", "/tmp/..", ""):
        assert st_os.path.abspath(rel) == os.path.abspath(rel)

    with tempfile.TemporaryDirectory() as tmpdir:
        f = os.path.join(tmpdir, "sample.txt")
        with open(f, "w") as fh:
            fh.write("ok")
        assert st_os.path.exists(tmpdir) == os.path.exists(tmpdir) is True
        assert st_os.path.isdir(tmpdir) == os.path.isdir(tmpdir) is True
        assert st_os.path.isfile(tmpdir) == os.path.isfile(tmpdir) is False
        assert st_os.path.exists(f) == os.path.exists(f) is True
        assert st_os.path.isfile(f) == os.path.isfile(f) is True
        assert st_os.path.isdir(f) == os.path.isdir(f) is False
        missing = os.path.join(tmpdir, "nope")
        assert st_os.path.exists(missing) is False
        assert st_os.path.isfile(missing) is False
        assert st_os.path.isdir(missing) is False
