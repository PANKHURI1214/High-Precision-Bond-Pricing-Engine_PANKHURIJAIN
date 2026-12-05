from datetime import date

import pytest

from bond_engine import (Bond, Calendar, accrued_interest, clean_price_from_yield,
                         dirty_price_from_yield, yield_from_clean_price)
from bond_engine.schedule import build_periods


def test_leap_day_issue_and_eom_maturity():
    b = Bond("L", date(2024, 2, 29), date(2026, 2, 28), 0.04, 2, "ACT/ACT_ISDA")
    ends = [p.end for p in build_periods(b)]
    assert ends == [date(2024, 8, 31), date(2025, 2, 28), date(2025, 8, 31), date(2026, 2, 28)]


def test_following_rolls_holiday():
    cal = Calendar.from_dates("US", [date(2025, 7, 4)])
    assert cal.adjust(date(2025, 7, 4), "FOLLOWING") == date(2025, 7, 7)


def test_modified_following_does_not_cross_month():
    cal = Calendar("US")
    assert cal.adjust(date(2025, 5, 31), "MODIFIED_FOLLOWING") == date(2025, 5, 30)
    assert cal.adjust(date(2025, 5, 31), "FOLLOWING") == date(2025, 6, 2)
    assert cal.adjust(date(2025, 3, 29), "PRECEDING") == date(2025, 3, 28)


def test_settlement_on_coupon_date_has_zero_accrued(par_bond):
    assert accrued_interest(par_bond, date(2025, 7, 15)) == 0.0
    assert clean_price_from_yield(par_bond, date(2025, 7, 15), 0.05) == pytest.approx(100.0, abs=1e-9)


def test_settlement_bounds(par_bond):
    with pytest.raises(ValueError):
        accrued_interest(par_bond, date(2024, 12, 31))
    with pytest.raises(ValueError):
        accrued_interest(par_bond, date(2030, 1, 15))


def test_negative_yield_roundtrip(par_bond):
    s = date(2025, 4, 1)
    p = clean_price_from_yield(par_bond, s, -0.01)
    assert p > 100
    assert yield_from_clean_price(par_bond, s, p) == pytest.approx(-0.01, abs=1e-10)


def test_very_long_monthly_bond():
    b = Bond("LONG", date(2025, 1, 1), date(2125, 1, 1), 0.04, 12, "30/360")
    assert len(build_periods(b)) == 1200
    assert dirty_price_from_yield(b, date(2025, 1, 1), 0.04) == pytest.approx(100.0, abs=1e-6)


def test_extreme_prices_solve():
    b = Bond("D", date(2025, 1, 1), date(2030, 1, 1), 0.05, 2)
    s = date(2025, 1, 1)
    assert yield_from_clean_price(b, s, 40.0) > 0.2
    with pytest.raises(ValueError):
        yield_from_clean_price(b, s, -5.0)


def test_invalid_term_sheets():
    with pytest.raises(ValueError):
        Bond("bad", date(2030, 1, 1), date(2025, 1, 1), 0.05)
    with pytest.raises(ValueError):
        Bond("bad", date(2025, 1, 1), date(2030, 1, 1), 0.05, frequency=5)
    with pytest.raises(ValueError):
        Bond("bad", date(2025, 1, 1), date(2030, 1, 1), -0.01)
