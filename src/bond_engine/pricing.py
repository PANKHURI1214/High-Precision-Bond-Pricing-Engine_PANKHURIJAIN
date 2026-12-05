from __future__ import annotations

import bisect
import math
from dataclasses import dataclass
from datetime import date
from functools import lru_cache

from .daycount import year_fraction
from .models import Bond
from .schedule import Period, build_periods


@dataclass(frozen=True)
class Prepared:
    freq: int
    w: float
    amounts: tuple[float, ...]
    accrued: float
    index: int


def _locate(periods: tuple[Period, ...], settle: date) -> int:
    if settle < periods[0].start:
        raise ValueError("settlement before issue date")
    if settle >= periods[-1].end:
        raise ValueError("settlement on/after maturity")
    for i, p in enumerate(periods):
        if p.start <= settle < p.end:
            return i
    raise AssertionError("unreachable")


@lru_cache(maxsize=65536)
def prepare(bond: Bond, settle: date) -> Prepared:
    ps = build_periods(bond)
    i = _locate(ps, settle)
    p = ps[i]
    dc, f = bond.day_count, bond.frequency
    w = (year_fraction(dc, settle, p.end, p.ref_start, p.ref_end, f)
         / year_fraction(dc, p.ref_start, p.ref_end, p.ref_start, p.ref_end, f))
    accrued = 100.0 * bond.coupon * year_fraction(dc, p.start, settle, p.ref_start, p.ref_end, f)
    amounts = [q.coupon for q in ps[i:]]
    amounts[-1] += bond.redemption
    return Prepared(f, w, tuple(amounts), accrued, i)


def dirty_price_from_yield(bond: Bond, settle: date, y: float) -> float:
    pr = prepare(bond, settle)
    base = 1.0 + y / pr.freq
    if base <= 0:
        raise ValueError("yield too negative")
    return math.fsum(cf / base ** (pr.w + k) for k, cf in enumerate(pr.amounts))


def accrued_interest(bond: Bond, settle: date) -> float:
    return prepare(bond, settle).accrued


def clean_price_from_yield(bond: Bond, settle: date, y: float) -> float:
    return dirty_price_from_yield(bond, settle, y) - accrued_interest(bond, settle)


class ZeroCurve:

    def __init__(self, tenors: list[float], rates: list[float]):
        if len(tenors) != len(rates) or not tenors:
            raise ValueError("tenors/rates must be non-empty and equal length")
        pairs = sorted(zip(tenors, rates))
        self.t = [a for a, _ in pairs]
        self.r = [b for _, b in pairs]

    def rate(self, t: float) -> float:
        if t <= self.t[0]:
            return self.r[0]
        if t >= self.t[-1]:
            return self.r[-1]
        i = bisect.bisect_right(self.t, t)
        t0, t1, r0, r1 = self.t[i - 1], self.t[i], self.r[i - 1], self.r[i]
        return r0 + (r1 - r0) * (t - t0) / (t1 - t0)

    def discount(self, t: float, spread: float = 0.0) -> float:
        return math.exp(-(self.rate(t) + spread) * t)


def price_from_curve(bond: Bond, settle: date, curve: ZeroCurve, spread: float = 0.0) -> dict:
    ps = build_periods(bond)
    i = _locate(ps, settle)
    pr = prepare(bond, settle)
    parts = []
    for k, p in enumerate(ps[i:]):
        t = max((p.pay_date - settle).days, 0) / 365.0
        parts.append(pr.amounts[k] * curve.discount(t, spread))
    dirty = math.fsum(parts)
    return {"dirty": dirty, "accrued": pr.accrued, "clean": dirty - pr.accrued}
