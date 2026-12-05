from datetime import date

import pytest

from bond_engine import (Bond, ZeroCurve, accrued_interest, clean_price_from_yield,
                         dirty_price_from_yield, price_from_curve, yield_from_clean_price)


def test_par_bond_prices_at_par(par_bond):
    assert clean_price_from_yield(par_bond, date(2025, 1, 15), 0.05) == pytest.approx(100.0, abs=1e-9)


def test_textbook_two_year_semiannual():
    b = Bond("T", date(2025, 1, 15), date(2027, 1, 15), 0.06, 2)
    y = 0.05
    expected = sum(3 / (1 + y / 2) ** k for k in range(1, 4)) + 103 / (1 + y / 2) ** 4
    assert clean_price_from_yield(b, date(2025, 1, 15), y) == pytest.approx(expected, abs=1e-10)


def test_zero_coupon_closed_form():
    b = Bond("Z", date(2025, 1, 1), date(2026, 1, 1), 0.0, 1)
    assert dirty_price_from_yield(b, date(2025, 1, 1), 0.04) == pytest.approx(100 / 1.04, abs=1e-12)


def test_accrued_mid_period_icma(par_bond):
    got = accrued_interest(par_bond, date(2025, 2, 14))
    assert got == pytest.approx(2.5 * 30 / 181, abs=1e-12)


def test_accrued_30_360():
    b = Bond("C", date(2025, 1, 31), date(2030, 1, 31), 0.06, 2, "30/360")
    assert accrued_interest(b, date(2025, 3, 31)) == pytest.approx(100 * 0.06 * 60 / 360)


def test_yield_roundtrip_from_clean(par_bond):
    s = date(2026, 3, 3)
    p = clean_price_from_yield(par_bond, s, 0.0437)
    assert yield_from_clean_price(par_bond, s, p) == pytest.approx(0.0437, abs=1e-11)


def test_flat_curve_matches_continuous_discounting():
    b = Bond("Z", date(2025, 1, 1), date(2027, 1, 1), 0.0, 1)
    flat = ZeroCurve([1.0], [0.03])
    r = price_from_curve(b, date(2025, 1, 1), flat)
    import math
    assert r["clean"] == pytest.approx(100 * math.exp(-0.03 * 730 / 365), abs=1e-10)


def test_curve_spread_lowers_price(par_bond):
    c = ZeroCurve([1, 10], [0.04, 0.05])
    s = date(2025, 3, 1)
    assert price_from_curve(par_bond, s, c, 0.01)["dirty"] < price_from_curve(par_bond, s, c)["dirty"]
