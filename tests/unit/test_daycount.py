from datetime import date

import pytest

from bond_engine.daycount import year_fraction


def test_30_360_bond_basis_month_end():
    assert year_fraction("30/360", date(2024, 1, 31), date(2024, 3, 31)) == 60 / 360


def test_30e_360():
    assert year_fraction("30E/360", date(2024, 2, 29), date(2024, 3, 31)) == 31 / 360


def test_act_360_and_365():
    d1, d2 = date(2024, 1, 1), date(2024, 7, 1)
    assert year_fraction("ACT/360", d1, d2) == 182 / 360
    assert year_fraction("ACT/365F", d1, d2) == 182 / 365


def test_act_act_isda_spans_leap_year():
    got = year_fraction("ACT/ACT_ISDA", date(2023, 7, 1), date(2024, 7, 1))
    assert got == pytest.approx(184 / 365 + 182 / 366, abs=1e-15)


def test_act_act_isda_full_year_is_one():
    assert year_fraction("ACT/ACT_ISDA", date(2024, 1, 1), date(2025, 1, 1)) == pytest.approx(1.0)


def test_act_act_icma_regular_half_year_is_half():
    r = (date(2025, 1, 15), date(2025, 7, 15))
    assert year_fraction("ACT/ACT_ICMA", *r, r[0], r[1], 2) == pytest.approx(0.5)


def test_act_act_icma_requires_reference_period():
    with pytest.raises(ValueError):
        year_fraction("ACT/ACT_ICMA", date(2025, 1, 1), date(2025, 2, 1))


def test_unknown_convention():
    with pytest.raises(ValueError):
        year_fraction("BOGUS", date(2025, 1, 1), date(2025, 2, 1))
