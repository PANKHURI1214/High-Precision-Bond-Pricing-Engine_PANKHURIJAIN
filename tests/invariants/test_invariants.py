import random
from datetime import date, timedelta

import pytest

from bond_engine import (Bond, accrued_interest, clean_price_from_yield,
                         dirty_price_from_yield, risk_measures, yield_from_clean_price)
from bond_engine.batch import price_batch

DCS = ["30/360", "30E/360", "ACT/360", "ACT/365F", "ACT/ACT_ISDA", "ACT/ACT_ICMA"]


def random_cases(n=300, seed=2024):
    rng = random.Random(seed)
    for i in range(n):
        issue = date(2015, 1, 1) + timedelta(days=rng.randint(0, 3000))
        mat = issue + timedelta(days=rng.randint(400, 365 * 30))
        b = Bond(f"R{i}", issue, mat, rng.uniform(0, 0.10), rng.choice([1, 2, 4, 12]), rng.choice(DCS))
        settle = issue + timedelta(days=rng.randint(0, (mat - issue).days - 2))
        yield b, settle, rng.uniform(-0.005, 0.15)


CASES = list(random_cases())


def test_price_yield_roundtrip():
    for b, s, y in CASES:
        p = clean_price_from_yield(b, s, y)
        assert yield_from_clean_price(b, s, p) == pytest.approx(y, abs=1e-9), b


def test_price_decreasing_in_yield():
    for b, s, y in CASES:
        assert dirty_price_from_yield(b, s, y + 0.001) < dirty_price_from_yield(b, s, y)


def test_dirty_equals_clean_plus_accrued_and_accrued_bounds():
    for b, s, y in CASES:
        d, c, a = dirty_price_from_yield(b, s, y), clean_price_from_yield(b, s, y), accrued_interest(b, s)
        assert d == pytest.approx(c + a, abs=1e-12)
        assert a >= 0


def test_pull_to_par_one_day_before_maturity():
    for b, _, y in CASES[:100]:
        s = b.maturity_date - timedelta(days=1)
        if s <= b.issue_date:
            continue
        assert clean_price_from_yield(b, s, y) == pytest.approx(100.0, abs=0.25), b


def test_par_when_coupon_equals_yield_on_coupon_date():
    for fq in (1, 2, 4, 12):
        b = Bond("P", date(2025, 1, 31), date(2035, 1, 31), 0.045, fq, "ACT/ACT_ICMA")
        assert clean_price_from_yield(b, date(2025, 1, 31), 0.045) == pytest.approx(100.0, abs=1e-8)


def test_dv01_and_convexity_match_finite_differences():
    h = 1e-4
    for b, s, y in CASES[:100]:
        r = risk_measures(b, s, y)
        p0, pu, pd = (dirty_price_from_yield(b, s, y + k) for k in (0, h, -h))
        assert r["dirty"] == pytest.approx(p0, abs=1e-10)
        assert (pd - pu) / (2 * h) * 1e-4 == pytest.approx(r["dv01"], rel=1e-5)
        assert (pu + pd - 2 * p0) / (h * h * p0) == pytest.approx(r["convexity"], rel=1e-3)


def test_determinism_bit_identical():
    a = [(clean_price_from_yield(b, s, y), risk_measures(b, s, y)) for b, s, y in CASES[:80]]
    b_ = [(clean_price_from_yield(b, s, y), risk_measures(b, s, y)) for b, s, y in CASES[:80]]
    assert a == b_


def test_batch_serial_equals_parallel():
    sub = CASES[:40]
    s = date(2026, 1, 2)
    bonds = [Bond(b.bond_id, b.issue_date, b.maturity_date, b.coupon, b.frequency, b.day_count)
             for b, _, _ in sub if b.issue_date <= s < b.maturity_date]
    ys = [0.04] * len(bonds)
    assert price_batch(bonds, s, ys, workers=1) == price_batch(bonds, s, ys, workers=2)
