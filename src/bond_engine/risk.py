from __future__ import annotations

from datetime import date

from .models import Bond
from .pricing import prepare


def risk_measures(bond: Bond, settle: date, y: float) -> dict:
    pr = prepare(bond, settle)
    f = pr.freq
    base = 1.0 + y / f
    pv = [cf / base ** (pr.w + k) for k, cf in enumerate(pr.amounts)]
    P = sum(pv)
    mac = sum((pr.w + k) / f * v for k, v in enumerate(pv)) / P
    mod = mac / base
    conv = sum((pr.w + k) * (pr.w + k + 1) * v for k, v in enumerate(pv)) / (P * base ** 2 * f ** 2)
    return {
        "dirty": P,
        "macaulay_duration": mac,
        "modified_duration": mod,
        "convexity": conv,
        "dv01": mod * P * 1e-4,
        "elasticity": -mod * y,
    }
