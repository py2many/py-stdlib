import os
import zlib as cp_zlib

import pytest

from stdlib import zlib as st_zlib


def test_constants():
    assert st_zlib.Z_DEFAULT_COMPRESSION == cp_zlib.Z_DEFAULT_COMPRESSION
    assert st_zlib.Z_NO_COMPRESSION == cp_zlib.Z_NO_COMPRESSION
    assert st_zlib.Z_BEST_SPEED == cp_zlib.Z_BEST_SPEED
    assert st_zlib.Z_BEST_COMPRESSION == cp_zlib.Z_BEST_COMPRESSION
    assert st_zlib.MAX_WBITS == cp_zlib.MAX_WBITS


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param(b"", id="empty"),
        pytest.param(b"a", id="1B"),
        pytest.param(b"hello world", id="hello"),
        pytest.param(b"Wikipedia", id="wiki"),
        pytest.param(b"A" * 5000, id="run_5k"),
        pytest.param(
            b"the quick brown fox jumps over the lazy dog. " * 200, id="fox_9k"
        ),
        pytest.param(bytes(range(256)) * 50, id="seq_12k"),
        pytest.param(os.urandom(4096), id="rand_4k"),
        pytest.param(os.urandom(70000), id="rand_70k"),
        pytest.param(b"0123456789abcdef" * 10000, id="rep_160k"),
    ],
)
@pytest.mark.parametrize("level", [0, 1, 6, 9])
def test_roundtrip_and_cpython_interop(payload: bytes, level: int):
    # Direction 1: stdlib.zlib.compress -> CPython zlib.decompress
    st_compressed = st_zlib.compress(payload, level)
    assert isinstance(st_compressed, bytes)
    assert cp_zlib.decompress(st_compressed) == payload

    # Direction 2: CPython zlib.compress -> stdlib.zlib.decompress
    cp_compressed = cp_zlib.compress(payload, level)
    assert st_zlib.decompress(cp_compressed) == payload

    # Self round-trip
    assert st_zlib.decompress(st_compressed) == payload


def test_default_compression_level():
    data = b"compress me please! " * 100
    c = st_zlib.compress(data)
    assert cp_zlib.decompress(c) == data
    assert len(c) < len(data)


def test_bytearray_and_memoryview():
    data = b"hello buffer protocol " * 20
    for obj in (bytearray(data), memoryview(data)):
        c = st_zlib.compress(obj)
        assert cp_zlib.decompress(c) == data
        assert st_zlib.decompress(bytearray(cp_zlib.compress(data))) == data
        assert st_zlib.decompress(memoryview(cp_zlib.compress(data))) == data


def test_adler32_differential():
    samples = [
        b"",
        b"Wikipedia",
        b"hello world",
        bytes(range(256)),
        b"x" * 10000,
        os.urandom(5000),
    ]
    for s in samples:
        assert st_zlib.adler32(s) == cp_zlib.adler32(s)
        assert st_zlib.adler32(s, 0x12345678) == cp_zlib.adler32(s, 0x12345678)
    assert st_zlib.adler32(b"Wikipedia") == 0x11E60398


def test_crc32_differential():
    samples = [
        b"",
        b"123456789",
        b"hello world",
        bytes(range(256)),
        os.urandom(4096),
    ]
    for s in samples:
        assert st_zlib.crc32(s) == cp_zlib.crc32(s)
        assert st_zlib.crc32(s, 0xDEADBEEF) == cp_zlib.crc32(s, 0xDEADBEEF)
    assert st_zlib.crc32(b"123456789") == 0xCBF43926


def test_errors():
    with pytest.raises(st_zlib.error):
        st_zlib.decompress(b"")
    with pytest.raises(st_zlib.error):
        st_zlib.decompress(b"not valid zlib data at all")
    with pytest.raises(st_zlib.error):
        st_zlib.compress(b"abc", 42)
    # Corrupted Adler-32 trailer
    good = bytearray(cp_zlib.compress(b"hello world"))
    good[-1] ^= 0xFF
    with pytest.raises(st_zlib.error):
        st_zlib.decompress(bytes(good))
    # Truncated stream
    good2 = cp_zlib.compress(b"hello world" * 10)
    with pytest.raises(st_zlib.error):
        st_zlib.decompress(good2[:-2])


def test_dynamic_huffman_from_cpython():
    # Large semi-random English-like text reliably triggers BTYPE=10 (dynamic Huffman)
    import random

    rng = random.Random(12345)
    alphabet = "aaaaeeeiiooouubcdfghjklmnpqrstvwxyz   \n"
    text = "".join(rng.choice(alphabet) for _ in range(50000)).encode("ascii")
    for lvl in (1, 3, 6, 9):
        cp_blob = cp_zlib.compress(text, lvl)
        assert st_zlib.decompress(cp_blob) == text
