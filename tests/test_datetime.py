import pytest

from stdlib.datetime import datetime, timedelta, timezone


def test_datetime_now():
    dt = datetime.now()
    assert isinstance(dt, datetime)
    assert 2020 <= dt.year <= 2030  # Adjust this range as needed
    assert 1 <= dt.month <= 12
    assert 1 <= dt.day <= 31
    assert 0 <= dt.hour <= 23
    assert 0 <= dt.minute <= 59
    assert 0 <= dt.second <= 59
    assert 0 <= dt.microsecond <= 999999


def test_datetime_init():
    dt = datetime(2022, 12, 25, 12, 30, 45, 123456)
    assert dt.year == 2022
    assert dt.month == 12
    assert dt.day == 25
    assert dt.hour == 12
    assert dt.minute == 30
    assert dt.second == 45
    assert dt.microsecond == 123456


def test_datetime_str():
    dt = datetime(2022, 12, 25, 12, 30, 45, 123456)
    expected_str = "2022-12-25 12:30:45.123456"
    assert str(dt) == expected_str


def test_datetime_invalid_input():
    with pytest.raises(TypeError):
        datetime("2022", 12, 25, 12, 30, 45, 123456)  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        datetime(2022, 13, 25, 12, 30, 45, 123456)

    with pytest.raises(ValueError):
        datetime(2022, 12, 32, 12, 30, 45, 123456)

    with pytest.raises(ValueError):
        datetime(2022, 12, 25, 24, 30, 45, 123456)

    with pytest.raises(ValueError):
        datetime(2022, 12, 25, 12, 60, 45, 123456)

    with pytest.raises(ValueError):
        datetime(2022, 12, 25, 12, 30, 60, 123456)

    with pytest.raises(ValueError):
        datetime(2022, 12, 25, 12, 30, 45, 1000000)

    # Leap-year validation
    assert datetime(2024, 2, 29).day == 29
    with pytest.raises(ValueError):
        datetime(2023, 2, 29)
    with pytest.raises(ValueError):
        datetime(1900, 2, 29)
    assert datetime(2000, 2, 29).day == 29


def test_datetime_fromisoformat():
    d = datetime.fromisoformat("2024-02-29")
    assert (d.year, d.month, d.day, d.hour, d.minute, d.second, d.microsecond) == (
        2024,
        2,
        29,
        0,
        0,
        0,
        0,
    )

    dt = datetime.fromisoformat("2024-03-15T14:30:45.123456")
    assert (
        dt.year,
        dt.month,
        dt.day,
        dt.hour,
        dt.minute,
        dt.second,
        dt.microsecond,
    ) == (
        2024,
        3,
        15,
        14,
        30,
        45,
        123456,
    )

    dt_sp = datetime.fromisoformat("2024-03-15 08:05:09.5")
    assert dt_sp.microsecond == 500000

    dt_z = datetime.fromisoformat("2024-03-15T14:30:45Z")
    assert dt_z.tzinfo == timezone.utc

    dt_off = datetime.fromisoformat("2024-03-15T16:30:45+02:00")
    assert dt_off == dt_z  # Aware comparison normalizes offsets

    with pytest.raises(ValueError):
        datetime.fromisoformat("2023-02-29")
    with pytest.raises(ValueError):
        datetime.fromisoformat("not-a-date")
    with pytest.raises(ValueError):
        datetime.fromisoformat("2024-03-15T25:00:00")
    with pytest.raises(TypeError):
        datetime.fromisoformat(12345)  # type: ignore[arg-type]


def test_timedelta_normalization_and_ops():
    td = timedelta(days=1, seconds=3661, microseconds=1_500_000)
    assert td.days == 1
    assert td.seconds == 3662
    assert td.microseconds == 500_000
    assert td.total_seconds() == pytest.approx(86400 + 3662.5)

    neg = timedelta(microseconds=-1)
    assert (neg.days, neg.seconds, neg.microseconds) == (-1, 86399, 999999)

    assert timedelta(hours=2) + timedelta(minutes=30) == timedelta(seconds=9000)
    assert timedelta(days=2) - timedelta(hours=12) == timedelta(days=1, hours=12)
    assert timedelta(minutes=5) * 3 == timedelta(minutes=15)
    assert 2 * timedelta(seconds=30) == timedelta(minutes=1)
    assert timedelta(seconds=10) < timedelta(seconds=20)
    assert -timedelta(seconds=5) == timedelta(days=-1, seconds=86395)


def test_datetime_arithmetic_and_comparisons():
    dt1 = datetime(2024, 2, 28, 23, 30, 0)
    dt2 = dt1 + timedelta(hours=1)
    assert dt2 == datetime(2024, 2, 29, 0, 30, 0)
    assert dt2 - timedelta(hours=1) == dt1
    assert dt2 - dt1 == timedelta(hours=1)
    assert dt1 < dt2
    assert dt2 > dt1
    assert dt1 <= dt1
    assert dt1 >= dt1

    # Non-leap year skips Feb 29
    assert datetime(2023, 2, 28, 12, 0) + timedelta(days=1) == datetime(
        2023, 3, 1, 12, 0
    )

    # Naive vs aware comparison raises TypeError
    aware = datetime.fromisoformat("2024-02-28T23:30:00Z")
    with pytest.raises(TypeError):
        _ = dt1 < aware
    assert dt1 != aware
