import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from yubi_bond.dates import coupon_dates, year_fraction
from yubi_bond.demand import estimate_demand
from yubi_bond.cli import calculate
from yubi_bond.models import Bond, DayCount, Frequency
from yubi_bond.pricing import price_bond, yield_to_maturity


class DayCountTests(unittest.TestCase):
    def test_act_act_isda_splits_leap_year_boundary(self):
        actual = year_fraction(date(2019, 7, 1), date(2020, 7, 1), DayCount.ACT_ACT_ISDA)
        expected = Decimal(184) / Decimal(365) + Decimal(182) / Decimal(366)
        self.assertEqual(actual, expected)

    def test_act_360_and_act_365f(self):
        start, end = date(2024, 1, 1), date(2024, 2, 1)
        self.assertEqual(year_fraction(start, end, DayCount.ACT_360), Decimal(31) / 360)
        self.assertEqual(year_fraction(start, end, DayCount.ACT_365F), Decimal(31) / 365)

    def test_us_30_360_february_end(self):
        actual = year_fraction(date(2024, 2, 29), date(2024, 3, 31), DayCount.THIRTY_360_US)
        self.assertEqual(actual, Decimal(30) / 360)


class PricingTests(unittest.TestCase):
    def setUp(self):
        self.bond = Bond(
            issue_date=date(2023, 1, 15),
            maturity_date=date(2028, 1, 15),
            coupon_rate=Decimal("0.05"),
            frequency=Frequency.SEMIANNUAL,
            day_count=DayCount.ACT_ACT_ISDA,
            face_value=Decimal("1000"),
        )

    def test_coupon_dates_include_issue_and_maturity(self):
        self.assertEqual(
            coupon_dates(date(2023, 1, 15), date(2024, 1, 15), Frequency.SEMIANNUAL),
            [date(2023, 1, 15), date(2023, 7, 15), date(2024, 1, 15)],
        )

    def test_end_of_month_and_initial_stub(self):
        self.assertEqual(
            coupon_dates(date(2024, 1, 10), date(2025, 2, 28), Frequency.SEMIANNUAL),
            [
                date(2024, 1, 10),
                date(2024, 2, 29),
                date(2024, 8, 31),
                date(2025, 2, 28),
            ],
        )

    def test_clean_dirty_reconciliation_and_yield_round_trip(self):
        settlement = date(2024, 4, 15)
        original_yield = Decimal("0.0475")
        result = price_bond(self.bond, settlement, original_yield)
        self.assertEqual(result.dirty_price, result.clean_price + result.accrued_interest)
        recovered = yield_to_maturity(self.bond, settlement, result.clean_price)
        self.assertAlmostEqual(float(recovered), float(original_yield), places=12)

    def test_settlement_on_coupon_date_has_no_accrued_interest(self):
        result = price_bond(self.bond, date(2024, 7, 15), Decimal("0.04"))
        self.assertEqual(result.accrued_interest, Decimal(0))

    def test_par_bond_prices_at_par_on_coupon_date(self):
        bond = Bond(
            issue_date=date(2023, 1, 15),
            maturity_date=date(2028, 1, 15),
            coupon_rate=Decimal("0.05"),
            frequency=Frequency.SEMIANNUAL,
            day_count=DayCount.THIRTY_360_US,
            face_value=Decimal("1000"),
        )
        result = price_bond(bond, date(2024, 1, 15), Decimal("0.05"))
        self.assertEqual(result.clean_price, Decimal("1000"))
        self.assertEqual(result.dirty_price, Decimal("1000"))

    def test_price_decreases_as_yield_increases(self):
        low_yield = price_bond(self.bond, date(2024, 4, 15), Decimal("0.03"))
        high_yield = price_bond(self.bond, date(2024, 4, 15), Decimal("0.06"))
        self.assertGreater(low_yield.dirty_price, high_yield.dirty_price)

    def test_rejects_yield_at_compounding_boundary(self):
        with self.assertRaises(ValueError):
            price_bond(self.bond, date(2024, 1, 15), Decimal("-2"))

    def test_rejects_settlement_at_maturity(self):
        with self.assertRaises(ValueError):
            price_bond(self.bond, self.bond.maturity_date, Decimal("0.04"))


class DemandTests(unittest.TestCase):
    def test_reference_point_and_elasticity_direction(self):
        reference_quantity = Decimal("1000")
        self.assertEqual(
            estimate_demand(Decimal("100"), Decimal("100"), reference_quantity, Decimal("-2")),
            reference_quantity,
        )
        self.assertLess(
            estimate_demand(Decimal("110"), Decimal("100"), reference_quantity, Decimal("-2")),
            reference_quantity,
        )

    def test_rejects_nonpositive_price(self):
        with self.assertRaises(ValueError):
            estimate_demand(Decimal("0"), Decimal("100"), Decimal("10"), Decimal("-1"))


class InputValidationTests(unittest.TestCase):
    def test_fractional_coupon_frequency_is_rejected(self):
        request = {
            "bond": {
                "issue_date": "2023-01-15",
                "maturity_date": "2028-01-15",
                "coupon_rate": "0.05",
                "frequency": 2.5,
                "day_count": "ACT/ACT ISDA",
                "face_value": "1000",
            },
            "market": {"settlement_date": "2025-01-15", "yield": "0.045"},
        }
        with self.assertRaisesRegex(ValueError, "frequency must be an integer"):
            calculate(request)


if __name__ == "__main__":
    unittest.main()
