# Bond Pricing Engine

Deterministic, offline, zero-dependency (standard library only) pricing engine for fixed-rate bonds.
Handles term-sheet conventions, day-count fractions, business-day adjustment, cash-flow schedules
(including short first stubs and end-of-month rules), yield/price conversion, curve pricing and
risk (Macaulay/modified duration, convexity, DV01, price elasticity).

No network access, no external APIs, no Docker required. `pyproject.toml` pins the build backend and
dev dependency; there are no runtime dependencies to pin.

## Architecture / execution flow

```
term sheet (Bond)
   -> schedule.build_periods      generate dates backward from maturity (EOM rule, stubs),
                                  apply business-day convention -> payment dates
   -> daycount.year_fraction      30/360, 30E/360, ACT/360, ACT/365F, ACT/ACT ISDA, ACT/ACT ICMA
   -> pricing.prepare             locate settlement period, remaining cash flows, accrued, w
   -> pricing.dirty_price_from_yield / price_from_curve
   -> yield_solver                price -> yield (safeguarded Newton + bisection)
   -> risk.risk_measures          durations, convexity, DV01, elasticity
   -> batch.price_batch           ordered, optionally multi-process
```

Source layout:

```
src/bond_engine/  models.py  daycount.py  business_calendar.py  schedule.py
                  pricing.py  yield_solver.py  risk.py  batch.py  cli.py
data/             bonds_sample.csv  curve_sample.csv  holidays.csv
tests/            unit/  edge_cases/  invariants/
```

## Run commands

```
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"            # or: pip install -r requirements-dev.txt  (tests only)

pytest -q

bond-engine price data/bonds_sample.csv --settle 2025-03-03 --holidays data/holidays.csv
bond-engine curve data/bonds_sample.csv data/curve_sample.csv --settle 2025-03-03 --holidays data/holidays.csv
bond-engine bench --n 20000 [--workers 4]
```

Without installing: `PYTHONPATH=src python -m bond_engine.cli price ...` (pytest needs no install; `pythonpath` is configured).

### Input format (`bonds_sample.csv`)
`bond_id,face,coupon,issue,maturity,frequency,day_count,bdc,calendar,ytm,clean_price`
Provide either `ytm` (decimal, e.g. 0.0432) or `clean_price` (per 100). Coupons are decimals.
Day counts: `30/360, 30E/360, ACT/360, ACT/365F, ACT/ACT_ISDA, ACT/ACT_ICMA`.
Business-day conventions: `UNADJUSTED, FOLLOWING, MODIFIED_FOLLOWING, PRECEDING`.

## Design decisions
- **Determinism:** pure functions, no randomness, no clocks; sums use `math.fsum`; batch output order is input order.
  Serial and multi-process results are asserted bit-identical.
- **Conventions:** yields are street-convention (periodic compounding at coupon frequency, fractional first period `w`).
  Accrual uses unadjusted dates; business-day adjustment affects payment dates (used for curve discounting).
- **Precision:** float64 with compensated summation; verified by analytic/closed-form tests and round trips to ~1e-11 in yield.
- **Price elasticity:** `(dP/P)/(dy/y) = -ModifiedDuration * y`, reported as `elasticity`.
- **Throughput:** schedule and settlement preparation are cached (`lru_cache`) so repricing under new yields is cheap.

## Benchmarks (raw output of `bond-engine bench`)
Python 3.13.5, Windows 11, 16 logical cores, 20k random bonds, price + accrued + all risk measures.

```
python=3.13.5 os=Windows-11-10.0.26300-SP0 cpus=16
bonds=20000 seed=7 settle=2025-01-15 maturity=1-30y frequency=1/2/4/12 day_counts=6 coupon=0-9% yield=0.5-12%
cold  p50=    281.1us p95=   1855.5us p99=   3738.7us max= 207656.7us throughput=     1,713 bonds/s
warm  p50=     74.9us p95=    483.1us p99=    695.1us max=   8401.5us throughput=     7,413 bonds/s
cache speedup (warm/cold) = 4.3x
price_batch workers=1: 6,751 bonds/s
```

Latencies are per bond in microseconds. Cold = schedule built; warm = schedule cached, new yields.