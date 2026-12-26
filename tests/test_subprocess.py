"""Differential tests for stdlib.subprocess against CPython subprocess."""

import subprocess as std_subprocess
import sys
import tempfile

import pytest

from stdlib import subprocess


def test_run_capture_text_matches_cpython():
    cmd = [sys.executable, "-c", "import sys; print('hi'); sys.stderr.write('oops\\n')"]
    got = subprocess.run(cmd, capture_output=True, text=True)
    exp = std_subprocess.run(cmd, capture_output=True, text=True)
    assert isinstance(got, subprocess.CompletedProcess)
    assert got.returncode == exp.returncode == 0
    assert got.stdout == exp.stdout == "hi\n"
    assert got.stderr == exp.stderr == "oops\n"
    got.check_returncode()


def test_run_capture_bytes_and_input():
    cmd = [
        sys.executable,
        "-c",
        "import sys; data = sys.stdin.buffer.read(); sys.stdout.buffer.write(data[::-1])",
    ]
    payload = b"\x00\x01hello\xff"
    got = subprocess.run(cmd, input=payload, capture_output=True)
    exp = std_subprocess.run(cmd, input=payload, capture_output=True)
    assert got.returncode == exp.returncode == 0
    assert got.stdout == exp.stdout == payload[::-1]
    assert got.stderr == exp.stderr == b""


def test_run_text_input():
    cmd = [sys.executable, "-c", "import sys; print(sys.stdin.read().upper(), end='')"]
    got = subprocess.run(cmd, input="abc", capture_output=True, text=True)
    assert got.stdout == "ABC"


def test_run_cwd_and_env():
    with tempfile.TemporaryDirectory() as td:
        cmd = [
            sys.executable,
            "-c",
            "import os; print(os.getcwd()); print(os.environ.get('FOO', '')); print(len(os.environ))",
        ]
        got = subprocess.run(
            cmd, cwd=td, env={"FOO": "bar"}, capture_output=True, text=True
        )
        exp = std_subprocess.run(
            cmd, cwd=td, env={"FOO": "bar"}, capture_output=True, text=True
        )
        assert got.returncode == 0
        lines_got = got.stdout.strip().splitlines()
        lines_exp = exp.stdout.strip().splitlines()
        assert lines_got[0] == lines_exp[0]
        assert lines_got[1] == "bar"
        assert lines_got[2] == lines_exp[2]

        # Empty env clears inherited variables
        got_empty = subprocess.run(
            [
                sys.executable,
                "-c",
                "import os; print(os.environ.get('PATH', 'MISSING'))",
            ],
            env={},
            capture_output=True,
            text=True,
        )
        assert got_empty.stdout.strip() == "MISSING"


def test_run_shell_and_devnull():
    got = subprocess.run("echo shell_ok", shell=True, capture_output=True, text=True)
    assert got.returncode == 0
    assert got.stdout == "shell_ok\n"

    got_dn = subprocess.run(
        [sys.executable, "-c", "print('dropped')"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    assert got_dn.returncode == 0
    assert got_dn.stdout is None
    assert got_dn.stderr is None


def test_run_check_raises_called_process_error():
    cmd = [
        sys.executable,
        "-c",
        "import sys; print('out'); sys.stderr.write('err'); sys.exit(7)",
    ]
    with pytest.raises(subprocess.CalledProcessError) as exc_info:
        subprocess.run(cmd, capture_output=True, text=True, check=True)
    err = exc_info.value
    assert err.returncode == 7
    assert err.stdout == "out\n"
    assert err.stderr == "err"
    assert err.cmd == cmd


def test_run_timeout_raises_timeout_expired():
    cmd = [sys.executable, "-c", "import time; time.sleep(5)"]
    with pytest.raises(subprocess.TimeoutExpired) as exc_info:
        subprocess.run(cmd, timeout=0.1, capture_output=True)
    assert exc_info.value.cmd == cmd
    assert exc_info.value.timeout == 0.1


def test_run_missing_executable_raises():
    with pytest.raises(FileNotFoundError):
        subprocess.run(["definitely_nonexistent_binary_xyz_123"])


def test_run_large_output_no_deadlock():
    cmd = [
        sys.executable,
        "-c",
        "import sys; sys.stdout.write('x' * 200000); sys.stderr.write('y' * 200000)",
    ]
    got = subprocess.run(cmd, capture_output=True, text=True)
    assert got.returncode == 0
    assert len(got.stdout) == 200000
    assert len(got.stderr) == 200000
