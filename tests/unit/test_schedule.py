from datetime import date

from bond_engine import Bond
from bond_engine.business_calendar import is_month_end
from bond_engine.schedule import build_periods, cashflows


def test_regular_schedule_count_and_dates():
    b = Bond("X", date(2025, 1, 15), date(2030, 1, 15), 0.05, 2)
    ps = build_periods(b)
    assert len(ps) == 10
    assert ps[0].start == date(2025, 1, 15) and ps[0].end == date(2025, 7, 15)
    assert ps[-1].end == date(2030, 1, 15)


def test_short_first_stub_and_eom_rule():
    b = Bond("S", date(2025, 1, 10), date(2032, 7, 31), 0.05, 2, "30E/360")
    ps = build_periods(b)
    assert ps[0].start == date(2025, 1, 10)
    assert ps[0].end == date(2025, 1, 31)
    assert ps[0].ref_start == date(2024, 7, 31)
    assert ps[1].end == date(2025, 7, 31)
    assert all(is_month_end(p.end) for p in ps)


def test_coupon_amounts_regular_icma():
    b = Bond("X", date(2025, 1, 15), date(2027, 1, 15), 0.06, 2)
    cfs = cashflows(b)
    assert [round(c, 10) for _, c in cfs[:-1]] == [3.0, 3.0, 3.0]
    assert cfs[-1][1] == 103.0


def test_stub_coupon_is_prorated():
    b = Bond("S", date(2025, 1, 10), date(2032, 7, 31), 0.05, 2, "ACT/ACT_ICMA")
    first = build_periods(b)[0].coupon
    assert first == 100 * 0.05 * (21 / (2 * 184))


def test_zero_coupon_has_only_redemption():
    b = Bond("Z", date(2025, 1, 1), date(2028, 1, 1), 0.0, 1)
    assert [c for _, c in cashflows(b)] == [0.0, 0.0, 100.0]
