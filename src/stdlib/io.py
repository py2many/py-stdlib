"""In-memory text and binary stream implementations (`StringIO`, `BytesIO`)."""

from __future__ import annotations

from typing import Iterable, Iterator, List, Optional, Union

SEEK_SET = 0
SEEK_CUR = 1
SEEK_END = 2
DEFAULT_BUFFER_SIZE = 8192

UnsupportedOperation = type("UnsupportedOperation", (OSError, ValueError), {})


def _check_not_closed(closed: bool) -> None:
    if closed:
        raise ValueError("I/O operation on closed file")


def _normalize_newlines_for_read(text: str, newline: Optional[str]) -> str:
    if newline is None:
        return text.replace("\r\n", "\n").replace("\r", "\n")
    return text


def _find_line_end(text: str, pos: int, newline: Optional[str]) -> int:
    """Return index just past the line terminator starting search at `pos`."""
    n = len(text)
    if newline is None:
        # Universal newlines: \r\n, \r, or \n
        i = pos
        while i < n:
            ch = text[i]
            if ch == "\n":
                return i + 1
            if ch == "\r":
                if i + 1 < n and text[i + 1] == "\n":
                    return i + 2
                return i + 1
            i += 1
        return n
    if newline == "":
        # Keep original endings untranslated
        i = pos
        while i < n:
            ch = text[i]
            if ch == "\n":
                return i + 1
            if ch == "\r":
                if i + 1 < n and text[i + 1] == "\n":
                    return i + 2
                return i + 1
            i += 1
        return n
    idx = text.find(newline, pos)
    if idx == -1:
        return n
    return idx + len(newline)


