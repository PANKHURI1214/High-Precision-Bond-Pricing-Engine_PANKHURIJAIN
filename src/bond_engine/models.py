from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum

from .business_calendar import Calendar, NO_HOLIDAYS
from .daycount import SUPPORTED


class DayCount(str, Enum):
    D30_360 = "30/360"
    D30E_360 = "30E/360"
    ACT_360 = "ACT/360"
    ACT_365F = "ACT/365F"
    ACT_ACT_ISDA = "ACT/ACT_ISDA"
    ACT_ACT_ICMA = "ACT/ACT_ICMA"


class BusinessDayConvention(str, Enum):
    UNADJUSTED = "UNADJUSTED"
    FOLLOWING = "FOLLOWING"
    MODIFIED_FOLLOWING = "MODIFIED_FOLLOWING"
    PRECEDING = "PRECEDING"


VALID_FREQ = (1, 2, 3, 4, 6, 12)


@dataclass(frozen=True)
class Bond:
    bond_id: str
    issue_date: date
    maturity_date: date
    coupon: float
    frequency: int = 2
    day_count: DayCount = DayCount.ACT_ACT_ICMA
    bdc: BusinessDayConvention = BusinessDayConvention.UNADJUSTED
    calendar: Calendar = field(default=NO_HOLIDAYS)
    face: float = 100.0
    redemption: float = 100.0

    def __post_init__(self):
        object.__setattr__(self, "day_count", DayCount(self.day_count))
        object.__setattr__(self, "bdc", BusinessDayConvention(self.bdc))
        if self.day_count.value not in SUPPORTED:
            raise ValueError(f"unsupported day count {self.day_count}")
        if self.frequency not in VALID_FREQ:
            raise ValueError(f"frequency must be one of {VALID_FREQ}")
        if self.maturity_date <= self.issue_date:
            raise ValueError("maturity must be after issue")
        if self.coupon < 0:
            raise ValueError("coupon must be >= 0")
        if self.face <= 0 or self.redemption <= 0:
            raise ValueError("face and redemption must be positive")
