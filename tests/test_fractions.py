from decimal import Decimal
import fractions as py_frac
import math

import pytest

from stdlib.fractions import Fraction


def test_construction_and_canonical():
    cases = [
        (),
        (0,),
        (5,),
        (-7,),
        (6, -8),
        (-6, -8),
        (0, -5),
        ("-3/7",),
        (" 1_000 / 2_500 ",),
        ("1.25",),
        ("-3.5e-2",),
        ("2e3",),
        (0.5,),
        (-2.25,),
        (Decimal("1.1"),),
        (Decimal("-0.125"),),
    ]
    for args in cases:
        ours = Fraction(*args)
        ref = py_frac.Fraction(*args)
        assert ours.numerator == ref.numerator
        assert ours.denominator == ref.denominator
        assert str(ours) == str(ref)
        assert repr(ours) == repr(ref)

    assert Fraction.from_float(0.75) == Fraction(3, 4)
    assert Fraction.from_decimal(Decimal("2.5")) == Fraction(5, 2)
    with pytest.raises(ZeroDivisionError):
        Fraction(1, 0)
    with pytest.raises(ZeroDivisionError):
        Fraction("3/0")
    with pytest.raises(ValueError):
        Fraction("not-a-fraction")


def test_arithmetic_differential():
    pairs = [
        ((1, 2), (1, 3)),
        ((-3, 4), (5, 6)),
        ((7, 8), (0, 1)),
        ((10, 3), (-5, 7)),
        ((10**25 + 1, 3), (10**25 + 2, 5)),
    ]
    for a_args, b_args in pairs:
        a, b = Fraction(*a_args), Fraction(*b_args)
        ra, rb = py_frac.Fraction(*a_args), py_frac.Fraction(*b_args)

        for ours, ref in [
            (a + b, ra + rb),
            (a - b, ra - rb),
            (a * b, ra * rb),
            (a + 2, ra + 2),
            (2 + a, 2 + ra),
            (a - 3, ra - 3),
            (3 - a, 3 - ra),
            (a * 5, ra * 5),
            (5 * a, 5 * ra),
            (-a, -ra),
            (+a, +ra),
            (abs(a), abs(ra)),
        ]:
            assert (ours.numerator, ours.denominator) == (
                ref.numerator,
                ref.denominator,
            )

        if b != 0:
            q = a / b
            rq = ra / rb
            assert isinstance(q, Fraction)
            assert (q.numerator, q.denominator) == (rq.numerator, rq.denominator)
            assert (a // b) == (ra // rb)
            rm = a % b
            rrm = ra % rb
            assert isinstance(rm, Fraction)
            assert (rm.numerator, rm.denominator) == (rrm.numerator, rrm.denominator)

    assert Fraction(2, 3) ** 3 == Fraction(8, 27)
    assert Fraction(2, 3) ** -2 == Fraction(9, 4)
    assert Fraction(2, 3) ** 0 == Fraction(1, 1)
    assert math.isclose(Fraction(1, 2) + 0.25, 0.75)
    assert math.isclose(0.5 - Fraction(1, 4), 0.25)
    with pytest.raises(ZeroDivisionError):
        _ = Fraction(1, 2) / Fraction(0, 1)


def test_comparisons_and_hash():
    f_half = Fraction(1, 2)
    f_third = Fraction(1, 3)
    assert f_half == 0.5
    assert f_half == Fraction(2, 4)
    assert f_third != (1 / 3)
    assert f_third < f_half
    assert f_half > f_third
    assert f_third <= f_third
    assert f_half >= 0.5
    assert Fraction(3, 1) == 3
    assert hash(Fraction(3, 1)) == hash(3)
    assert hash(Fraction(1, 2)) == hash(0.5)
    assert hash(Fraction(-5, 3)) == hash(py_frac.Fraction(-5, 3))
    assert not (f_half == float("nan"))
    assert f_half != float("nan")
    assert f_half < float("inf")
    assert f_half > float("-inf")


def test_limit_denominator_and_rounding():
    pi_frac = Fraction.from_float(math.pi).limit_denominator(1000)
    ref_pi = py_frac.Fraction.from_float(math.pi).limit_denominator(1000)
    assert (pi_frac.numerator, pi_frac.denominator) == (
        ref_pi.numerator,
        ref_pi.denominator,
    )
    assert Fraction("3.14159").limit_denominator(100) == Fraction(311, 99)
    assert math.floor(Fraction(-7, 3)) == -3
    assert math.ceil(Fraction(-7, 3)) == -2
    assert math.trunc(Fraction(-7, 3)) == -2
    assert round(Fraction(5, 2)) == 2
    assert round(Fraction(7, 2)) == 4
    with pytest.raises(ValueError):
        Fraction(1, 3).limit_denominator(0)
