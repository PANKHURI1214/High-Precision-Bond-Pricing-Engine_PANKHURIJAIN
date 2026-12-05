from __future__ import annotations

import calendar as _stdcal
from datetime import date

SUPPORTED = ("30/360", "30E/360", "ACT/360", "ACT/365F", "ACT/ACT_ISDA", "ACT/ACT_ICMA")


def days_between(d1: date, d2: date) -> int:
    return (d2 - d1).days


def days_30_360_bond(d1: date, d2: date) -> int:
    dd1, dd2 = d1.day, d2.day
    if dd1 == 31:
        dd1 = 30
    if dd2 == 31 and dd1 == 30:
        dd2 = 30
    return 360 * (d2.year - d1.year) + 30 * (d2.month - d1.month) + (dd2 - dd1)


def days_30e_360(d1: date, d2: date) -> int:
    dd1, dd2 = min(d1.day, 30), min(d2.day, 30)
    return 360 * (d2.year - d1.year) + 30 * (d2.month - d1.month) + (dd2 - dd1)


def _act_act_isda(d1: date, d2: date) -> float:
    if d2 < d1:
        return -_act_act_isda(d2, d1)
    if d1 == d2:
        return 0.0
    total = 0.0
    y = d1.year
    while y <= d2.year:
        start = max(d1, date(y, 1, 1))
        end = min(d2, date(y + 1, 1, 1))
        if end > start:
            total += (end - start).days / (366 if _stdcal.isleap(y) else 365)
        y += 1
    return total


def year_fraction(convention: str, d1: date, d2: date, ref_start: date | None = None,
                  ref_end: date | None = None, freq: int | None = None) -> float:
    c = getattr(convention, "value", convention)
    if c == "30/360":
        return days_30_360_bond(d1, d2) / 360.0
    if c == "30E/360":
        return days_30e_360(d1, d2) / 360.0
    if c == "ACT/360":
        return (d2 - d1).days / 360.0
    if c == "ACT/365F":
        return (d2 - d1).days / 365.0
    if c == "ACT/ACT_ISDA":
        return _act_act_isda(d1, d2)
    if c == "ACT/ACT_ICMA":
        if ref_start is None or ref_end is None or not freq:
            raise ValueError("ACT/ACT_ICMA needs ref_start, ref_end and freq")
        return (d2 - d1).days / (freq * (ref_end - ref_start).days)
    raise ValueError(f"unknown day count: {convention!r}")
