from dataclasses import dataclass
from datetime import date
from decimal import Decimal, localcontext

from .dates import coupon_periods, year_fraction
from .models import Bond


@dataclass(frozen=True)
class BondPrice:
    accrued_interest: Decimal
    clean_price: Decimal
    dirty_price: Decimal


def _validate_settlement(bond: Bond, settlement_date: date) -> None:
    if settlement_date < bond.issue_date or settlement_date >= bond.maturity_date:
        raise ValueError("settlement_date must be on/after issue and before maturity")


def _discount_factor(period_yield: Decimal, exponent: Decimal) -> Decimal:
    with localcontext() as context:
        context.prec = 34
        return (-period_yield.ln() * exponent).exp()


def price_bond(bond: Bond, settlement_date: date, annual_yield: Decimal) -> BondPrice:
    _validate_settlement(bond, settlement_date)
    frequency = Decimal(bond.frequency.value)
    if annual_yield <= -frequency:
        raise ValueError("yield must be greater than negative coupon frequency")

    periods = coupon_periods(bond.issue_date, bond.maturity_date, bond.frequency)
    future_periods = [(start, end) for start, end in periods if end > settlement_date]
    if not future_periods:
        raise ValueError("no future cash flows after settlement")

    period_yield = Decimal(1) + annual_yield / frequency
    next_start, next_coupon = future_periods[0]
    full_period = year_fraction(next_start, next_coupon, bond.day_count)
    remaining_period = year_fraction(settlement_date, next_coupon, bond.day_count)
    fraction_to_coupon = remaining_period / full_period

    coupon_amounts = [
        bond.face_value * bond.coupon_rate * year_fraction(start, end, bond.day_count)
        for start, end in periods
    ]
    accrued = Decimal(0)
    for (start, end), coupon in zip(periods, coupon_amounts):
        if start <= settlement_date < end:
            accrued = bond.face_value * bond.coupon_rate * year_fraction(
                start, settlement_date, bond.day_count
            )
            break

    dirty = Decimal(0)
    first_future_index = next(
        index for index, (_, payment_date) in enumerate(periods) if payment_date > settlement_date
    )
    for index, ((_, payment_date), coupon) in enumerate(zip(periods, coupon_amounts)):
        if payment_date <= settlement_date:
            continue
        steps_after_next_coupon = index - first_future_index
        exponent = fraction_to_coupon + Decimal(steps_after_next_coupon)
        cash_flow = coupon + (bond.face_value if payment_date == bond.maturity_date else Decimal(0))
        dirty += cash_flow * _discount_factor(period_yield, exponent)

    return BondPrice(accrued, dirty - accrued, dirty)


def yield_to_maturity(
    bond: Bond,
    settlement_date: date,
    clean_price: Decimal,
    tolerance: Decimal = Decimal("1e-24"),
) -> Decimal:
    if clean_price <= 0:
        raise ValueError("clean_price must be positive")
    if tolerance <= 0:
        raise ValueError("tolerance must be positive")
    accrued = price_bond(bond, settlement_date, Decimal(0)).accrued_interest
    target_dirty = clean_price + accrued
    frequency = Decimal(bond.frequency.value)
    low = -frequency + Decimal("1e-18")
    high = Decimal("0.1")

    while price_bond(bond, settlement_date, high).dirty_price > target_dirty:
        high = high * 2 + Decimal("0.1")
        if high > Decimal("1e6"):
            raise ValueError("unable to bracket yield for requested price")

    for _ in range(256):
        middle = (low + high) / 2
        price = price_bond(bond, settlement_date, middle).dirty_price
        if abs(price - target_dirty) <= tolerance:
            return middle
        if price > target_dirty:
            low = middle
        else:
            high = middle
    return (low + high) / 2
