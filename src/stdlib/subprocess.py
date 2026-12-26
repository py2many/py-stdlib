"""Subprocess execution backed by Rust `std::process::Command` FFI."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Any, Mapping, Optional, Sequence, Union

from ._cffi_util import load_rust_ffi, take_buf

_CDEF = """
    ByteBuf py_subproc_run(
        const uint8_t* args_ptr,
        size_t args_len,
        const uint8_t* cwd_ptr,
        size_t cwd_len,
        const uint8_t* env_ptr,
        size_t env_len,
        const uint8_t* stdin_ptr,
        size_t stdin_len,
        int has_stdin,
        int capture_output,
        int devnull_stdin,
        int devnull_stdout,
        int devnull_stderr,
        int64_t timeout_ms
    );
"""

_ffi, _lib = load_rust_ffi(_CDEF)

PIPE = -1
DEVNULL = -3

_ERR_TIMEOUT = -2


class SubprocessError(Exception):
    """Base exception for subprocess errors."""


class CalledProcessError(SubprocessError):
    """Raised when a process run with check=True exits with non-zero status."""

    def __init__(
        self,
        returncode: int,
        cmd: Any,
        output: Any = None,
        stderr: Any = None,
    ) -> None:
        self.returncode = returncode
        self.cmd = cmd
        self.output = output
        self.stderr = stderr

    def __str__(self) -> str:
        return f"Command {self.cmd!r} returned non-zero exit status {self.returncode}."

    @property
    def stdout(self) -> Any:
        return self.output

    @stdout.setter
    def stdout(self, value: Any) -> None:
        self.output = value


class TimeoutExpired(SubprocessError):
    """Raised when a timeout expires while waiting for a child process."""

    def __init__(
        self,
        cmd: Any,
        timeout: float,
        output: Any = None,
        stderr: Any = None,
    ) -> None:
        self.cmd = cmd
        self.timeout = timeout
        self.output = output
        self.stderr = stderr

    def __str__(self) -> str:
        return f"Command {self.cmd!r} timed out after {self.timeout} seconds"

    @property
    def stdout(self) -> Any:
        return self.output

    @stdout.setter
    def stdout(self, value: Any) -> None:
        self.output = value


@dataclass
class CompletedProcess:
    """Result returned by `run()`."""

    args: Any
    returncode: int
    stdout: Any = None
    stderr: Any = None

    def check_returncode(self) -> None:
        if self.returncode:
            raise CalledProcessError(
                self.returncode, self.args, self.stdout, self.stderr
            )


def _encode_byte_list(items: Sequence[bytes]) -> bytes:
    parts = [struct.pack("<I", len(items))]
    for item in items:
        parts.append(struct.pack("<I", len(item)))
        parts.append(item)
    return b"".join(parts)


def _encode_kv_list(env: Mapping[str, str]) -> bytes:
    parts = [struct.pack("<I", len(env))]
    for k, v in env.items():
        kb = str(k).encode("utf-8")
        vb = str(v).encode("utf-8")
        parts.append(struct.pack("<I", len(kb)))
        parts.append(kb)
        parts.append(struct.pack("<I", len(vb)))
        parts.append(vb)
    return b"".join(parts)


def _fspath_str(p) -> str:
    if isinstance(p, str):
        return p
    if hasattr(p, "__fspath__"):
        res = p.__fspath__()
        if isinstance(res, bytes):
            return res.decode("utf-8")
        return res
    return str(p)


def run(
    args: Union[str, Sequence[Any]],
    *,
    capture_output: bool = False,
    text: Optional[bool] = None,
    encoding: Optional[str] = None,
    errors: Optional[str] = None,
    cwd: Optional[Any] = None,
    env: Optional[Mapping[str, str]] = None,
    check: bool = False,
    shell: bool = False,
    input: Optional[Union[str, bytes]] = None,
    stdin: Optional[int] = None,
    stdout: Optional[int] = None,
    stderr: Optional[int] = None,
    timeout: Optional[float] = None,
) -> CompletedProcess:
    """Run a command, wait for it to complete, and return a CompletedProcess."""
    if capture_output:
        if stdout is not None or stderr is not None:
            raise ValueError(
                "stdout and stderr arguments may not be used with capture_output."
            )
        stdout = PIPE
        stderr = PIPE

    if shell:
        if isinstance(args, str):
            argv = ["/bin/sh", "-c", args]
        else:
            argv = ["/bin/sh", "-c"] + [_fspath_str(a) for a in args]
    else:
        if isinstance(args, str):
            argv = [args]
        else:
            argv = [_fspath_str(a) for a in args]

    args_buf = _encode_byte_list([a.encode("utf-8") for a in argv])

    if cwd is not None:
        cwd_bytes = _fspath_str(cwd).encode("utf-8")
        cwd_ptr = cwd_bytes
        cwd_len = len(cwd_bytes)
    else:
        cwd_ptr = _ffi.NULL
        cwd_len = 0

    if env is not None:
        env_bytes = _encode_kv_list(env)
        env_ptr = env_bytes
        env_len = len(env_bytes)
    else:
        env_ptr = _ffi.NULL
        env_len = 0

    use_text = bool(text) or (encoding is not None) or (errors is not None)
    dec_encoding = encoding if encoding is not None else "utf-8"
    dec_errors = errors if errors is not None else "strict"

    has_stdin = 0
    if input is not None:
        if stdin is not None:
            raise ValueError("stdin and input arguments may not both be used.")
        has_stdin = 1
        if isinstance(input, str):
            stdin_bytes = input.encode(dec_encoding, dec_errors)
        else:
            stdin_bytes = bytes(input)
        stdin_ptr = stdin_bytes
        stdin_len = len(stdin_bytes)
    else:
        stdin_ptr = _ffi.NULL
        stdin_len = 0

    devnull_stdin = 1 if stdin == DEVNULL else 0
    devnull_stdout = 1 if stdout == DEVNULL else 0
    devnull_stderr = 1 if stderr == DEVNULL else 0
    cap_flag = 1 if (stdout == PIPE or stderr == PIPE) else 0

    timeout_ms = -1 if timeout is None else max(0, int(timeout * 1000.0))

    raw_buf = _lib.py_subproc_run(
        args_buf,
        len(args_buf),
        cwd_ptr,
        cwd_len,
        env_ptr,
        env_len,
        stdin_ptr,
        stdin_len,
        has_stdin,
        cap_flag,
        devnull_stdin,
        devnull_stdout,
        devnull_stderr,
        timeout_ms,
    )
    data, err = take_buf(_ffi, _lib, raw_buf)
    if err == _ERR_TIMEOUT:
        raise TimeoutExpired(args, timeout if timeout is not None else 0.0)
    if err != 0:
        raise OSError(
            err, data.decode("utf-8", errors="replace"), argv[0] if argv else ""
        )

    (rc, out_len) = struct.unpack_from("<iI", data, 0)
    pos = 8
    out_raw = data[pos : pos + out_len]
    pos += out_len
    (err_len,) = struct.unpack_from("<I", data, pos)
    pos += 4
    err_raw = data[pos : pos + err_len]

    out_val: Any = None
    if stdout == PIPE:
        out_val = out_raw.decode(dec_encoding, dec_errors) if use_text else out_raw

    err_val: Any = None
    if stderr == PIPE:
        err_val = err_raw.decode(dec_encoding, dec_errors) if use_text else err_raw

    completed = CompletedProcess(
        args=args, returncode=rc, stdout=out_val, stderr=err_val
    )
    if check:
        completed.check_returncode()
    return completed


__all__ = [
    "PIPE",
    "DEVNULL",
    "SubprocessError",
    "CalledProcessError",
    "TimeoutExpired",
    "CompletedProcess",
    "run",
]