class StringIO:
    """Text I/O implementation using an in-memory buffer."""

    def __init__(
        self, initial_value: Optional[str] = "", newline: Optional[str] = "\n"
    ) -> None:
        if newline not in (None, "", "\n", "\r", "\r\n"):
            raise ValueError(f"illegal newline value: {newline!r}")
        if initial_value is None:
            initial_value = ""
        elif not isinstance(initial_value, str):
            raise TypeError(
                f"initial_value must be str or None, not {type(initial_value).__name__}"
            )
        self._buf: str = ""
        self._pos: int = 0
        self._closed: bool = False
        self._newline: Optional[str] = newline
        self._readuniversal: bool = newline is None
        self._readtranslate: bool = newline is None
        self._writetranslate: bool = newline is not None and newline != ""
        self._writenl: str = newline if newline not in (None, "") else "\n"
        if initial_value:
            self.write(initial_value)
            self._pos = 0

    @property
    def closed(self) -> bool:
        return self._closed

    @property
    def newlines(self) -> Optional[str]:
        return None

    def readable(self) -> bool:
        _check_not_closed(self._closed)
        return True

    def writable(self) -> bool:
        _check_not_closed(self._closed)
        return True

    def seekable(self) -> bool:
        _check_not_closed(self._closed)
        return True

    def isatty(self) -> bool:
        _check_not_closed(self._closed)
        return False

    def flush(self) -> None:
        _check_not_closed(self._closed)

    def close(self) -> None:
        self._closed = True
        self._buf = ""

    def __enter__(self) -> "StringIO":
        _check_not_closed(self._closed)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    def __iter__(self) -> Iterator[str]:
        _check_not_closed(self._closed)
        return self

    def __next__(self) -> str:
        line = self.readline()
        if not line:
            raise StopIteration
        return line

    def getvalue(self) -> str:
        _check_not_closed(self._closed)
        if self._readtranslate:
            return self._buf.replace("\r\n", "\n").replace("\r", "\n")
        return self._buf

    def tell(self) -> int:
        _check_not_closed(self._closed)
        return self._pos

    def seek(self, cookie: int, whence: int = SEEK_SET) -> int:
        _check_not_closed(self._closed)
        if not isinstance(cookie, int):
            raise TypeError(f"integer argument expected, got '{type(cookie).__name__}'")
        if whence == SEEK_SET:
            if cookie < 0:
                raise ValueError(f"negative seek value {cookie}")
            self._pos = cookie
        elif whence == SEEK_CUR:
            if cookie != 0:
                raise OSError("can't do nonzero cur-relative seeks")
        elif whence == SEEK_END:
            if cookie != 0:
                raise OSError("can't do nonzero end-relative seeks")
            self._pos = len(self._buf)
        else:
            raise ValueError(f"invalid whence ({whence}, should be 0, 1 or 2)")
        return self._pos

    def read(self, size: Optional[int] = -1) -> str:
        _check_not_closed(self._closed)
        if size is None:
            size = -1
        elif not isinstance(size, int):
            raise TypeError(
                f"argument should be integer or None, not '{type(size).__name__}'"
            )
        if self._pos >= len(self._buf):
            return ""
        if size < 0:
            chunk = self._buf[self._pos :]
            self._pos = len(self._buf)
        else:
            end = min(len(self._buf), self._pos + size)
            chunk = self._buf[self._pos : end]
            self._pos = end
        return _normalize_newlines_for_read(chunk, self._newline)

    def readline(self, size: Optional[int] = -1) -> str:
        _check_not_closed(self._closed)
        if size is None:
            size = -1
        elif not isinstance(size, int):
            raise TypeError(
                f"argument should be integer or None, not '{type(size).__name__}'"
            )
        if self._pos >= len(self._buf):
            return ""
        end = _find_line_end(self._buf, self._pos, self._newline)
        if size >= 0:
            end = min(end, self._pos + size)
        chunk = self._buf[self._pos : end]
        self._pos = end
        return _normalize_newlines_for_read(chunk, self._newline)

    def readlines(self, hint: Optional[int] = -1) -> List[str]:
        _check_not_closed(self._closed)
        if hint is None:
            hint = -1
        lines: List[str] = []
        total = 0
        while True:
            line = self.readline()
            if not line:
                break
            lines.append(line)
            total += len(line)
            if hint > 0 and total >= hint:
                break
        return lines

    def write(self, s: str) -> int:
        _check_not_closed(self._closed)
        if not isinstance(s, str):
            raise TypeError(f"string argument expected, got '{type(s).__name__}'")
        orig_len = len(s)
        if orig_len == 0:
            return 0
        data = s
        if self._writetranslate and self._writenl != "\n":
            data = s.replace("\n", self._writenl)
        buf_len = len(self._buf)
        if self._pos == buf_len:
            self._buf += data
        elif self._pos > buf_len:
            self._buf += ("\x00" * (self._pos - buf_len)) + data
        else:
            after = self._pos + len(data)
            self._buf = self._buf[: self._pos] + data + self._buf[after:]
        self._pos += len(data)
        return orig_len

    def writelines(self, lines: Iterable[str]) -> None:
        _check_not_closed(self._closed)
        for line in lines:
            self.write(line)

    def truncate(self, size: Optional[int] = None) -> int:
        _check_not_closed(self._closed)
        if size is None:
            size = self._pos
        elif not isinstance(size, int):
            raise TypeError(f"integer argument expected, got '{type(size).__name__}'")
        elif size < 0:
            raise ValueError(f"negative size value {size}")
        if size < len(self._buf):
            self._buf = self._buf[:size]
        return size


