from __future__ import annotations

import calendar as _stdcal
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable


def days_in_month(y: int, m: int) -> int:
    return _stdcal.monthrange(y, m)[1]


def is_month_end(d: date) -> bool:
    return d.day == days_in_month(d.year, d.month)


def add_months(d: date, n: int, anchor_day: int | None = None, eom: bool = False) -> date:
    total = d.year * 12 + (d.month - 1) + n
    y, m = divmod(total, 12)
    m += 1
    dim = days_in_month(y, m)
    if eom:
        return date(y, m, dim)
    return date(y, m, min(anchor_day if anchor_day is not None else d.day, dim))


@dataclass(frozen=True)
class Calendar:
    name: str = "NONE"
    holidays: frozenset = frozenset()
    weekends: bool = True

    @classmethod
    def from_dates(cls, name: str, dates: Iterable[date]) -> "Calendar":
        return cls(name=name, holidays=frozenset(dates))

    def is_business_day(self, d: date) -> bool:
        if self.weekends and d.weekday() >= 5:
            return False
        return d not in self.holidays

    def adjust(self, d: date, convention) -> date:
        c = getattr(convention, "value", convention)
        if c == "UNADJUSTED":
            return d
        if c == "FOLLOWING":
            return self._roll(d, 1)
        if c == "PRECEDING":
            return self._roll(d, -1)
        if c == "MODIFIED_FOLLOWING":
            r = self._roll(d, 1)
            return r if r.month == d.month else self._roll(d, -1)
        raise ValueError(f"unknown business day convention: {convention!r}")

    def _roll(self, d: date, step: int) -> date:
        while not self.is_business_day(d):
            d += timedelta(days=step)
        return d


NO_HOLIDAYS = Calendar("NONE", frozenset(), weekends=False)
