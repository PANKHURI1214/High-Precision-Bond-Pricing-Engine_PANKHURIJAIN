# Problem 1: High-Precision Bond Pricing Engine

**Candidate Name:** Pankhuri Jain

**Institution & Roll Identifier:** VIT Bhopal University | 23BAI10956

**GitHub Repository Link:** https://github.com/PANKHURI1214/High-Precision-Bond-Pricing-Engine_PANKHURIJAIN

**Target Commit Hash:** 89cf6275ea35246b4d3ce4fd0d6949689609b87f

## 1. Problem Definition
Price fixed-rate bonds deterministically and fast, honouring term-sheet conventions (day count, frequency, business-day rule, holidays, stubs), and report price sensitivity (duration, convexity, DV01, price elasticity). Everything runs offline; no external services.

## 2. Solution Approach with Use Case
Use case: an analyst loads a CSV of bonds with quoted yields or clean prices.
1. `bond-engine price bonds.csv --settle DATE` validates each term sheet.
2. A coupon schedule is generated and adjusted for holidays.
3. Clean price is converted to yield if needed; dirty and clean price, accrued interest and risk are computed.
4. Output is a CSV; `bond-engine curve` prices off a zero curve.

Trade-offs:
- **Standard library only, float64 + `math.fsum`** over `Decimal`: much faster, and error is far below quote precision (round trips agree to ~1e-11 in yield).
- **Own solver instead of SciPy:** no dependencies and fully deterministic.
- **Short first stub only:** covers common issues; long stubs left out for time.

## 3. User Interface Design
Command-line: `price`, `curve`, `bench`; CSV in, CSV out.

## 4. System Architecture & Technical Approach
Formulation (street convention), with f = coupon frequency, y = yield, w = fraction of the current period left, c_k = remaining cash flows:

- Dirty = Σ c_k / (1 + y/f)^(w+k)
- Clean = Dirty − Accrued
- Macaulay duration = Σ ((w+k)/f)·PV_k / P; modified = Macaulay/(1 + y/f)
- Elasticity = (dP/P)/(dy/y) = −ModDur·y

Curve pricing discounts each cash flow by exp(−(r(t)+s)·t) with t in ACT/365F, linear interpolation and flat extrapolation.

Design choices:
- **Frozen dataclasses** are hashable, so `lru_cache` memoises schedules and settlement preparation. Repricing at new yields skips date work.
- **Backward schedule generation** with an end-of-month rule.
- **Newton with a bisection bracket:** price is monotone decreasing in yield, so convergence is guaranteed.
- **ProcessPoolExecutor.map** parallelises batches while preserving input order.

## 5. Invariants, Concurrency & Edge Conditions
Guaranteed invariants (all tested):
- Price strictly decreases as yield rises.
- price→yield→price round trip within 1e-9.
- Dirty = clean + accrued; accrued ≥ 0.
- Par bond (coupon = yield) prices at 100 on a coupon date.
- Pull to par one day before maturity.
- DV01 and convexity match finite differences.
- Bit-identical repeat outputs; serial equals parallel.

Edge cases tested: leap-day issue, month-end maturities, weekend/holiday rolls, settlement on a coupon date, invalid settlement dates, negative yields, zero coupon, 100-year monthly bond, deep discounts, invalid term sheets. 41 tests; 300 seeded random bonds drive the invariants.

## 6. Empirical Benchmarks & Performance Metrics
Environment: Python 3.13.5, Windows 11, 16 logical cores. Data: 20,000 random bonds (seed 7), maturity 1-30 years, frequencies 1/2/4/12, six day counts, coupons 0-9%, yields 0.5-12%. Each call: price, accrued, five risk measures. Output of `bond-engine bench` (latency per bond in µs; cold = schedule built, warm = cached):

```
python=3.13.5 os=Windows-11-10.0.26300-SP0 cpus=16
bonds=20000 seed=7 settle=2025-01-15 maturity=1-30y frequency=1/2/4/12 day_counts=6 coupon=0-9% yield=0.5-12%
cold  p50=    281.1us p95=   1855.5us p99=   3738.7us max= 207656.7us throughput=     1,713 bonds/s
warm  p50=     74.9us p95=    483.1us p99=    695.1us max=   8401.5us throughput=     7,413 bonds/s
cache speedup (warm/cold) = 4.3x
price_batch workers=1: 6,751 bonds/s
```

- Accuracy tolerances enforced by tests: yield round trip 1e-9, DV01 within 1e-5 relative of finite differences.
- Precision/recall and Sharpe do not apply: deterministic calculation.
- Not measured: multi-core scaling, reference-library comparison.

## 7. Trade-Off Analysis & Scalability Limits
- **Memory vs speed:** the cache holds up to 65,536 entries; beyond that, hit rate falls.
- **Flexibility vs speed:** pure Python is easy to audit but slow on cold schedules.

At 10× scale (200k cold bonds), the bottleneck is Python date arithmetic and per-period object creation in `build_periods`, plus pickling overhead across processes. Remediation: vectorise with NumPy or Numba, or move the hot path to Rust, and shard bonds across workers.

## 8. AI Assistance Audit Log
Tool: Claude (Anthropic chat assistant) for design, code and test drafting. All code was run and tested locally.

Flawed output 1: the yield solver's lower bound was −f·0.999. For long monthly bonds the discount base underflowed, giving `ZeroDivisionError`. The seeded random invariant test exposed it. Fix: back the bound off toward zero until the price is representable in float64.

Flawed output 2: a par-pricing test used 30E/360 with monthly coupons and failed (99.9993). February periods give 28-day coupons under 30E/360, so the test assumption was wrong, not the engine. Fix: use ACT/ACT ICMA.