class BytesIO:
    """Binary I/O implementation using an in-memory bytes buffer."""

    def __init__(
        self, initial_bytes: Union[bytes, bytearray, memoryview] = b""
    ) -> None:
        self._buf: bytearray = bytearray(initial_bytes)
        self._pos: int = 0
        self._closed: bool = False

    @property
    def closed(self) -> bool:
        return self._closed

    def readable(self) -> bool:
        _check_not_closed(self._closed)
        return True

    def writable(self) -> bool:
        _check_not_closed(self._closed)
        return True

    def seekable(self) -> bool:
        _check_not_closed(self._closed)
        return True

    def isatty(self) -> bool:
        _check_not_closed(self._closed)
        return False

    def flush(self) -> None:
        _check_not_closed(self._closed)

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            self._buf.clear()

    def __enter__(self) -> "BytesIO":
        _check_not_closed(self._closed)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    def __iter__(self) -> Iterator[bytes]:
        _check_not_closed(self._closed)
        return self

    def __next__(self) -> bytes:
        line = self.readline()
        if not line:
            raise StopIteration
        return line

    def getvalue(self) -> bytes:
        _check_not_closed(self._closed)
        return bytes(self._buf)

    def getbuffer(self) -> memoryview:
        _check_not_closed(self._closed)
        return memoryview(self._buf)

    def tell(self) -> int:
        _check_not_closed(self._closed)
        return self._pos

    def seek(self, pos: int, whence: int = SEEK_SET) -> int:
        _check_not_closed(self._closed)
        if not isinstance(pos, int):
            raise TypeError(f"integer argument expected, got '{type(pos).__name__}'")
        if whence == SEEK_SET:
            if pos < 0:
                raise ValueError(f"negative seek value {pos}")
            new_pos = pos
        elif whence == SEEK_CUR:
            new_pos = self._pos + pos
        elif whence == SEEK_END:
            new_pos = len(self._buf) + pos
        else:
            raise ValueError(f"invalid whence ({whence}, should be 0, 1 or 2)")
        if new_pos < 0:
            new_pos = 0
        self._pos = new_pos
        return self._pos

    def read(self, size: Optional[int] = -1) -> bytes:
        _check_not_closed(self._closed)
        if size is None:
            size = -1
        elif not isinstance(size, int):
            raise TypeError(
                f"argument should be integer or None, not '{type(size).__name__}'"
            )
        buf_len = len(self._buf)
        if self._pos >= buf_len:
            return b""
        if size < 0:
            data = bytes(self._buf[self._pos :])
            self._pos = buf_len
        else:
            end = min(buf_len, self._pos + size)
            data = bytes(self._buf[self._pos : end])
            self._pos = end
        return data

    def read1(self, size: Optional[int] = -1) -> bytes:
        return self.read(size)

    def readinto(self, b: bytearray | memoryview) -> int:
        _check_not_closed(self._closed)
        mv = memoryview(b).cast("B")
        data = self.read(len(mv))
        n = len(data)
        mv[:n] = data
        return n

    def readline(self, size: Optional[int] = -1) -> bytes:
        _check_not_closed(self._closed)
        if size is None:
            size = -1
        elif not isinstance(size, int):
            raise TypeError(
                f"argument should be integer or None, not '{type(size).__name__}'"
            )
        buf_len = len(self._buf)
        if self._pos >= buf_len:
            return b""
        idx = self._buf.find(b"\n", self._pos)
        end = buf_len if idx == -1 else idx + 1
        if size >= 0:
            end = min(end, self._pos + size)
        data = bytes(self._buf[self._pos : end])
        self._pos = end
        return data

    def readlines(self, hint: Optional[int] = -1) -> List[bytes]:
        _check_not_closed(self._closed)
        if hint is None:
            hint = -1
        lines: List[bytes] = []
        total = 0
        while True:
            line = self.readline()
            if not line:
                break
            lines.append(line)
            total += len(line)
            if hint > 0 and total >= hint:
                break
        return lines

    def write(self, b: Union[bytes, bytearray, memoryview]) -> int:
        _check_not_closed(self._closed)
        mv = memoryview(b).cast("B")
        n = len(mv)
        if n == 0:
            return 0
        buf_len = len(self._buf)
        if self._pos > buf_len:
            self._buf.extend(b"\x00" * (self._pos - buf_len))
            self._buf.extend(mv)
        elif self._pos == buf_len:
            self._buf.extend(mv)
        else:
            end = self._pos + n
            self._buf[self._pos : end] = mv
        self._pos += n
        return n

    def writelines(self, lines: Iterable[Union[bytes, bytearray, memoryview]]) -> None:
        _check_not_closed(self._closed)
        for line in lines:
            self.write(line)

    def truncate(self, size: Optional[int] = None) -> int:
        _check_not_closed(self._closed)
        if size is None:
            size = self._pos
        elif not isinstance(size, int):
            raise TypeError(f"integer argument expected, got '{type(size).__name__}'")
        elif size < 0:
            raise ValueError(f"negative size value {size}")
        if size < len(self._buf):
            del self._buf[size:]
        return size


__all__ = [
    "StringIO",
    "BytesIO",
    "SEEK_SET",
    "SEEK_CUR",
    "SEEK_END",
    "DEFAULT_BUFFER_SIZE",
    "UnsupportedOperation",
]
