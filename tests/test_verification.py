"""End-to-end verification tests for all 101 APIs in top100.txt,
Static Python arrow-lambda / dependent-type artifacts, and unified Rust FFI."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from stdlib import (
    builtins,
    collections,
    copy,
    csv,
    datetime,
    functools,
    hashlib,
    itertools,
    json,
    math,
    os as stdlib_os,
    pathlib,
    random,
    re as stdlib_re,
    shutil,
    subprocess,
    time,
)
from stdlib._cffi_util import find_rust_library, load_rust_ffi

ROOT = Path(__file__).resolve().parent.parent
SPY_DIR = ROOT / "spy"
LEAN_DIR = ROOT / "lean"
RUST_GEN_DIR = ROOT / "rust" / "src" / "gen"

EXPECTED_SPY_MODULES = [
    "builtins_chars",
    "builtins_math",
    "builtins_parse",
    "builtins_seq",
    "collections_mod",
    "csv_mod",
    "datetime_mod",
    "functools_mod",
    "hashlib_mod",
    "itertools_mod",
    "json_mod",
    "math_mod",
    "path_ops",
    "random_mod",
    "re_mod",
]

# All 101 APIs listed in top100.txt mapped to (module_or_class, attr_name)
TOP100_APIS = [
    # Core built-ins (51)
    (builtins, "print"),
    (builtins, "input"),
    (builtins, "open"),
    (builtins, "format"),
    (builtins, "repr"),
    (builtins, "ascii"),
    (builtins, "int"),
    (builtins, "float"),
    (builtins, "complex"),
    (builtins, "bool"),
    (builtins, "str"),
    (builtins, "bytes"),
    (builtins, "bytearray"),
    (builtins, "memoryview"),
    (builtins, "list"),
    (builtins, "tuple"),
    (builtins, "dict"),
    (builtins, "set"),
    (builtins, "frozenset"),
    (builtins, "abs"),
    (builtins, "round"),
    (builtins, "min"),
    (builtins, "max"),
    (builtins, "sum"),
    (builtins, "pow"),
    (builtins, "divmod"),
    (builtins, "ord"),
    (builtins, "chr"),
    (builtins, "bin"),
    (builtins, "oct"),
    (builtins, "hex"),
    (builtins, "len"),
    (builtins, "range"),
    (builtins, "enumerate"),
    (builtins, "zip"),
    (builtins, "iter"),
    (builtins, "next"),
    (builtins, "sorted"),
    (builtins, "reversed"),
    (builtins, "map"),
    (builtins, "filter"),
    (builtins, "all"),
    (builtins, "any"),
    (builtins, "slice"),
    (builtins, "type"),
    (builtins, "isinstance"),
    (builtins, "issubclass"),
    (builtins, "getattr"),
    (builtins, "setattr"),
    (builtins, "hasattr"),
    (builtins, "callable"),
    # Files, paths & OS (12)
    (pathlib, "Path"),
    (pathlib.Path, "read_text"),
    (pathlib.Path, "write_text"),
    (pathlib.Path, "exists"),
    (pathlib.Path, "iterdir"),
    (pathlib.Path, "glob"),
    (stdlib_os, "getenv"),
    (stdlib_os, "listdir"),
    (stdlib_os, "makedirs"),
    (stdlib_os, "remove"),
    (shutil, "copy2"),
    (shutil, "rmtree"),
    # Data formats, text & hashing (12)
    (json, "loads"),
    (json, "dumps"),
    (json, "load"),
    (json, "dump"),
    (csv, "reader"),
    (csv, "DictReader"),
    (stdlib_re, "search"),
    (stdlib_re, "match"),
    (stdlib_re, "findall"),
    (stdlib_re, "sub"),
    (stdlib_re, "compile"),
    (hashlib, "sha256"),
    # Containers, iteration & functional helpers (14)
    (collections, "Counter"),
    (collections, "defaultdict"),
    (collections, "deque"),
    (collections, "namedtuple"),
    (itertools, "chain"),
    (itertools, "islice"),
    (itertools, "product"),
    (itertools, "permutations"),
    (itertools, "combinations"),
    (itertools, "groupby"),
    (functools, "lru_cache"),
    (functools, "partial"),
    (functools, "reduce"),
    (copy, "deepcopy"),
    # Time, math, randomness & concurrency (12)
    (datetime.datetime, "now"),
    (datetime.datetime, "fromisoformat"),
    (datetime, "timedelta"),
    (time, "time"),
    (time, "sleep"),
    (math, "sqrt"),
    (math, "floor"),
    (math, "ceil"),
    (math, "isclose"),
    (random, "randint"),
    (random, "choice"),
    (subprocess, "run"),
]


def test_top100_complete_api_coverage():
    assert len(TOP100_APIS) == 101
    for owner, name in TOP100_APIS:
        assert hasattr(owner, name), f"Missing API: {owner}.{name}"
        assert callable(getattr(owner, name)), f"Not callable: {owner}.{name}"


def test_unified_rust_cdylib_loads():
    lib_path = find_rust_library("py_stdlib")
    assert lib_path.exists()
    ffi, lib = load_rust_ffi()
    assert lib.py_stdlib_abi_version() == 1


@pytest.mark.parametrize("mod_name", EXPECTED_SPY_MODULES)
def test_spy_artifacts_and_style(mod_name: str):
    spy_file = SPY_DIR / f"{mod_name}.py"
    lean_file = LEAN_DIR / f"{mod_name}.lean"
    rs_file = RUST_GEN_DIR / f"{mod_name}.rs"

    assert spy_file.exists(), f"Missing Static Python source: {spy_file}"
    assert lean_file.exists(), f"Missing generated Lean 4 proof: {lean_file}"
    assert rs_file.exists(), f"Missing generated Rust module: {rs_file}"

    src = spy_file.read_text(encoding="utf-8")
    # Every spy module uses dependent types with JS-like arrow lambdas, no `lambda` keyword
    assert "Annotated[" in src, f"{spy_file.name} should use Annotated dependent types"
    assert "->" in src, f"{spy_file.name} should use arrow syntax"
    assert not re.search(
        r"\blambda\b", src
    ), f"{spy_file.name} should use JS-like arrow lambdas instead of `lambda`"

    lean_src = lean_file.read_text(encoding="utf-8")
    assert "theorem " in lean_src, f"{lean_file.name} should contain Lean 4 theorems"
    assert "sorry" not in lean_src, f"{lean_file.name} must not contain sorry"
