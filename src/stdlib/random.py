import hashlib
import time as _time
from typing import Any, List, Optional, Sequence, TypeVar

from stdlib._cffi_util import load_rust_ffi

T = TypeVar("T")

_CDEF = """
    void py_rand_seed(uint64_t seed);
    int32_t py_rand_lcg_step(int32_t state);
    int32_t py_rand_bounded(int32_t raw, int32_t span);
    uint64_t py_rand_next_u64(void);
    double py_rand_next_f64(void);
    int32_t py_rand_randint(int64_t lo, int64_t hi, int64_t* out);
    int32_t py_rand_uniform(double a, double b, double* out);
"""

_ffi, _lib = load_rust_ffi(_CDEF)


def seed(a: Optional[Any] = None) -> None:
    """Initialize the Rust PRNG state."""
    if a is None:
        s = int(_time.time_ns()) & 0xFFFFFFFFFFFFFFFF
    elif isinstance(a, int):
        s = a & 0xFFFFFFFFFFFFFFFF
    elif isinstance(a, (bytes, bytearray)):
        s = int.from_bytes(hashlib.sha256(a).digest()[:8], "little")
    elif isinstance(a, str):
        s = int.from_bytes(hashlib.sha256(a.encode("utf-8")).digest()[:8], "little")
    elif isinstance(a, float):
        s = int.from_bytes(
            hashlib.sha256(repr(a).encode("ascii")).digest()[:8], "little"
        )
    else:
        raise TypeError(
            "The only supported seed types are: None, int, float, str, bytes, and bytearray."
        )
    _lib.py_rand_seed(s)


def random() -> float:
    """Return a random floating point number in [0.0, 1.0)."""
    return float(_lib.py_rand_next_f64())


def randint(a: int, b: int) -> int:
    """Return a random integer N such that a <= N <= b (unbiased)."""
    if a > b:
        raise ValueError("a must be less than or equal to b")
    out = _ffi.new("int64_t *")
    rc = int(_lib.py_rand_randint(a, b, out))
    if rc != 0:
        raise ValueError("a must be less than or equal to b")
    return int(out[0])


def uniform(a: float, b: float) -> float:
    """Return a random float N such that a <= N <= b."""
    if a > b:
        raise ValueError("a must be less than or equal to b")
    out = _ffi.new("double *")
    rc = int(_lib.py_rand_uniform(float(a), float(b), out))
    if rc != 0:
        raise ValueError("a must be less than or equal to b")
    return float(out[0])


def choice(seq: Sequence[T]) -> T:
    """Return a random element from a non-empty sequence."""
    if not seq:
        raise IndexError("Cannot choose from an empty sequence")
    index = randint(0, len(seq) - 1)
    return seq[index]


def shuffle(seq: List[Any]) -> None:
    """Shuffle a list in place using the Fisher-Yates algorithm."""
    for i in range(len(seq) - 1, 0, -1):
        j = randint(0, i)
        seq[i], seq[j] = seq[j], seq[i]


def sample(population: Sequence[T], k: int) -> List[T]:
    """Return a list of k unique elements randomly chosen from the population."""
    if k < 0 or k > len(population):
        raise ValueError("k cannot be greater than the population size")
    shuffled = list(population)
    shuffle(shuffled)
    return shuffled[:k]
