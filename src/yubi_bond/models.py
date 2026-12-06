from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum


class DayCount(str, Enum):
    ACT_ACT_ISDA = "ACT/ACT ISDA"
    ACT_360 = "ACT/360"
    ACT_365F = "ACT/365F"
    THIRTY_360_US = "30/360 US"


class Frequency(int, Enum):
    ANNUAL = 1
    SEMIANNUAL = 2
    QUARTERLY = 4
    MONTHLY = 12


@dataclass(frozen=True)
class Bond:
    issue_date: date
    maturity_date: date
    coupon_rate: Decimal
    frequency: Frequency
    day_count: DayCount
    face_value: Decimal

    def __post_init__(self) -> None:
        if self.issue_date >= self.maturity_date:
            raise ValueError("issue_date must be before maturity_date")
        if self.coupon_rate < 0:
            raise ValueError("coupon_rate must not be negative")
        if self.face_value <= 0:
            raise ValueError("face_value must be positive")
