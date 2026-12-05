from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from functools import lru_cache

from .business_calendar import add_months, is_month_end
from .daycount import year_fraction
from .models import Bond


@dataclass(frozen=True)
class Period:
    start: date
    end: date
    ref_start: date
    ref_end: date
    pay_date: date
    coupon: float


@lru_cache(maxsize=65536)
def build_periods(bond: Bond) -> tuple[Period, ...]:
    step = 12 // bond.frequency
    eom = is_month_end(bond.maturity_date)
    anchor = bond.maturity_date.day

    grid = [bond.maturity_date]
    k = 1
    while True:
        d = add_months(bond.maturity_date, -k * step, anchor, eom)
        grid.append(d)
        if d <= bond.issue_date:
            break
        k += 1
    grid.reverse()

    periods = []
    for j in range(1, len(grid)):
        ref_start, end = grid[j - 1], grid[j]
        start = bond.issue_date if j == 1 else ref_start
        yf = year_fraction(bond.day_count, start, end, ref_start, end, bond.frequency)
        periods.append(Period(
            start=start, end=end, ref_start=ref_start, ref_end=end,
            pay_date=bond.calendar.adjust(end, bond.bdc),
            coupon=100.0 * bond.coupon * yf,
        ))
    return tuple(periods)


def cashflows(bond: Bond) -> list[tuple[date, float]]:
    ps = build_periods(bond)
    out = [(p.pay_date, p.coupon) for p in ps]
    d, c = out[-1]
    out[-1] = (d, c + bond.redemption)
    return out
