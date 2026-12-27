"""Logging facility backed by verified Static Python level filtering."""

from __future__ import annotations

import os as _os
import sys
import time
from typing import Any, Dict, Iterable, List, Optional, Union

from ._cffi_util import load_rust_ffi

_CDEF = """
    int py_log_should_emit(int64_t record_level, int64_t effective_level);
    int64_t py_log_effective_level(int64_t own_level, int64_t parent_level);
    int64_t py_log_parse_level(const uint8_t* ptr, size_t len);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

CRITICAL = 50
FATAL = CRITICAL
ERROR = 40
WARNING = 30
WARN = WARNING
INFO = 20
DEBUG = 10
NOTSET = 0

_LEVEL_TO_NAME: Dict[int, str] = {
    CRITICAL: "CRITICAL",
    ERROR: "ERROR",
    WARNING: "WARNING",
    INFO: "INFO",
    DEBUG: "DEBUG",
    NOTSET: "NOTSET",
}


def _check_level(level: Union[int, str]) -> int:
    if isinstance(level, int):
        return level
    if isinstance(level, str):
        lb = level.encode("utf-8")
        val = int(_lib.py_log_parse_level(lb, len(lb)))
        if val < 0:
            raise ValueError(f"Unknown level: {level!r}")
        return val
    raise TypeError(f"Level not an integer or a valid string: {level!r}")


def getLevelName(level: Union[int, str]) -> Union[str, int]:
    """Return textual or numeric representation of logging level."""
    if isinstance(level, int):
        return _LEVEL_TO_NAME.get(level, f"Level {level}")
    if isinstance(level, str):
        lb = level.encode("utf-8")
        val = int(_lib.py_log_parse_level(lb, len(lb)))
        if val >= 0:
            return val
        return f"Level {level}"
    return f"Level {level}"


class LogRecord:
    """A LogRecord instance represents an event being logged."""

    def __init__(
        self,
        name: str,
        level: int,
        pathname: str,
        lineno: int,
        msg: Any,
        args: Any,
        exc_info: Any,
        func: Optional[str] = None,
        sinfo: Optional[str] = None,
    ) -> None:
        ct = time.time()
        self.name = name
        self.msg = msg
        self.args = args
        self.levelname = _LEVEL_TO_NAME.get(level, f"Level {level}")
        self.levelno = level
        self.pathname = pathname
        try:
            self.filename = _os.path.basename(pathname)
            self.module = _os.path.splitext(self.filename)[0]
        except (TypeError, ValueError):
            self.filename = str(pathname)
            self.module = "Unknown module"
        self.exc_info = exc_info
        self.exc_text: Optional[str] = None
        self.stack_info = sinfo
        self.lineno = lineno
        self.funcName = func
        self.created = ct
        self.msecs = (ct - int(ct)) * 1000
        self.process = _os.getpid()
        self.thread = 0

    def getMessage(self) -> str:
        msg = str(self.msg)
        if self.args:
            msg = msg % self.args
        return msg

    def __repr__(self) -> str:
        return f"<LogRecord: {self.name}, {self.levelno}, {self.pathname}, {self.lineno}, {self.msg!r}>"


BASIC_FORMAT = "%(levelname)s:%(name)s:%(message)s"


class Formatter:
    """Format a LogRecord into text."""

    def __init__(
        self,
        fmt: Optional[str] = None,
        datefmt: Optional[str] = None,
        style: str = "%",
    ) -> None:
        if style not in ("%", "{"):
            raise ValueError(f"Style must be one of: '%', '{{' (got {style!r})")
        self._style = style
        self._fmt = fmt if fmt is not None else "%(message)s"
        self.datefmt = datefmt

    def formatTime(self, record: LogRecord, datefmt: Optional[str] = None) -> str:
        ct = time.localtime(record.created)
        df = datefmt or self.datefmt
        if df:
            return time.strftime(df, ct)
        s = time.strftime("%Y-%m-%d %H:%M:%S", ct)
        return f"{s},{int(record.msecs):03d}"

    def format(self, record: LogRecord) -> str:
        record.message = record.getMessage()  # type: ignore[attr-defined]
        needs_time = (
            "%(asctime)" in self._fmt if self._style == "%" else "{asctime" in self._fmt
        )
        if needs_time:
            record.asctime = self.formatTime(record, self.datefmt)  # type: ignore[attr-defined]
        if self._style == "%":
            return self._fmt % record.__dict__
        return self._fmt.format(**record.__dict__)


_DEFAULT_FORMATTER = Formatter()


class Handler:
    """Base handler class that dispatches logging events."""

    def __init__(self, level: Union[int, str] = NOTSET) -> None:
        self.level = _check_level(level)
        self.formatter: Optional[Formatter] = None

    def setLevel(self, level: Union[int, str]) -> None:
        self.level = _check_level(level)

    def setFormatter(self, fmt: Optional[Formatter]) -> None:
        self.formatter = fmt

    def format(self, record: LogRecord) -> str:
        fmt = self.formatter if self.formatter is not None else _DEFAULT_FORMATTER
        return fmt.format(record)

    def emit(self, record: LogRecord) -> None:
        raise NotImplementedError("emit must be implemented by Handler subclasses")

    def handle(self, record: LogRecord) -> bool:
        if bool(_lib.py_log_should_emit(record.levelno, self.level)):
            self.emit(record)
            return True
        return False

    def flush(self) -> None:
        pass

    def close(self) -> None:
        pass


class StreamHandler(Handler):
    """A handler class which writes formatted logging records to a stream."""

    terminator = "\n"

    def __init__(self, stream: Any = None) -> None:
        super().__init__()
        self.stream = sys.stderr if stream is None else stream

    def setStream(self, stream: Any) -> Any:
        result = self.stream
        if stream is not result:
            self.flush()
            self.stream = stream
        return result

    def emit(self, record: LogRecord) -> None:
        try:
            msg = self.format(record)
            stream = self.stream
            stream.write(msg + self.terminator)
            self.flush()
        except Exception:
            pass

    def flush(self) -> None:
        if self.stream and hasattr(self.stream, "flush"):
            self.stream.flush()


class FileHandler(StreamHandler):
    """A handler class which writes formatted logging records to disk files."""

    def __init__(
        self,
        filename: str,
        mode: str = "a",
        encoding: Optional[str] = None,
    ) -> None:
        self.baseFilename = _os.path.abspath(filename)
        self.mode = mode
        self.encoding = encoding
        stream = open(self.baseFilename, mode, encoding=encoding)
        super().__init__(stream)

    def close(self) -> None:
        self.flush()
        if self.stream:
            self.stream.close()
            self.stream = None
        super().close()


class NullHandler(Handler):
    """Handler that discards all records."""

    def emit(self, record: LogRecord) -> None:
        pass


class Logger:
    """Instances of the Logger class represent a single logging channel."""

    def __init__(self, name: str, level: Union[int, str] = NOTSET) -> None:
        self.name = name
        self.level = _check_level(level)
        self.parent: Optional[Logger] = None
        self.propagate: bool = True
        self.handlers: List[Handler] = []
        self.disabled: bool = False

    def setLevel(self, level: Union[int, str]) -> None:
        self.level = _check_level(level)

    def getEffectiveLevel(self) -> int:
        level = self.level
        cur = self.parent
        while cur is not None:
            level = int(_lib.py_log_effective_level(level, cur.level))
            if level != NOTSET:
                return level
            cur = cur.parent
        return level

    def isEnabledFor(self, level: int) -> bool:
        if self.disabled:
            return False
        if _global_disable >= level:
            return False
        return bool(_lib.py_log_should_emit(level, self.getEffectiveLevel()))

    def addHandler(self, hdlr: Handler) -> None:
        if hdlr not in self.handlers:
            self.handlers.append(hdlr)

    def removeHandler(self, hdlr: Handler) -> None:
        if hdlr in self.handlers:
            self.handlers.remove(hdlr)

    def hasHandlers(self) -> bool:
        cur: Optional[Logger] = self
        while cur is not None:
            if cur.handlers:
                return True
            if not cur.propagate:
                break
            cur = cur.parent
        return False

    def getChild(self, suffix: str) -> "Logger":
        if self.name == "root":
            return getLogger(suffix)
        return getLogger(f"{self.name}.{suffix}")

    def makeRecord(
        self,
        name: str,
        level: int,
        fn: str,
        lno: int,
        msg: Any,
        args: Any,
        exc_info: Any,
        func: Optional[str] = None,
        sinfo: Optional[str] = None,
    ) -> LogRecord:
        return LogRecord(name, level, fn, lno, msg, args, exc_info, func, sinfo)

    def callHandlers(self, record: LogRecord) -> None:
        cur: Optional[Logger] = self
        while cur is not None:
            for hdlr in cur.handlers:
                if bool(_lib.py_log_should_emit(record.levelno, hdlr.level)):
                    hdlr.handle(record)
            if not cur.propagate:
                break
            cur = cur.parent

    def handle(self, record: LogRecord) -> None:
        if not self.disabled:
            self.callHandlers(record)

    def _log(
        self,
        level: int,
        msg: Any,
        args: Any,
        exc_info: Any = None,
        stack_info: bool = False,
    ) -> None:
        if not self.isEnabledFor(level):
            return
        record = self.makeRecord(
            self.name, level, "(unknown file)", 0, msg, args, exc_info
        )
        self.handle(record)

    def debug(self, msg: Any, *args: Any, **kwargs: Any) -> None:
        if self.isEnabledFor(DEBUG):
            self._log(DEBUG, msg, args, kwargs.get("exc_info"))

    def info(self, msg: Any, *args: Any, **kwargs: Any) -> None:
        if self.isEnabledFor(INFO):
            self._log(INFO, msg, args, kwargs.get("exc_info"))

    def warning(self, msg: Any, *args: Any, **kwargs: Any) -> None:
        if self.isEnabledFor(WARNING):
            self._log(WARNING, msg, args, kwargs.get("exc_info"))

    warn = warning

    def error(self, msg: Any, *args: Any, **kwargs: Any) -> None:
        if self.isEnabledFor(ERROR):
            self._log(ERROR, msg, args, kwargs.get("exc_info"))

    def critical(self, msg: Any, *args: Any, **kwargs: Any) -> None:
        if self.isEnabledFor(CRITICAL):
            self._log(CRITICAL, msg, args, kwargs.get("exc_info"))

    fatal = critical

    def exception(
        self, msg: Any, *args: Any, exc_info: Any = True, **kwargs: Any
    ) -> None:
        self.error(msg, *args, exc_info=exc_info, **kwargs)

    def log(self, level: int, msg: Any, *args: Any, **kwargs: Any) -> None:
        if not isinstance(level, int):
            raise TypeError("level must be an integer")
        if self.isEnabledFor(level):
            self._log(level, msg, args, kwargs.get("exc_info"))

    def __repr__(self) -> str:
        level_name = _LEVEL_TO_NAME.get(
            self.getEffectiveLevel(), str(self.getEffectiveLevel())
        )
        return f"<Logger {self.name} ({level_name})>"


_global_disable: int = NOTSET
root = Logger("root", WARNING)
_loggers: Dict[str, Logger] = {}


def _fixup_hierarchy(name: str, logger: Logger) -> None:
    if "." in name:
        parent_name = name.rsplit(".", 1)[0]
        parent = getLogger(parent_name)
    else:
        parent = root
    logger.parent = parent
    # Reparent existing deeper loggers whose closest ancestor should now be `logger`
    prefix = name + "."
    for other_name, other in list(_loggers.items()):
        if other is logger or not other_name.startswith(prefix):
            continue
        if (
            other.parent is None
            or other.parent is root
            or len(other.parent.name) < len(name)
        ):
            other.parent = logger


def getLogger(name: Optional[str] = None) -> Logger:
    """Return a logger with the specified name, creating it if necessary."""
    if not name or name == "root":
        return root
    if name in _loggers:
        return _loggers[name]
    logger = Logger(name)
    _loggers[name] = logger
    _fixup_hierarchy(name, logger)
    return logger


def basicConfig(**kwargs: Any) -> None:
    """Do basic configuration for the logging system."""
    force = kwargs.pop("force", False)
    if force:
        for h in list(root.handlers):
            root.removeHandler(h)
            try:
                h.close()
            except Exception:
                pass
    if root.handlers:
        return
    handlers: Optional[Iterable[Handler]] = kwargs.pop("handlers", None)
    stream = kwargs.pop("stream", None)
    filename = kwargs.pop("filename", None)
    filemode = kwargs.pop("filemode", "a")
    encoding = kwargs.pop("encoding", None)
    fmt = kwargs.pop("format", BASIC_FORMAT)
    datefmt = kwargs.pop("datefmt", None)
    style = kwargs.pop("style", "%")
    level = kwargs.pop("level", None)
    if kwargs:
        keys = ", ".join(kwargs.keys())
        raise ValueError(f"Unrecognised argument(s): {keys}")

    if handlers is not None:
        if stream is not None or filename is not None:
            raise ValueError(
                "'stream' or 'filename' should not be specified together with 'handlers'"
            )
        formatter = Formatter(fmt, datefmt, style)
        for h in handlers:
            if h.formatter is None:
                h.setFormatter(formatter)
            root.addHandler(h)
    else:
        formatter = Formatter(fmt, datefmt, style)
        if filename is not None:
            h: Handler = FileHandler(filename, mode=filemode, encoding=encoding)
        else:
            h = StreamHandler(stream)
        h.setFormatter(formatter)
        root.addHandler(h)

    if level is not None:
        root.setLevel(level)


def disable(level: int = CRITICAL) -> None:
    global _global_disable
    _global_disable = level


def _ensure_configured() -> None:
    if not root.handlers:
        basicConfig()


def debug(msg: Any, *args: Any, **kwargs: Any) -> None:
    _ensure_configured()
    root.debug(msg, *args, **kwargs)


def info(msg: Any, *args: Any, **kwargs: Any) -> None:
    _ensure_configured()
    root.info(msg, *args, **kwargs)


def warning(msg: Any, *args: Any, **kwargs: Any) -> None:
    _ensure_configured()
    root.warning(msg, *args, **kwargs)


warn = warning


def error(msg: Any, *args: Any, **kwargs: Any) -> None:
    _ensure_configured()
    root.error(msg, *args, **kwargs)


def critical(msg: Any, *args: Any, **kwargs: Any) -> None:
    _ensure_configured()
    root.critical(msg, *args, **kwargs)


fatal = critical


def exception(msg: Any, *args: Any, **kwargs: Any) -> None:
    _ensure_configured()
    root.exception(msg, *args, **kwargs)


def log(level: int, msg: Any, *args: Any, **kwargs: Any) -> None:
    _ensure_configured()
    root.log(level, msg, *args, **kwargs)


__all__ = [
    "CRITICAL",
    "FATAL",
    "ERROR",
    "WARNING",
    "WARN",
    "INFO",
    "DEBUG",
    "NOTSET",
    "getLevelName",
    "LogRecord",
    "Formatter",
    "Handler",
    "StreamHandler",
    "FileHandler",
    "NullHandler",
    "Logger",
    "getLogger",
    "basicConfig",
    "disable",
    "debug",
    "info",
    "warning",
    "warn",
    "error",
    "critical",
    "fatal",
    "exception",
    "log",
    "root",
]
