from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from datetime import date

from .models import Bond
from .pricing import accrued_interest, dirty_price_from_yield
from .risk import risk_measures
from .yield_solver import yield_from_clean_price


def price_one(args: tuple) -> dict:
    bond, settle, y = args
    dirty = dirty_price_from_yield(bond, settle, y)
    acc = accrued_interest(bond, settle)
    out = {"bond_id": bond.bond_id, "yield": y, "dirty": dirty, "accrued": acc, "clean": dirty - acc}
    r = risk_measures(bond, settle, y)
    out.update({k: r[k] for k in ("macaulay_duration", "modified_duration", "convexity", "dv01", "elasticity")})
    return out


def price_batch(bonds: list[Bond], settle: date, yields: list[float], workers: int = 1) -> list[dict]:
    if len(bonds) != len(yields):
        raise ValueError("bonds and yields must align")
    jobs = [(b, settle, y) for b, y in zip(bonds, yields)]
    if workers <= 1:
        return [price_one(j) for j in jobs]
    chunk = max(1, len(jobs) // (workers * 4))
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(price_one, jobs, chunksize=chunk))


def yields_from_clean(bonds: list[Bond], settle: date, cleans: list[float]) -> list[float]:
    return [yield_from_clean_price(b, settle, c) for b, c in zip(bonds, cleans)]
