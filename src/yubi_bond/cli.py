import json
import sys
from datetime import date
from decimal import Decimal, InvalidOperation
from enum import Enum
from pathlib import Path
from typing import Any

from .demand import estimate_demand
from .models import Bond, DayCount, Frequency
from .pricing import price_bond


def _date(value: str) -> date:
    return date.fromisoformat(value)


def _decimal(value: Any, field: str) -> Decimal:
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError) as error:
        raise ValueError(field + " must be a decimal number") from error
    if not result.is_finite():
        raise ValueError(field + " must be finite")
    return result


def _format(value: Decimal) -> str:
    return format(value, "f")


def calculate(request: dict[str, Any]) -> dict[str, Any]:
    bond_data = request["bond"]
    market_data = request["market"]
    try:
        frequency_value = _decimal(bond_data["frequency"], "frequency")
        day_count_value = bond_data["day_count"]
    except KeyError as error:
        raise ValueError("missing frequency/day_count") from error
    if frequency_value != frequency_value.to_integral_value():
        raise ValueError("frequency must be an integer")
    try:
        frequency = Frequency(int(frequency_value))
        day_count = DayCount(day_count_value)
    except ValueError as error:
        raise ValueError("unsupported frequency/day_count") from error

    bond = Bond(
        issue_date=_date(bond_data["issue_date"]),
        maturity_date=_date(bond_data["maturity_date"]),
        coupon_rate=_decimal(bond_data["coupon_rate"], "coupon_rate"),
        frequency=frequency,
        day_count=day_count,
        face_value=_decimal(bond_data["face_value"], "face_value"),
    )
    settlement_date = _date(market_data["settlement_date"])
    annual_yield = _decimal(market_data["yield"], "yield")
    result = price_bond(bond, settlement_date, annual_yield)
    output: dict[str, Any] = {
        "accrued_interest": _format(result.accrued_interest),
        "clean_price": _format(result.clean_price),
        "dirty_price": _format(result.dirty_price),
        "currency_units_per_bond": _format(bond.face_value),
        "yield": _format(annual_yield),
    }

    demand = request.get("demand")
    if demand is not None:
        quantity = estimate_demand(
            result.clean_price,
            _decimal(demand["reference_price"], "reference_price"),
            _decimal(demand["reference_quantity"], "reference_quantity"),
            _decimal(demand["elasticity"], "elasticity"),
        )
        output["estimated_demand_quantity"] = _format(quantity)
    return output


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("Usage: python run.py <request.json>", file=sys.stderr)
        return 2
    try:
        request = json.loads(Path(args[0]).read_text(encoding="utf-8"))
        print(json.dumps(calculate(request), indent=2))
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
        print("pricing error: " + str(error), file=sys.stderr)
        return 1
    return 0
