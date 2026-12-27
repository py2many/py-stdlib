import os
import stat

from stdlib import tempfile as st_tempfile


def test_gettempdir():
    d = st_tempfile.gettempdir()
    assert isinstance(d, str)
    assert len(d) > 0
    assert os.path.isdir(d)


def test_mkstemp_basic_and_perms():
    with st_tempfile.TemporaryDirectory() as root:
        fd, path = st_tempfile.mkstemp(prefix="pre_", suffix=".tmp", dir=root)
        try:
            assert os.path.dirname(path) == root
            base = os.path.basename(path)
            assert base.startswith("pre_")
            assert base.endswith(".tmp")
            assert os.path.exists(path)
            mode = stat.S_IMODE(os.stat(path).st_mode)
            assert mode == 0o600
            os.write(fd, b"hello mkstemp")
        finally:
            os.close(fd)
        with open(path, "rb") as f:
            assert f.read() == b"hello mkstemp"


def test_mkstemp_uniqueness():
    with st_tempfile.TemporaryDirectory() as root:
        paths = set()
        for _ in range(30):
            fd, p = st_tempfile.mkstemp(dir=root)
            os.close(fd)
            assert p not in paths
            paths.add(p)


def test_mkdtemp_basic_and_perms():
    with st_tempfile.TemporaryDirectory() as root:
        d = st_tempfile.mkdtemp(prefix="dir_", suffix="_end", dir=root)
        assert os.path.isdir(d)
        assert os.path.dirname(d) == root
        base = os.path.basename(d)
        assert base.startswith("dir_")
        assert base.endswith("_end")
        mode = stat.S_IMODE(os.stat(d).st_mode)
        assert mode == 0o700


def test_named_temporary_file_delete_true():
    with st_tempfile.NamedTemporaryFile(mode="w+t", prefix="ntf_", suffix=".txt") as f:
        name = f.name
        assert os.path.exists(name)
        assert os.path.basename(name).startswith("ntf_")
        assert name.endswith(".txt")
        f.write("hello temp")
        f.flush()
        f.seek(0)
        assert f.read() == "hello temp"
    assert not os.path.exists(name)


def test_named_temporary_file_delete_false():
    with st_tempfile.NamedTemporaryFile(mode="w+b", delete=False) as f:
        name = f.name
        f.write(b"persist")
    try:
        assert os.path.exists(name)
        with open(name, "rb") as rf:
            assert rf.read() == b"persist"
    finally:
        os.unlink(name)


def test_temporary_directory_cleanup():
    with st_tempfile.TemporaryDirectory(prefix="td_", suffix="_s") as td:
        assert os.path.isdir(td)
        nested = os.path.join(td, "sub")
        os.mkdir(nested)
        with open(os.path.join(nested, "f.txt"), "w") as f:
            f.write("data")
    assert not os.path.exists(td)


def test_spooled_temporary_file_rollover():
    with st_tempfile.SpooledTemporaryFile(max_size=10, mode="w+b") as sf:
        sf.write(b"12345")
        assert not sf._rolled
        sf.write(b"6789012345")
        assert sf._rolled
        sf.seek(0)
        assert sf.read() == b"123456789012345"
