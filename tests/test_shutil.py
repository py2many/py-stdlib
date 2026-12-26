"""Differential tests for stdlib.shutil against CPython shutil."""

import os
import shutil as std_shutil
import stat
import tempfile

import pytest

from stdlib import pathlib, shutil


def test_copy2_file_and_metadata():
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "src.txt")
        dst = os.path.join(td, "dst.txt")
        with open(src, "wb") as f:
            f.write(b"hello copy2\x00binary")
        os.chmod(src, 0o640)
        os.utime(src, (1700000100, 1700000200))

        ret = shutil.copy2(src, dst)
        assert ret == dst
        with open(dst, "rb") as f:
            assert f.read() == b"hello copy2\x00binary"

        src_st = os.stat(src)
        dst_st = os.stat(dst)
        assert stat.S_IMODE(dst_st.st_mode) == stat.S_IMODE(src_st.st_mode)
        assert abs(dst_st.st_mtime - src_st.st_mtime) < 1e-3
        assert abs(dst_st.st_atime - src_st.st_atime) < 1e-3


def test_copy2_into_existing_directory_and_path_objects():
    with tempfile.TemporaryDirectory() as td:
        src = pathlib.Path(td) / "item.bin"
        src.write_bytes(b"abc123")
        out_dir = pathlib.Path(td) / "out"
        out_dir.mkdir()

        ret = shutil.copy2(src, out_dir)
        expected = str(out_dir / "item.bin")
        assert ret == expected
        assert (out_dir / "item.bin").read_bytes() == b"abc123"


def test_copy2_missing_src_raises():
    with tempfile.TemporaryDirectory() as td:
        with pytest.raises(FileNotFoundError):
            shutil.copy2(os.path.join(td, "nope"), os.path.join(td, "dst"))


def test_rmtree_removes_tree_without_following_symlinks():
    with tempfile.TemporaryDirectory() as td:
        victim = os.path.join(td, "victim_dir")
        os.makedirs(victim)
        victim_file = os.path.join(victim, "keep_me.txt")
        with open(victim_file, "w") as f:
            f.write("must survive")

        tree = os.path.join(td, "tree")
        os.makedirs(os.path.join(tree, "a", "b"))
        with open(os.path.join(tree, "a", "b", "file.txt"), "w") as f:
            f.write("gone")
        link_path = os.path.join(tree, "a", "link_to_victim")
        os.symlink(victim, link_path)

        shutil.rmtree(tree)
        assert not os.path.exists(tree)
        # Target of symlink must be completely untouched
        assert os.path.exists(victim_file)
        with open(victim_file) as f:
            assert f.read() == "must survive"


def test_rmtree_refuses_top_level_symlink():
    with tempfile.TemporaryDirectory() as td:
        target = os.path.join(td, "real")
        os.makedirs(target)
        link = os.path.join(td, "sym")
        os.symlink(target, link)
        with pytest.raises(OSError):
            shutil.rmtree(link)
        assert os.path.exists(target)
        assert os.path.islink(link)


def test_rmtree_missing_and_ignore_errors():
    with tempfile.TemporaryDirectory() as td:
        missing = os.path.join(td, "does_not_exist")
        with pytest.raises(FileNotFoundError):
            shutil.rmtree(missing)
        # Must not raise when ignore_errors=True
        shutil.rmtree(missing, ignore_errors=True)
        # Differential sanity check vs CPython
        std_shutil.rmtree(missing, ignore_errors=True)
