#!/usr/bin/env python3
"""Dual-target Static Python transpiler & verifier for py-stdlib.

Transpiles Static Python sources in `spy/*.py` into:
  1. Lean 4 proofs in `lean/*.lean` (verified with `lake build` via lean-runner.sh)
  2. Rust modules in `rust/src/gen/*.rs` (compiled into `libpy_stdlib.so`)
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Optional

ROOT = Path(__file__).resolve().parent.parent
SPY_DIR = ROOT / "spy"
LEAN_DIR = ROOT / "lean"
RUST_DIR = ROOT / "rust"
RUST_GEN_DIR = RUST_DIR / "src" / "gen"

PY2MANY_BIN = Path(
    os.environ.get("PY2MANY_BIN", "/home/ubuntu/src/py2many/.venv/bin/py2many")
)
LEAN_RUNNER = Path(
    os.environ.get("LEAN_RUNNER", "/home/ubuntu/src/py2many/scripts/lean-runner.sh")
)

RUST_BASE_TYPE_MAP = {
    "int": "i32",
    "i8": "i8",
    "i16": "i16",
    "i32": "i32",
    "i64": "i64",
    "u8": "u8",
    "u16": "u16",
    "u32": "u32",
    "u64": "u64",
    "c_int8": "i8",
    "c_int16": "i16",
    "c_int32": "i32",
    "c_int64": "i64",
    "c_uint8": "u8",
    "c_uint16": "u16",
    "c_uint32": "u32",
    "c_uint64": "u64",
    "float": "f64",
    "f32": "f32",
    "f64": "f64",
    "bool": "bool",
    "str": "&'static str",
}


def build_env() -> dict[str, str]:
    env = os.environ.copy()
    extra = [
        str(Path.home() / ".cargo" / "bin"),
        str(Path.home() / ".elan" / "bin"),
        str(PY2MANY_BIN.parent),
    ]
    env["PATH"] = ":".join(extra) + ":" + env.get("PATH", "")
    return env


def _postprocess_rust(rs_path: Path) -> None:
    """Make py2many --rust output cleanly embeddable as a Rust library submodule."""
    text = rs_path.read_text(encoding="utf-8")

    # 1. Strip embedded cargo-script doc-comment block (`//! ```cargo ... ``` `)
    lines = text.splitlines()
    cleaned: List[str] = []
    in_cargo = False
    for line in lines:
        stripped = line.strip()
        if not in_cargo and stripped.startswith("//!") and "```cargo" in stripped:
            in_cargo = True
            continue
        if in_cargo:
            if stripped.startswith("//!") and "```" in stripped:
                in_cargo = False
            continue
        cleaned.append(line)
    text = "\n".join(cleaned) + "\n"

    # 2. Lower `pub const Name = Annotated[(Base, ...)];` or `DependentType(Base, ...)`
    #    into valid `pub type Name = <RustBase>;`
    def replace_annotated(m: re.Match[str]) -> str:
        alias = m.group(1)
        base = m.group(2).strip()
        rust_base = RUST_BASE_TYPE_MAP.get(base, base)
        return f"pub type {alias} = {rust_base};"

    text = re.sub(
        r"^pub const (\w+)\s*=\s*Annotated\[\s*\(\s*([A-Za-z0-9_]+)\s*,.*?\)\s*\];$",
        replace_annotated,
        text,
        flags=re.MULTILINE,
    )
    text = re.sub(
        r"^pub const (\w+)\s*=\s*DependentType\(\s*([A-Za-z0-9_]+)\s*,.*?\);$",
        replace_annotated,
        text,
        flags=re.MULTILINE,
    )

    # 3. Allow dead_code in generated modules (helper lemmas / unused exports)
    if "#![allow(dead_code)]" not in text:
        text = "#![allow(dead_code)]\n" + text

    rs_path.write_text(text, encoding="utf-8")

    # 4. Format with rustfmt
    res = subprocess.run(
        ["rustfmt", "--edition=2021", str(rs_path)],
        env=build_env(),
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"rustfmt failed on {rs_path}:\n{res.stderr}")


def transpile_rust(spy_file: Path) -> Path:
    RUST_GEN_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(PY2MANY_BIN),
        "--rust",
        "--ignore-formatter-errors",
        str(spy_file),
        "--outdir",
        str(RUST_GEN_DIR),
    ]
    res = subprocess.run(cmd, env=build_env(), capture_output=True, text=True)
    rs_path = RUST_GEN_DIR / f"{spy_file.stem}.rs"
    if not rs_path.exists():
        raise RuntimeError(
            f"py2many --rust failed for {spy_file}:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )
    _postprocess_rust(rs_path)
    return rs_path


def transpile_lean(spy_file: Path, verify: bool = False) -> Path:
    LEAN_DIR.mkdir(parents=True, exist_ok=True)
    py2many_py = PY2MANY_BIN.parent / "python"
    lower_script = ROOT / "scripts" / "_lower_match_lean.py"
    with tempfile.TemporaryDirectory(prefix="lean_lower_") as td:
        lowered = Path(td) / spy_file.name
        lres = subprocess.run(
            [str(py2many_py), str(lower_script), str(spy_file), str(lowered)],
            env=build_env(),
            capture_output=True,
            text=True,
        )
        if lres.returncode != 0:
            raise RuntimeError(
                f"match lowering failed for {spy_file}:\nSTDOUT:\n{lres.stdout}\nSTDERR:\n{lres.stderr}"
            )
        cmd = [
            str(PY2MANY_BIN),
            "--lean",
            str(lowered),
            "--outdir",
            str(LEAN_DIR),
        ]
        res = subprocess.run(cmd, env=build_env(), capture_output=True, text=True)
    lean_path = LEAN_DIR / f"{spy_file.stem}.lean"
    if res.returncode != 0 or not lean_path.exists():
        raise RuntimeError(
            f"py2many --lean failed for {spy_file}:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )
    if verify:
        verify_lean(lean_path)
    return lean_path


def verify_lean(lean_path: Path) -> None:
    cmd = [str(LEAN_RUNNER), "build", str(lean_path)]
    res = subprocess.run(cmd, env=build_env(), capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(
            f"Lean 4 verification failed for {lean_path}:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )


def build_rust(release: bool = True) -> Path:
    cmd = [
        "cargo",
        "build",
        "--manifest-path",
        str(RUST_DIR / "Cargo.toml"),
        "--offline",
    ]
    if release:
        cmd.append("--release")
    res = subprocess.run(cmd, env=build_env(), capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(
            f"cargo build failed:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )
    profile = "release" if release else "debug"
    ext = (
        ".dylib"
        if sys.platform == "darwin"
        else (".dll" if sys.platform == "win32" else ".so")
    )
    prefix = "" if sys.platform == "win32" else "lib"
    return RUST_DIR / "target" / profile / f"{prefix}py_stdlib{ext}"


def resolve_files(names: Optional[List[str]]) -> List[Path]:
    if not names:
        return sorted(SPY_DIR.glob("*.py"))
    out: List[Path] = []
    for n in names:
        p = Path(n)
        if not p.exists():
            p = SPY_DIR / (n if n.endswith(".py") else f"{n}.py")
        if not p.exists():
            raise FileNotFoundError(f"Static Python file not found: {n}")
        out.append(p)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Transpile Static Python to Lean 4 & Rust")
    ap.add_argument(
        "--file", action="append", help="Specific spy module name(s) or path(s)"
    )
    ap.add_argument("--rust", action="store_true", help="Transpile to Rust")
    ap.add_argument("--lean", action="store_true", help="Transpile to Lean 4")
    ap.add_argument(
        "--verify-lean",
        action="store_true",
        help="Verify generated Lean 4 via lake build",
    )
    ap.add_argument(
        "--build-rust",
        action="store_true",
        help="Compile rust/ crate into libpy_stdlib",
    )
    args = ap.parse_args()

    if not (args.rust or args.lean or args.verify_lean or args.build_rust):
        args.rust = True
        args.lean = True
        args.verify_lean = True
        args.build_rust = True

    files = resolve_files(args.file)
    for f in files:
        if args.lean or args.verify_lean:
            lp = transpile_lean(f, verify=args.verify_lean)
            status = "verified" if args.verify_lean else "generated"
            print(f"[lean:{status}] {lp.relative_to(ROOT)}")
        if args.rust:
            rp = transpile_rust(f)
            print(f"[rust:generated] {rp.relative_to(ROOT)}")

    if args.build_rust:
        lib = build_rust(release=True)
        print(f"[rust:built] {lib.relative_to(ROOT)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
