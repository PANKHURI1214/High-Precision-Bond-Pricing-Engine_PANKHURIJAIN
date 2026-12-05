from datetime import date

import pytest

from bond_engine import Bond, risk_measures


def test_zero_coupon_duration_equals_maturity():
    b = Bond("Z", date(2025, 1, 1), date(2030, 1, 1), 0.0, 1, "ACT/ACT_ISDA")
    r = risk_measures(b, date(2025, 1, 1), 0.05)
    assert r["macaulay_duration"] == pytest.approx(5.0, abs=1e-9)
    assert r["modified_duration"] == pytest.approx(5.0 / 1.05, abs=1e-9)


def test_elasticity_definition(par_bond):
    r = risk_measures(par_bond, date(2025, 1, 15), 0.05)
    assert r["elasticity"] == pytest.approx(-r["modified_duration"] * 0.05)
    assert r["elasticity"] < 0
