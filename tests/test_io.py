import io as cp_io

import pytest

from stdlib import io as st_io


def test_stringio_basic_differential():
    for cls_pair in [(st_io.StringIO, cp_io.StringIO)]:
        st_cls, cp_cls = cls_pair
        s1 = st_cls()
        s2 = cp_cls()
        assert s1.readable() == s2.readable() is True
        assert s1.writable() == s2.writable() is True
        assert s1.seekable() == s2.seekable() is True
        assert s1.closed == s2.closed is False
        assert s1.write("hello ") == s2.write("hello ") == 6
        assert s1.write("world\nline2\nline3") == s2.write("world\nline2\nline3")
        assert s1.tell() == s2.tell()
        assert s1.getvalue() == s2.getvalue()

        assert s1.seek(0) == s2.seek(0) == 0
        assert s1.read(5) == s2.read(5) == "hello"
        assert s1.readline() == s2.readline() == " world\n"
        assert s1.readlines() == s2.readlines() == ["line2\n", "line3"]
        assert s1.read() == s2.read() == ""

        # Truncate without moving position
        s1.seek(5)
        s2.seek(5)
        assert s1.truncate(11) == s2.truncate(11) == 11
        assert s1.tell() == s2.tell() == 5
        assert s1.getvalue() == s2.getvalue() == "hello world"

        # Seek past EOF and write
        s1.seek(14)
        s2.seek(14)
        s1.write("!")
        s2.write("!")
        assert s1.getvalue() == s2.getvalue()

        s1.flush()
        s2.flush()
        s1.close()
        s2.close()
        assert s1.closed == s2.closed is True
        with pytest.raises(ValueError):
            s1.read()
        with pytest.raises(ValueError):
            s1.getvalue()


def test_stringio_iteration_and_writelines():
    lines = ["alpha\n", "beta\n", "gamma"]
    with st_io.StringIO() as s:
        s.writelines(lines)
        s.seek(0)
        assert list(s) == lines


def test_stringio_context_and_seek_modes():
    s = st_io.StringIO("abcdef")
    assert s.seek(0, st_io.SEEK_END) == 6
    assert s.seek(0, st_io.SEEK_CUR) == 6
    with pytest.raises(ValueError):
        s.seek(-1)
    with pytest.raises(OSError):
        s.seek(1, st_io.SEEK_CUR)
    with pytest.raises(OSError):
        s.seek(-1, st_io.SEEK_END)
    with s as ctx:
        assert ctx is s
        assert not s.closed
    assert s.closed


def test_stringio_newline_modes():
    raw = "a\r\nb\rc\nd"
    for nl in (None, "", "\n", "\r", "\r\n"):
        s1 = st_io.StringIO(raw, newline=nl)
        s2 = cp_io.StringIO(raw, newline=nl)
        assert s1.readlines() == s2.readlines()
        assert s1.getvalue() == s2.getvalue()


def test_bytesio_basic_differential():
    b1 = st_io.BytesIO(b"init")
    b2 = cp_io.BytesIO(b"init")
    assert b1.readable() == b2.readable() is True
    assert b1.writable() == b2.writable() is True
    assert b1.seekable() == b2.seekable() is True
    assert b1.seek(0, st_io.SEEK_END) == b2.seek(0, cp_io.SEEK_END) == 4
    assert b1.write(b"\nline2\nline3") == b2.write(b"\nline2\nline3")
    assert b1.getvalue() == b2.getvalue()

    assert b1.seek(0) == b2.seek(0) == 0
    assert b1.read(4) == b2.read(4) == b"init"
    assert b1.seek(-2, st_io.SEEK_CUR) == b2.seek(-2, cp_io.SEEK_CUR) == 2
    assert b1.readline() == b2.readline() == b"it\n"
    assert b1.readlines() == b2.readlines() == [b"line2\n", b"line3"]

    # Overwrite middle
    b1.seek(0)
    b2.seek(0)
    b1.write(b"INIT")
    b2.write(b"INIT")
    assert b1.getvalue() == b2.getvalue()

    # getbuffer mutation
    mv1 = b1.getbuffer()
    mv2 = b2.getbuffer()
    mv1[0:4] = b"TEST"
    mv2[0:4] = b"TEST"
    del mv1
    del mv2
    assert b1.getvalue() == b2.getvalue()

    # Truncate
    assert b1.truncate(7) == b2.truncate(7) == 7
    assert b1.getvalue() == b2.getvalue()

    # Iteration & writelines
    b1.seek(0)
    b2.seek(0)
    assert list(b1) == list(b2)

    b1.writelines([b"x", b"y"])
    b2.writelines([b"x", b"y"])
    assert b1.getvalue() == b2.getvalue()

    # readinto
    arr1 = bytearray(3)
    arr2 = bytearray(3)
    b1.seek(0)
    b2.seek(0)
    assert b1.readinto(arr1) == b2.readinto(arr2) == 3
    assert arr1 == arr2

    b1.close()
    assert b1.closed
    with pytest.raises(ValueError):
        b1.write(b"x")
    with pytest.raises(ValueError):
        b1.getbuffer()
