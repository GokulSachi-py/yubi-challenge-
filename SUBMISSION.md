# Submission Header: Problem 1 – High-Precision Bond Pricing Engine

Candidate Name: Gokul S 
Institution & Roll Identifier: Anna University 2023103621
GitHub Repository Link: https://github.com/GokulSachi-py/yubi-challenge-  
Target Commit Hash: 74a8e938f7b5ad67cbcc52d05a44c0c8165a6f94

## 1. Problem Definition

Build a deterministic engine that converts fixed-rate bond terms and a market yield into accrued interest and clean/dirty prices, while making convention choices explicit and supporting a price-elasticity demand estimate.

## 2. Solution Approach with usecase

The user supplies bond terms, settlement date, yield, and optional demand parameters in JSON. The engine validates them, generates coupon periods, calculates cash flows and accrued interest, discounts future cash flows, and returns a JSON result. Decimal arithmetic is favored for financial values; the trade-off is lower raw throughput than vectorized floating-point code.

## 3. User Interface Design

The initial interface is a command-line JSON request/response. It is scriptable and has no network or UI dependency.

## 4. System Architecture & Technical Approach

For periodic yield `y` and frequency `m`, each future cash flow `CF_i` is discounted as `CF_i / (1 + y/m)^(k_i + w)`, where `k_i` is the number of coupon intervals after the next coupon and `w` is the elapsed fraction of that next coupon period. Dirty price is the sum of discounted cash flows; clean price is dirty price less accrued interest. Yield inversion uses bracketed bisection. The demand model is `Q(P)=Q0*(P/P0)^epsilon`.

The implementation supports annual, semiannual, quarterly, or monthly coupons; ACT/ACT ISDA, ACT/360, ACT/365F, and 30/360 US; backward-generated schedules; month-end preservation; and an initial stub. Decimal operations and explicit validation avoid implicit convention changes. See README for exclusions.

## 5. Invariants, Concurrency & Edge Conditions

Future cash flows only are discounted; accrued interest is excluded from clean price and included in dirty price. Yield must exceed `-frequency`; demand prices/reference prices must be positive; malformed or unsupported conventions are rejected. Tests cover leap-year day counts, month ends, stubs, settlement on coupon dates, price/yield round trips, and invalid inputs. This CLI is single-process and has no shared mutable pricing state.

## 6. Empirical Benchmarks & Performance Metrics

Local single-thread microbenchmark: Python 3.13.5, Intel Core i7-14650HX, Windows; 100 warm-up requests then 2,000 timed calculations of the included sample (pricing plus demand), using `perf_counter_ns`. Observed p50 0.286 ms, p95 0.468 ms, p99 0.625 ms, mean-derived throughput 3,195 requests/s. This is one local run, not a production or multi-machine benchmark.

## 7. Trade-Off Analysis & Scalability Limits

Decimal precision and explicit schedule generation prioritize auditability over maximum throughput. At 10x throughput, per-request date generation and Decimal exponentiation are expected bottlenecks; profile first, then cache immutable schedules by normalized terms and process independent requests in bounded batches. Cache keys must include every schedule-affecting convention.

## 8. AI Assistance Audit Log

Tools used: Copilot SDK in VS Code; Python 3.13.5 and `unittest` for local validation. An AI-generated first implementation used the growth factor `(1+y/m)^t` instead of its reciprocal for discounting. The price/yield round-trip test failed to bracket the original yield, and sample pricing was above face despite a yield below the coupon. Reversing the logarithm sign in the Decimal discount factor corrected the direction; the round-trip, monotonicity, and par-price tests now pass.
