"""Spin-offs (pure). When a company spins off a new one (FDX → FDXF), part of the parent's cost basis moves to the
new shares: the parent lots held on the ex-date get a per-share basis cut (applied by the Price basis,
core/price_basis.py), and the new shares are a BUY lot (stored, so it can be sold) dated on the ex-date with the
moved cost. Total value and return don't jump.

`price_factor` is the provider's own adjustment of the parent's earlier prices and per-share dividends (Yahoo
records FDX's spin-off as a 1.241 'split'); the Price basis undoes it.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

ONE = Decimal(1)


@dataclass(frozen=True)
class Spinoff:
    parent: str
    child: str
    ex_date: date
    cost_pct: Decimal  # fraction of the parent's basis moved to the child (0.194)
    price_factor: Decimal | None = None
    child_trade_id: int | None = None
    portfolio_id: int | None = None


def default_cost_pct(price_factor: Decimal) -> Decimal:
    """The provider's price factor implies the child's share of value: 1 − 1/1.241 = 19.4%."""
    return (ONE - ONE / price_factor).quantize(Decimal("0.0001"))


__all__ = ["Spinoff", "default_cost_pct"]
