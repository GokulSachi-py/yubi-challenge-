# Yubi Bond Pricing Engine

A deterministic, dependency-free fixed-rate bond pricing engine for Problem 1.
It generates coupon schedules, calculates accrued interest under explicit
day-count conventions, prices clean and dirty cash flows from a periodic yield,
solves yield to maturity, and evaluates a constant-elasticity demand curve.

## Repository layout

```text
yubi-challenge-/
├── README.md
├── SUBMISSION.md
├── Dockerfile
├── src/
│   ├── run.py
│   └── yubi_bond/
└── tests/
    ├── sample.json
    └── test_engine.py
```

## Run

Requires Python 3.11 or later. From the repository root, run:

```powershell
python src\run.py tests\sample.json
```

The command reads one JSON request and writes the result as JSON. No package
installation or network access is required.

Run the automated tests with:

```powershell
python -m unittest discover -s tests -v
```

## Request format

See [tests/sample.json](tests/sample.json). Rates are decimal fractions (for
example, `0.05` means 5%). The supplied yield is a nominal annual yield
compounded at the bond's coupon frequency. Prices are per 100 face value by
default; the sample explicitly uses 1000 face value.

Supported frequencies are annual, semiannual, quarterly, and monthly.
Supported day counts are `ACT/ACT ISDA`, `ACT/360`, `ACT/365F`, and `30/360 US`.
Schedules are generated backward from maturity, with end-of-month preservation
when maturity is month-end and a first stub ending at the first generated
coupon date when the issue date is off-cycle.

This version intentionally does not model holiday calendars/business-day
adjustments, floating-rate resets, calls/puts, amortization, inflation linkage,
tax, or settlement/currency-market rules. Those require additional term-sheet
inputs and should not be inferred by the engine.

## Execution flow

1. Validate the JSON bond terms, settlement date, market yield, and optional
   demand parameters.
2. Generate coupon periods from issue through maturity and calculate each
   coupon using the selected day-count convention.
3. Discount future coupon and principal cash flows using periodic compounding.
4. Report accrued interest, clean price, dirty price, and (if requested) the
   constant-elasticity demand estimate.

Inputs are validated rather than silently defaulted. Decimal arithmetic is
used for monetary/rate calculations; ISO dates are used for schedule boundaries.

## Engineering notes

The core implementation is in `src/yubi_bond/`. Tests include known day-count
results, coupon schedule/stub behavior, clean/dirty reconciliation, yield-price
round trips, invalid-input rejection, and demand-curve behavior. The engine is
single-request and in-process; batch parallelism and external market-data
connectors are intentionally outside this first implementation.
