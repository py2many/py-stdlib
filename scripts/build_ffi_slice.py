#!/usr/bin/env python3
"""Compile an isolated FFI slice (`rust/src/ffi/<slice>.rs` + selected `gen/*.rs`)
into a standalone cdylib for fast, conflict-free parallel testing by subagents.

Usage:
    python3 scripts/build_ffi_slice.py <slice_name> [gen_mod1 gen_mod2 ...]

Outputs the path to the built `.so` on stdout (suitable for `PY_STDLIB_LIB=...`).
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUST_SRC = ROOT / "rust" / "src"
SLICE_OUT_DIR = ROOT / "rust" / "target" / "slices"


def main() -> int:
    argv = sys.argv[1:]
    extra_ffis: list[str] = []
    positional: list[str] = []
    i = 0
    while i < len(argv):
        if argv[i] == "--extra-ffi" and i + 1 < len(argv):
            extra_ffis.append(argv[i + 1])
            i += 2
        else:
            positional.append(argv[i])
            i += 1

    if len(positional) < 1:
        print(
            "Usage: build_ffi_slice.py [--extra-ffi <ffi_mod>] <slice_name> [gen_mod ...]",
            file=sys.stderr,
        )
        return 2

    slice_name = positional[0]
    gen_mods = positional[1:]
    ffi_names = [slice_name] + [f for f in extra_ffis if f != slice_name]
    for fn in ffi_names:
        ffi_file = RUST_SRC / "ffi" / f"{fn}.rs"
        if not ffi_file.exists():
            print(f"FFI slice not found: {ffi_file}", file=sys.stderr)
            return 1

    SLICE_OUT_DIR.mkdir(parents=True, exist_ok=True)
    ext = (
        ".dylib"
        if sys.platform == "darwin"
        else (".dll" if sys.platform == "win32" else ".so")
    )
    prefix = "" if sys.platform == "win32" else "lib"
    out_lib = SLICE_OUT_DIR / f"{prefix}py_stdlib_{slice_name}{ext}"

    gen_decls = "\n".join(
        f'#[path = "{(RUST_SRC / "gen" / f"{m}.rs").as_posix()}"] pub mod {m};'
        for m in gen_mods
    )
    common_rs = (RUST_SRC / "ffi" / "common.rs").as_posix()
    ffi_decls = "\n".join(
        f'    #[path = "{(RUST_SRC / "ffi" / f"{fn}.rs").as_posix()}"]\n    pub mod {fn};\n    pub use {fn}::*;'
        for fn in ffi_names
    )

    crate_src = f"""#![allow(dead_code)]
pub mod gen {{
{gen_decls}
}}
pub mod ffi {{
    #[path = "{common_rs}"]
    pub mod common;
    pub use common::*;
{ffi_decls}
}}
pub use ffi::*;
"""

    env = os.environ.copy()
    env["PATH"] = f"{Path.home() / '.cargo' / 'bin'}:{env.get('PATH', '')}"

    with tempfile.TemporaryDirectory(prefix=f"slice_{slice_name}_") as td:
        lib_rs = Path(td) / "lib.rs"
        lib_rs.write_text(crate_src, encoding="utf-8")
        cmd = [
            "rustc",
            "--edition=2021",
            "--crate-type=cdylib",
            "-O",
            str(lib_rs),
            "-o",
            str(out_lib),
        ]
        res = subprocess.run(cmd, env=env, capture_output=True, text=True)
        if res.returncode != 0:
            print(res.stderr, file=sys.stderr)
            return res.returncode

    print(str(out_lib))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
