import calendar
from datetime import date
from decimal import Decimal

from .models import DayCount, Frequency


def is_month_end(value: date) -> bool:
    return value.day == calendar.monthrange(value.year, value.month)[1]


def add_months(value: date, months: int, preserve_month_end: bool) -> date:
    month_index = value.year * 12 + value.month - 1 + months
    year, month_zero_based = divmod(month_index, 12)
    month = month_zero_based + 1
    last_day = calendar.monthrange(year, month)[1]
    day = last_day if preserve_month_end and is_month_end(value) else min(value.day, last_day)
    return date(year, month, day)


def coupon_dates(issue_date: date, maturity_date: date, frequency: Frequency) -> list[date]:
    months_per_period = 12 // frequency.value
    preserve_month_end = is_month_end(maturity_date)
    dates = [maturity_date]
    cursor = maturity_date
    while True:
        previous = add_months(cursor, -months_per_period, preserve_month_end)
        if previous <= issue_date:
            break
        dates.append(previous)
        cursor = previous
    dates.append(issue_date)
    return list(reversed(dates))


def year_fraction(start: date, end: date, convention: DayCount) -> Decimal:
    if end < start:
        return -year_fraction(end, start, convention)
    if end == start:
        return Decimal(0)

    days = (end - start).days
    if convention == DayCount.ACT_360:
        return Decimal(days) / Decimal(360)
    if convention == DayCount.ACT_365F:
        return Decimal(days) / Decimal(365)
    if convention == DayCount.ACT_ACT_ISDA:
        total = Decimal(0)
        cursor = start
        while cursor < end:
            next_year = date(cursor.year + 1, 1, 1)
            segment_end = min(end, next_year)
            denominator = 366 if calendar.isleap(cursor.year) else 365
            total += Decimal((segment_end - cursor).days) / Decimal(denominator)
            cursor = segment_end
        return total
    if convention == DayCount.THIRTY_360_US:
        start_last_feb = start.month == 2 and is_month_end(start)
        end_last_feb = end.month == 2 and is_month_end(end)
        day_start = 30 if start_last_feb or start.day == 31 else start.day
        day_end = end.day
        if end_last_feb and start_last_feb:
            day_end = 30
        elif day_end == 31 and day_start >= 30:
            day_end = 30
        numerator = (
            360 * (end.year - start.year)
            + 30 * (end.month - start.month)
            + day_end
            - day_start
        )
        return Decimal(numerator) / Decimal(360)
    raise ValueError("unsupported day-count convention")


def coupon_periods(issue_date: date, maturity_date: date, frequency: Frequency) -> list[tuple[date, date]]:
    dates = coupon_dates(issue_date, maturity_date, frequency)
    return list(zip(dates, dates[1:]))
