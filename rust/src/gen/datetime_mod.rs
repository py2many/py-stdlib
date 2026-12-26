#![allow(dead_code)]
#![allow(clippy::assertions_on_constants)]
#![allow(clippy::bool_comparison)]
#![allow(clippy::collapsible_else_if)]
#![allow(clippy::comparison_to_empty)]
#![allow(clippy::double_parens)] // https://github.com/adsharma/py2many/issues/17
#![allow(clippy::eq_op)]
#![allow(clippy::let_with_type_underscore)]
#![allow(clippy::map_identity)]
#![allow(clippy::needless_return)]
#![allow(clippy::nonminimal_bool)]
#![allow(clippy::partialeq_to_none)]
#![allow(clippy::print_literal)]
#![allow(clippy::ptr_arg)]
#![allow(clippy::redundant_static_lifetimes)] // https://github.com/adsharma/py2many/issues/266
#![allow(clippy::unnecessary_cast)]
#![allow(clippy::upper_case_acronyms)]
#![allow(clippy::useless_vec)]
#![allow(non_camel_case_types)]
#![allow(non_snake_case)]
#![allow(non_upper_case_globals)]
#![allow(unused_imports)]
#![allow(unused_mut)]
#![allow(unused_parens)]

pub type Year = i32;
pub type Month = i32;
pub type Day = i32;
pub type Hour = i32;
pub type Minute = i32;
pub type Second = i32;
pub type Microsecond = i32;
pub fn is_leap_year(year: Year) -> bool {
    return match ((year as i32) % 400) {
        0 => true,
        _ => match ((year as i32) % 100) {
            0 => false,
            _ => ((year as i32) % 4) == 0,
        },
    };
}

pub fn days_in_month(year: Year, month: Month) -> i32 {
    let leap_flag: i32 = if is_leap_year(year) { 1 } else { 0 };
    return match month {
        2 => match leap_flag {
            1 => 29,
            _ => 28,
        },
        4 => 30,
        6 => 30,
        9 => 30,
        11 => 30,
        _ => 31,
    };
}

pub fn is_valid_date(year: i32, month: i32, day: i32) -> bool {
    if year < 1 {
        return false;
    } else {
        if year > 9999 {
            return false;
        } else {
            if month < 1 {
                return false;
            } else {
                if month > 12 {
                    return false;
                } else {
                    if day < 1 {
                        return false;
                    } else {
                        let dim: i32 = days_in_month(year, month);
                        return day <= dim;
                    }
                }
            }
        }
    }
}

pub fn is_valid_time(hour: i32, minute: i32, second: i32, microsecond: i32) -> bool {
    if hour < 0 || hour > 23 {
        return false;
    }
    if minute < 0 || minute > 59 {
        return false;
    }
    if second < 0 || second > 59 {
        return false;
    }
    if microsecond < 0 || microsecond > 999999 {
        return false;
    }
    return true;
}

pub fn timedelta_norm_micros(microseconds: i32) -> i32 {
    let out: i32 = (microseconds % 1000000);
    return out;
}

pub fn timedelta_norm_seconds(seconds: i32, microseconds: i32) -> i32 {
    let total_sec: i32 = (seconds + (microseconds / 1000000));
    let out: i32 = (total_sec % 86400);
    return out;
}

pub fn timedelta_norm_days(days: i32, seconds: i32, microseconds: i32) -> i32 {
    let total_sec: i32 = (seconds + (microseconds / 1000000));
    return (days + (total_sec / 86400));
}

pub fn parse_iso_digit(code: i32) -> i32 {
    if code >= 48 && code <= 57 {
        return (code - 48);
    }
    return -1;
}

pub fn leap_year_2000() -> bool {
    return is_leap_year(2000) == true;
}

pub fn leap_year_1900() -> bool {
    return is_leap_year(1900) == false;
}

pub fn leap_year_2024() -> bool {
    return is_leap_year(2024) == true;
}

pub fn feb_2024_days() -> bool {
    return days_in_month(2024, 2) == 29;
}

pub fn feb_2023_days() -> bool {
    return days_in_month(2023, 2) == 28;
}

pub fn valid_date_2024_02_29() -> bool {
    return is_valid_date(2024, 2, 29) == true;
}

pub fn invalid_date_2023_02_29() -> bool {
    return is_valid_date(2023, 2, 29) == false;
}

pub fn norm_micros_example() -> bool {
    return timedelta_norm_micros(2123456) == 123456;
}

pub fn norm_seconds_example() -> bool {
    return timedelta_norm_seconds(90060, 1123456) == 3661;
}

pub fn norm_days_example() -> bool {
    return timedelta_norm_days(0, 90060, 1123456) == 1;
}
