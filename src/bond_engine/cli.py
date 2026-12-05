from __future__ import annotations

import argparse
import csv
import os
import platform
import random
import sys
import time
from datetime import date

from .batch import price_batch, price_one
from .business_calendar import Calendar, NO_HOLIDAYS
from .models import Bond
from .pricing import ZeroCurve, prepare, price_from_curve
from .schedule import build_periods
from .yield_solver import yield_from_clean_price


def _d(s: str) -> date:
    return date.fromisoformat(s.strip())


def load_holidays(path: str | None) -> dict[str, Calendar]:
    cals: dict[str, set] = {}
    if path:
        with open(path, newline="") as fh:
            for row in csv.DictReader(fh):
                cals.setdefault(row["calendar"], set()).add(_d(row["date"]))
    return {k: Calendar.from_dates(k, v) for k, v in cals.items()}


def load_bonds(path: str, cals: dict[str, Calendar]):
    bonds, yields, prices = [], [], []
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            cal = cals.get(r.get("calendar", "NONE"), NO_HOLIDAYS)
            bonds.append(Bond(
                bond_id=r["bond_id"], issue_date=_d(r["issue"]), maturity_date=_d(r["maturity"]),
                coupon=float(r["coupon"]), frequency=int(r["frequency"]),
                day_count=r["day_count"], bdc=r.get("bdc") or "UNADJUSTED",
                calendar=cal, face=float(r.get("face") or 100)))
            yields.append(float(r["ytm"]) if r.get("ytm") else None)
            prices.append(float(r["clean_price"]) if r.get("clean_price") else None)
    return bonds, yields, prices


def cmd_price(a) -> int:
    settle = _d(a.settle)
    bonds, ys, ps = load_bonds(a.bonds, load_holidays(a.holidays))
    for i, b in enumerate(bonds):
        if ys[i] is None:
            if ps[i] is None:
                sys.exit(f"{b.bond_id}: need ytm or clean_price")
            ys[i] = yield_from_clean_price(b, settle, ps[i])
    rows = price_batch(bonds, settle, ys, workers=a.workers)
    cols = ["bond_id", "yield", "clean", "dirty", "accrued", "macaulay_duration",
            "modified_duration", "convexity", "dv01", "elasticity"]
    w = csv.writer(sys.stdout)
    w.writerow(cols)
    for r in rows:
        w.writerow([r[c] if c == "bond_id" else f"{r[c]:.10f}" for c in cols])
    return 0


def cmd_curve(a) -> int:
    settle = _d(a.settle)
    with open(a.curve, newline="") as fh:
        rows = list(csv.DictReader(fh))
    curve = ZeroCurve([float(r["tenor_years"]) for r in rows], [float(r["zero_rate"]) for r in rows])
    bonds, _, _ = load_bonds(a.bonds, load_holidays(a.holidays))
    w = csv.writer(sys.stdout)
    w.writerow(["bond_id", "clean", "dirty", "accrued"])
    for b in bonds:
        r = price_from_curve(b, settle, curve, a.spread)
        w.writerow([b.bond_id, f"{r['clean']:.10f}", f"{r['dirty']:.10f}", f"{r['accrued']:.10f}"])
    return 0


def _pct(sorted_us, q):
    return sorted_us[min(len(sorted_us) - 1, int(q * len(sorted_us)))]


def _latencies(bonds, settle, ys):
    out = []
    for b, y in zip(bonds, ys):
        t = time.perf_counter_ns()
        price_one((b, settle, y))
        out.append((time.perf_counter_ns() - t) / 1000.0)
    out.sort()
    return out


def cmd_bench(a) -> int:
    rng = random.Random(a.seed)
    settle = date(2025, 1, 15)
    dcs = ["30/360", "30E/360", "ACT/360", "ACT/365F", "ACT/ACT_ISDA", "ACT/ACT_ICMA"]
    bonds, ys = [], []
    for i in range(a.n):
        yrs = rng.randint(1, 30)
        bonds.append(Bond(f"B{i}", date(2020, rng.randint(1, 12), rng.randint(1, 28)),
                          date(2025 + yrs, rng.randint(1, 12), rng.randint(1, 28)),
                          rng.uniform(0, 0.09), rng.choice([1, 2, 4, 12]), rng.choice(dcs)))
        ys.append(rng.uniform(0.005, 0.12))
    build_periods.cache_clear()
    prepare.cache_clear()
    print(f"python={platform.python_version()} os={platform.platform()} cpus={os.cpu_count()} "
          f"machine={platform.machine()} processor={platform.processor() or 'n/a'}")
    print(f"bonds={a.n} seed={a.seed} settle={settle} maturity=1-30y frequency=1/2/4/12 "
          f"day_counts=6 coupon=0-9% yield=0.5-12%")
    results = {}
    for label in ("cold", "warm"):
        lat = _latencies(bonds, settle, ys)
        total = sum(lat) / 1e6
        results[label] = a.n / total
        print(f"{label:5s} p50={_pct(lat, 0.50):9.1f}us p95={_pct(lat, 0.95):9.1f}us "
              f"p99={_pct(lat, 0.99):9.1f}us max={lat[-1]:9.1f}us "
              f"throughput={a.n / total:10,.0f} bonds/s")
        ys = [y + 0.0005 for y in ys]
    print(f"cache speedup (warm/cold) = {results['warm'] / results['cold']:.1f}x")
    t = time.perf_counter()
    price_batch(bonds, settle, ys, workers=a.workers)
    dt = time.perf_counter() - t
    print(f"price_batch workers={a.workers}: {a.n / dt:,.0f} bonds/s")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="bond-engine")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("price", help="price bonds from ytm or clean_price columns")
    s.add_argument("bonds"); s.add_argument("--settle", required=True)
    s.add_argument("--holidays"); s.add_argument("--workers", type=int, default=1)
    s.set_defaults(fn=cmd_price)
    c = sub.add_parser("curve", help="price bonds off a zero curve")
    c.add_argument("bonds"); c.add_argument("curve"); c.add_argument("--settle", required=True)
    c.add_argument("--spread", type=float, default=0.0); c.add_argument("--holidays")
    c.set_defaults(fn=cmd_curve)
    b = sub.add_parser("bench", help="throughput benchmark on random bonds")
    b.add_argument("--n", type=int, default=20000); b.add_argument("--workers", type=int, default=1)
    b.add_argument("--seed", type=int, default=7)
    b.set_defaults(fn=cmd_bench)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
