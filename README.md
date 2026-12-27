# py-stdlib: Python Standard Library in Static Python → Lean 4 + Rust + FFI

Reimplementing the top 200 Python standard library APIs ([top100.txt](top100.txt) + [next100.txt](next100.txt)) in **Static Python** (`py2many` / `spy-ast`), formally verified with **Lean 4**, transpiled to **Rust**, and wrapped from Python via **`cffi`** — completely avoiding the CPython C-API.

## Why?

* Moves [py2many](https://github.com/py2many/py2many) and Static Python forward with real-world stdlib workloads
* Proves algorithmic invariants, bounds, and test vectors at compile time in **Lean 4**
* Compiles pure algorithms to a fast, native, std-only **Rust** `cdylib` (`libpy_stdlib.so`) wrapped over a clean C ABI via `cffi`
* Supports statically typed overloading (e.g. `listdir(path: str) -> List[str]` and `listdir(path: Path) -> List[Path]`)
* Explores modern Static Python syntax, including JS-like arrow lambdas (`x -> expr`, `(a, b) -> expr`) and PEP 593 dependent types (`Annotated[int, x -> pred]`)

## Architecture

Each algorithmic module is written once in Static Python (`spy/*.py`) and dual-targeted by [`scripts/transpile.py`](scripts/transpile.py):

```text
                       ┌── py2many --lean ──▶ lean/*.lean ──────────▶ lake build (160 theorems)
spy/*.py (Static Py) ──┤
                       └── py2many --rust ──▶ rust/src/gen/*.rs ────┐
                                                                    ├──▶ cargo build --release
                                              rust/src/ffi/*.rs ────┘    (libpy_stdlib.so, 258 FFI fns)
                                                                                   │
                                                                                   ▼ cffi
                                                                          src/stdlib/*.py
                                                                          (201 APIs, 971 tests)
```

### Key Features

* **JS-like arrow lambdas & nested `match` expressions** (`spy-ast`): Used throughout `spy/*.py` for dependent-type predicates (`Year = Annotated[int, y -> 1 <= y <= 9999]`), higher-order closures (`(acc, x) -> acc + x`), and succinct nested `match` dispatch (with single-character literal patterns like `'\\'` and `'*'`, compiling directly to native Rust `match` expressions).
* **Dependent types & contracts**: **61** `Annotated` refinement types and **43** `CHECKER.pre`/`CHECKER.post`/`CHECKER.invariant` specs compiled to Lean 4 subtypes and discharged by `omega`, `decide`, and `native_decide`.
* **Formal verification in Lean 4**: **27 / 27** Static Python modules verify cleanly via `lake build` with **160 theorems** and zero `sorry`s — including full FIPS 180-4 SHA-256/SHA-1/SHA-512 & RFC 1321 MD5 test vectors, RFC 4648 Base64/Base32, IEEE CRC-32 & Adler-32, RFC 1950/1951 zlib/DEFLATE framing, RFC 8259 JSON round-trips, RFC 3986 percent-encoding, IPv4 CIDR arithmetic, binary search & min-heap invariants, struct alignment & endianness codecs, CSV state-machine rules, Thompson NFA regex invariants, Ratcliff-Obershelp diff & edit distance, ISO-8601 calendar & `timedelta` normalization, ring-buffer `deque` / bounded `lru_cache` bounds, and path/glob matching.
* **Single Rust `cdylib` + `cffi` FFI**: Pure Rust `std`-only crate in `rust/` exposing **258** `extern "C"` symbols with explicit `ByteBuf` ownership/freeing (no CPython C-API, no external Rust crates, no C++ `std::regex` ReDoS).
* **Runtime-coupled built-ins**: Pure algorithmic cores live in `spy/` → Rust FFI; Python-object-protocol APIs (`type`, `isinstance`, `issubclass`, `getattr`, `setattr`, `hasattr`, `callable`, `memoryview`, `iter`, `next`, `repr`, `format`, `bool`, `namedtuple`, `partial`, `copy.deepcopy`) are exposed as thin Python adapters in `src/stdlib/`.

## Implemented Modules (`top100.txt` + `next100.txt` — 201 / 201 APIs)

| Category | Python Modules (`src/stdlib/`) | Static Python (`spy/`) | Highlights |
|---|---|---|---|
| **Core built-ins (51)** | `builtins` | `builtins_{math,chars,seq,parse}.py` | Floor `divmod`, banker's `round`, UTF-8 `ord`/`chr`, `bin`/`oct`/`hex`, `ascii`, `range`, `slice`, mergesort `sorted`, radix `int`, `complex` |
| **Files, paths & OS (16)** | `pathlib`, `os` (+ `os.path`), `shutil` | `path_ops.py`, `cli_log_mod.py` | Verified path join/normalize/parent/basename/`splitext` & O(P·T) DP glob matcher + Rust `std::fs`/`std::env` FFI (`copy2`, symlink-safe `rmtree`, `abspath`) |
| **Data formats, text & hashing (17)** | `json`, `csv` (reader + writer), `re`, `hashlib` (`sha256`/`md5`/`sha1`/`sha512`) | `json_mod.py`, `csv_mod.py`, `config_mod.py`, `re_mod.py`, `hashlib_mod.py`, `crypto_ext_mod.py` | RFC 8259 JSON, CSV `reader`/`DictReader`/`writer`/`DictWriter`, linear-time ReDoS-safe Thompson NFA regex, FIPS 180-4 SHA-256/SHA-1/SHA-512 & RFC 1321 MD5 |
| **Containers & functional (18)** | `collections`, `itertools`, `functools`, `copy`, `operator` | `collections_mod.py`, `itertools_mod.py`, `functools_mod.py` | Ring-buffer `deque`, `Counter`, `defaultdict`, `namedtuple`, `chain`/`islice`/`product`/`permutations`/`combinations`/`groupby`, bounded `lru_cache`, `partial`, `reduce`, `deepcopy`, `itemgetter`/`attrgetter`/`methodcaller` |
| **Time, math, stats & exact numbers (28)** | `datetime`, `time`, `math`, `random`, `subprocess`, `statistics`, `fractions`, `decimal` | `datetime_mod.py`, `math_mod.py`, `math_ext_mod.py`, `stats_mod.py`, `random_mod.py` | ISO-8601 `fromisoformat`, normalized `timedelta`, `gcd`/`lcm`/`comb`/`perm`/`factorial`/`log`/`exp`, `mean`/`median`/`stdev`/`variance`/`mode`, exact `Fraction` & `Decimal`, unbiased PRNG, threaded `subprocess.run` |
| **Binary encoding, crypto & IDs (17)** | `base64`, `binascii`, `hmac`, `secrets`, `uuid` | `base64_mod.py`, `crypto_ext_mod.py` | RFC 4648 Base64/URL-safe/Base32, hex, CRC-32, Adler-32, RFC 2104 HMAC & constant-time `compare_digest`, OS CSPRNG `secrets`, RFC 4122 `UUID`/`uuid4`/`uuid5` |
| **Algorithms & binary packing (12)** | `bisect`, `heapq`, `struct` | `algo_mod.py`, `struct_mod.py` | Verified `bisect_left`/`bisect_right`/`insort`, min-heap `heapify`/`heappush`/`heappop`/`nlargest`/`nsmallest`, aligned/endian `struct.{pack,unpack,calcsize}` |
| **Text processing, diff & patterns (15)** | `textwrap`, `difflib`, `fnmatch`, `string`, `shlex` | `text_ops_mod.py`, `difflib_mod.py` | `wrap`/`fill`/`dedent`/`indent`/`shorten`, `SequenceMatcher`/`unified_diff`/`get_close_matches`, `fnmatch` char classes, `string.Template`/`capwords`, POSIX `shlex.{split,quote}` |
| **Web, networking & config (14)** | `urllib.parse`, `ipaddress`, `tomllib`, `configparser` | `net_parse_mod.py`, `config_mod.py` | RFC 3986 `urlparse`/`urlunparse`/`urljoin`/`quote`/`unquote`/`urlencode`/`parse_qs`, IPv4/IPv6 CIDR `ipaddress`, TOML v1.0 `tomllib`, INI `ConfigParser` |
| **Compression, I/O, CLI & logging (13)** | `zlib`, `glob`, `tempfile`, `io`, `argparse`, `logging` | `zlib_mod.py`, `cli_log_mod.py` | Bidirectional CPython-interop RFC 1950/1951 `zlib` (stored/fixed/dynamic Huffman DEFLATE), `glob`/`iglob`, atomic `tempfile`, `StringIO`/`BytesIO`, `ArgumentParser`, hierarchical `logging` |

## Building, Verifying & Testing

### Prerequisites
* Rust toolchain (`rustc` / `cargo`, edition 2021)
* Python `>= 3.9` with `cffi` and `pytest`
* Optional (for re-transpiling `spy/*.py` and re-verifying proofs): [py2many](https://github.com/py2many/py2many) and Lean 4 (`lean` / `lake`)

### Build Rust FFI library & run tests
```bash
# Build libpy_stdlib.so (std-only, works offline)
cargo build --manifest-path rust/Cargo.toml --release

# Run full test suite (971 tests including 201-API coverage & artifact checks)
pytest -rs -v tests
```

### Re-transpile Static Python & verify Lean 4 proofs
```bash
# Transpile all 27 spy/*.py files -> lean/*.lean (lake build) + rust/src/gen/*.rs + cargo build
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
