import decimal as py_dec
import math

import pytest

from stdlib.decimal import (
    ROUND_CEILING,
    ROUND_DOWN,
    ROUND_FLOOR,
    ROUND_HALF_EVEN,
    ROUND_HALF_UP,
    ROUND_UP,
    Decimal,
    DivisionByZero,
    InvalidOperation,
    localcontext,
)


def test_construction_and_predicates():
    cases = [
        "0",
        "-0",
        "1.20",
        "-3.45",
        "1e-5",
        "1.5E+3",
        "0.0000001",
        "Infinity",
        "-Inf",
        "NaN",
        "-NaN",
        12345,
        -678,
        (0, (1, 2, 3), -2),
        (1, (4, 5), 1),
        (0, (0,), "F"),
        (0, (), "n"),
    ]
    for val in cases:
        d = Decimal(val)
        rd = py_dec.Decimal(val)
        assert str(d) == str(rd), f"Mismatch for {val!r}: {d} != {rd}"
        assert d.is_nan() == rd.is_nan()
        assert d.is_infinite() == rd.is_infinite()
        assert d.is_signed() == rd.is_signed()
        assert d.is_zero() == rd.is_zero()

    with pytest.raises(InvalidOperation):
        Decimal("not-a-decimal")


def test_arithmetic_differential():
    pairs = [
        ("0.1", "0.2"),
        ("1.25", "3.75"),
        ("-5.5", "2.25"),
        ("100.00", "0.01"),
        ("1", "3"),
        ("10", "4"),
        ("-7", "2"),
        ("12345678901234567890.12345", "98765432109876543210.98765"),
    ]
    for a_s, b_s in pairs:
        a, b = Decimal(a_s), Decimal(b_s)
        ra, rb = py_dec.Decimal(a_s), py_dec.Decimal(b_s)
        assert str(a + b) == str(ra + rb)
        assert str(a - b) == str(ra - rb)
        assert str(a * b) == str(ra * rb)
        assert str(a / b) == str(ra / rb)
        assert str(a // b) == str(ra // rb)
        assert str(a % b) == str(ra % rb)
        assert str(-a) == str(-ra)
        assert str(+a) == str(+ra)
        assert str(abs(a)) == str(abs(ra))

    assert str(Decimal("0.1") + Decimal("0.2")) == "0.3"
    assert Decimal("2") + 3 == Decimal("5")
    assert 3 - Decimal("1.5") == Decimal("1.5")
    assert Decimal("2.5") * 4 == Decimal("10.0")
    assert math.isclose(float(Decimal("1") / Decimal("3")), 1.0 / 3.0, rel_tol=1e-15)

    with pytest.raises(DivisionByZero):
        _ = Decimal("1") / Decimal("0")
    with pytest.raises(InvalidOperation):
        _ = Decimal("0") / Decimal("0")
    with pytest.raises(InvalidOperation):
        _ = Decimal("Infinity") - Decimal("Infinity")


def test_quantize_all_rounding_modes():
    modes = [
        ROUND_HALF_EVEN,
        ROUND_HALF_UP,
        ROUND_DOWN,
        ROUND_UP,
        ROUND_FLOOR,
        ROUND_CEILING,
    ]
    values = ["2.5", "3.5", "-2.5", "-3.5", "2.4", "2.6", "-2.4", "-2.6", "1.235"]
    targets = ["1", "0.1", "0.01"]
    for val in values:
        for tgt in targets:
            for mode in modes:
                ours = Decimal(val).quantize(Decimal(tgt), rounding=mode)
                ref = py_dec.Decimal(val).quantize(py_dec.Decimal(tgt), rounding=mode)
                assert str(ours) == str(
                    ref
                ), f"quantize({val}, {tgt}, {mode}): {ours} != {ref}"


def test_normalize_and_comparisons():
    assert str(Decimal("1.2000").normalize()) == str(
        py_dec.Decimal("1.2000").normalize()
    )
    assert str(Decimal("120.0").normalize()) == str(py_dec.Decimal("120.0").normalize())
    assert str(Decimal("0.00").normalize()) == str(py_dec.Decimal("0.00").normalize())

    assert Decimal("1.0") == Decimal("1.00")
    assert Decimal("-0") == Decimal("0")
    assert Decimal("2") == 2
    assert Decimal("1.5") < Decimal("2.0")
    assert Decimal("-2.0") < Decimal("-1.5")
    assert Decimal("3.0") >= 3
    assert Decimal("NaN") != Decimal("NaN")
    assert not (Decimal("NaN") == Decimal("NaN"))
    with pytest.raises(InvalidOperation):
        _ = Decimal("NaN") < Decimal("1")

    assert hash(Decimal("2")) == hash(2)
    assert hash(Decimal("2.00")) == hash(Decimal("2"))
    assert hash(Decimal("0.5")) == hash(0.5)

    with localcontext() as ctx:
        ctx.prec = 6
        assert str(Decimal("1") / Decimal("7")) == "0.142857"
