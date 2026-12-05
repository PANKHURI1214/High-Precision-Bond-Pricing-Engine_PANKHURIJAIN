from __future__ import annotations

from datetime import date

from .models import Bond
from .pricing import accrued_interest, dirty_price_from_yield, prepare


def _dprice(bond: Bond, settle: date, y: float) -> float:
    pr = prepare(bond, settle)
    base = 1.0 + y / pr.freq
    return sum(-(pr.w + k) / pr.freq * cf / base ** (pr.w + k + 1)
               for k, cf in enumerate(pr.amounts))


def yield_from_dirty_price(bond: Bond, settle: date, dirty: float,
                           tol: float = 1e-13, max_iter: int = 200) -> float:
    if dirty <= 0:
        raise ValueError("price must be positive")
    pr = prepare(bond, settle)
    f = lambda y: dirty_price_from_yield(bond, settle, y) - dirty
    lo = -pr.freq * 0.999
    for _ in range(60):
        try:
            f(lo)
            break
        except (ZeroDivisionError, OverflowError):
            lo *= 0.5
    hi = 1.0
    while f(hi) > 0 and hi < 1e4:
        hi *= 2
    if f(lo) < 0 or f(hi) > 0:
        raise ValueError("price outside solvable range")
    x = 0.05
    for _ in range(max_iter):
        fx = f(x)
        if fx > 0:
            lo = x
        else:
            hi = x
        d = _dprice(bond, settle, x)
        xn = x - fx / d if d != 0 else (lo + hi) / 2
        if not (lo < xn < hi):
            xn = (lo + hi) / 2
        if abs(xn - x) < tol:
            return xn
        x = xn
    return x


def yield_from_clean_price(bond: Bond, settle: date, clean: float, **kw) -> float:
    return yield_from_dirty_price(bond, settle, clean + accrued_interest(bond, settle), **kw)
