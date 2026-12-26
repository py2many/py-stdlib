from typing import Annotated

from py2many.spec import CHECKER, result
from py2many.theorem import by, lemma

Year = Annotated[int, y -> 1 <= y <= 9999]
Month = Annotated[int, m -> 1 <= m <= 12]
Day = Annotated[int, d -> 1 <= d <= 31]
Hour = Annotated[int, h -> 0 <= h <= 23]
Minute = Annotated[int, m -> 0 <= m <= 59]
Second = Annotated[int, s -> 0 <= s <= 59]
Microsecond = Annotated[int, u -> 0 <= u <= 999999]


def is_leap_year(year: Year) -> bool:
    return match year % 400:
        0: True
        _: match year % 100:
            0: False
            _: year % 4 == 0


def days_in_month(year: Year, month: Month) -> int:
    leap_flag: int = 1 if is_leap_year(year) else 0
    return match month:
        2: match leap_flag:
            1: 29
            _: 28
        4: 30
        6: 30
        9: 30
        11: 30
        _: 31


def is_valid_date(year: int, month: int, day: int) -> bool:
    if year < 1:
        return False
    else:
        if year > 9999:
            return False
        else:
            if month < 1:
                return False
            else:
                if month > 12:
                    return False
                else:
                    if day < 1:
                        return False
                    else:
                        dim: int = days_in_month(year, month)
                        return day <= dim


def is_valid_time(hour: int, minute: int, second: int, microsecond: int) -> bool:
    if hour < 0 or hour > 23:
        return False
    if minute < 0 or minute > 59:
        return False
    if second < 0 or second > 59:
        return False
    if microsecond < 0 or microsecond > 999999:
        return False
    return True


def timedelta_norm_micros(microseconds: int) -> int:
    if CHECKER.pre:
        microseconds >= 0
    out: int = microseconds % 1000000
    if CHECKER.post:
        0 <= result and result < 1000000
    return out


def timedelta_norm_seconds(seconds: int, microseconds: int) -> int:
    if CHECKER.pre:
        seconds >= 0 and microseconds >= 0
    total_sec: int = seconds + (microseconds // 1000000)
    out: int = total_sec % 86400
    if CHECKER.post:
        0 <= result and result < 86400
    return out


def timedelta_norm_days(days: int, seconds: int, microseconds: int) -> int:
    if CHECKER.pre:
        days >= 0 and seconds >= 0 and microseconds >= 0
    total_sec: int = seconds + (microseconds // 1000000)
    return days + (total_sec // 86400)


def parse_iso_digit(code: int) -> int:
    if code >= 48 and code <= 57:
        return code - 48
    return -1


@lemma
@by("native_decide")
def leap_year_2000() -> bool:
    return is_leap_year(2000) == True


@lemma
@by("native_decide")
def leap_year_1900() -> bool:
    return is_leap_year(1900) == False


@lemma
@by("native_decide")
def leap_year_2024() -> bool:
    return is_leap_year(2024) == True


@lemma
@by("native_decide")
def feb_2024_days() -> bool:
    return days_in_month(2024, 2) == 29


@lemma
@by("native_decide")
def feb_2023_days() -> bool:
    return days_in_month(2023, 2) == 28


@lemma
@by("native_decide")
def valid_date_2024_02_29() -> bool:
    return is_valid_date(2024, 2, 29) == True


@lemma
@by("native_decide")
def invalid_date_2023_02_29() -> bool:
    return is_valid_date(2023, 2, 29) == False


@lemma
@by("native_decide")
def norm_micros_example() -> bool:
    return timedelta_norm_micros(2123456) == 123456


@lemma
@by("native_decide")
def norm_seconds_example() -> bool:
    return timedelta_norm_seconds(90060, 1123456) == 3661


@lemma
@by("native_decide")
def norm_days_example() -> bool:
    return timedelta_norm_days(0, 90060, 1123456) == 1
