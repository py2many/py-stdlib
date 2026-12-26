# py-stdlib: Python Standard Library in Static Python → Lean 4 + Rust + FFI

Reimplementing the top 100 Python standard library APIs ([top100.txt](top100.txt)) in **Static Python** (`py2many` / `spy-ast`), formally verified with **Lean 4**, transpiled to **Rust**, and wrapped from Python via **`cffi`** — completely avoiding the CPython C-API.

## Why?

* Moves [py2many](https://github.com/py2many/py2many) and Static Python forward with real-world stdlib workloads
* Proves algorithmic invariants, bounds, and test vectors at compile time in **Lean 4**
* Compiles pure algorithms to a fast, native, std-only **Rust** `cdylib` (`libpy_stdlib.so`) wrapped over a clean C ABI via `cffi`
* Supports statically typed overloading (e.g. `listdir(path: str) -> List[str]` and `listdir(path: Path) -> List[Path]`)
* Explores modern Static Python syntax, including JS-like arrow lambdas (`x -> expr`, `(a, b) -> expr`) and PEP 593 dependent types (`Annotated[int, x -> pred]`)

## Architecture

Each algorithmic module is written once in Static Python (`spy/*.py`) and dual-targeted by [`scripts/transpile.py`](scripts/transpile.py):

```text
                       ┌── py2many --lean ──▶ lean/*.lean ──────────▶ lake build (85 theorems)
spy/*.py (Static Py) ──┤
                       └── py2many --rust ──▶ rust/src/gen/*.rs ────┐
                                                                    ├──▶ cargo build --release
                                              rust/src/ffi/*.rs ────┘    (libpy_stdlib.so, 141 FFI fns)
                                                                                   │
                                                                                   ▼ cffi
                                                                          src/stdlib/*.py
                                                                          (101 APIs, 361 tests)
```

### Key Features

* **JS-like arrow lambdas & nested `match` expressions** (`spy-ast`): Used throughout `spy/*.py` for dependent-type predicates (`Year = Annotated[int, y -> 1 <= y <= 9999]`), higher-order closures (`(acc, x) -> acc + x`), and succinct nested `match` dispatch (with single-character literal patterns like `'\\'` and `'*'`, compiling directly to native Rust `match` expressions).
* **Dependent types & contracts**: **38** `Annotated` refinement types and **33** `CHECKER.pre`/`CHECKER.post`/`CHECKER.invariant` specs compiled to Lean 4 subtypes and discharged by `omega`, `decide`, and `native_decide`.
* **Formal verification in Lean 4**: **15 / 15** Static Python modules verify cleanly via `lake build` with **85 theorems** and zero `sorry`s — including full 32-byte FIPS 180-4 SHA-256 NIST vectors, RFC 8259 JSON round-trips, CSV state-machine rules, Thompson NFA regex invariants, ISO-8601 calendar & `timedelta` normalization, ring-buffer `deque` / bounded `lru_cache` bounds, and path/glob matching.
* **Single Rust `cdylib` + `cffi` FFI**: Pure Rust `std`-only crate in `rust/` exposing **141** `extern "C"` symbols with explicit `ByteBuf` ownership/freeing (no CPython C-API, no C++ `std::regex` ReDoS).
* **Runtime-coupled built-ins**: Pure algorithmic cores live in `spy/` → Rust FFI; Python-object-protocol APIs (`type`, `isinstance`, `issubclass`, `getattr`, `setattr`, `hasattr`, `callable`, `memoryview`, `iter`, `next`, `repr`, `format`, `bool`, `namedtuple`, `partial`, `copy.deepcopy`) are exposed as thin Python adapters in `src/stdlib/`.

## Implemented Modules (`top100.txt` — 101 / 101 APIs)

| Category | Python Modules (`src/stdlib/`) | Static Python (`spy/`) | Highlights |
|---|---|---|---|
| **Core built-ins (51)** | `builtins` | `builtins_{math,chars,seq,parse}.py` | Floor `divmod`, banker's `round`, UTF-8 `ord`/`chr`, `bin`/`oct`/`hex`, `ascii`, `range`, `slice`, mergesort `sorted`, radix `int`, `complex` |
| **Files, paths & OS (12)** | `pathlib`, `os`, `shutil` | `path_ops.py` | Verified path join/normalize/parent/basename & O(P·T) DP glob matcher + Rust `std::fs`/`std::env` FFI (`copy2`, symlink-safe `rmtree`) |
| **Data formats, text & hashing (12)** | `json`, `csv`, `re`, `hashlib` | `json_mod.py`, `csv_mod.py`, `re_mod.py`, `hashlib_mod.py` | RFC 8259 JSON, CSV `reader`/`DictReader`, linear-time ReDoS-safe Thompson NFA regex (CPython prefix `re.match`), FIPS 180-4 SHA-256 |
| **Containers & functional (14)** | `collections`, `itertools`, `functools`, `copy` | `collections_mod.py`, `itertools_mod.py`, `functools_mod.py` | Ring-buffer `deque`, `Counter`, `defaultdict`, `namedtuple`, `chain`/`islice`/`product`/`permutations`/`combinations`/`groupby`, bounded `lru_cache`, `partial`, `reduce`, `deepcopy` |
| **Time, math, random & process (12)** | `datetime`, `time`, `math`, `random`, `subprocess` | `datetime_mod.py`, `math_mod.py`, `random_mod.py` | ISO-8601 `fromisoformat`, normalized `timedelta`, `math.{sqrt,floor,ceil,isclose}`, unbiased PRNG `randint`/`choice`, threaded `subprocess.run` with timeout |

## Building, Verifying & Testing

### Prerequisites
* Rust toolchain (`rustc` / `cargo`, edition 2021)
* Python `>= 3.9` with `cffi` and `pytest`
* Optional (for re-transpiling `spy/*.py` and re-verifying proofs): [py2many](https://github.com/py2many/py2many) and Lean 4 (`lean` / `lake`)

### Build Rust FFI library & run tests
```bash
# Build libpy_stdlib.so (std-only, works offline)
cargo build --manifest-path rust/Cargo.toml --release

# Run full test suite (361 tests including 101-API coverage & artifact checks)
pytest -rs -v tests
```

### Re-transpile Static Python & verify Lean 4 proofs
```bash
# Transpile all 15 spy/*.py files -> lean/*.lean (lake build) + rust/src/gen/*.rs + cargo build
python3 scripts/transpile.py --lean --verify-lean --rust --build-rust

# Or target a single module
python3 scripts/transpile.py --file hashlib_mod --lean --verify-lean --rust
```

## Repository Layout

* `spy/` — Static Python sources (arrow lambdas, dependent types, contracts, Lean lemmas)
* `lean/` — Generated Lean 4 proof modules verified with `lake build`
* `rust/` — Cargo `cdylib` (`src/gen/` transpiled Rust + `src/ffi/` C-ABI wrappers)
* `src/stdlib/` — Python `cffi` wrappers and runtime adapters
* `scripts/` — Transpilation, Lean verification, and FFI build drivers
* `tests/` — Differential tests against CPython + `test_verification.py`
