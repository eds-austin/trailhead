"""Long-term Holdings → DashboardSummary (pure: no Qt, no SQL)."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from ...core.attention import AttentionItem
from ...core.equity import PLPoint
from ...core.holdings import HoldingsSnapshot
from ...core.metals import display_symbol
from ...core.stats import Period
from ...ui import format as fmt
from ..base import DashboardSummary, Holding


def build_summary(snap: HoldingsSnapshot, curve: Sequence[PLPoint], period: Period,
                  attention: Sequence[AttentionItem] = ()) -> DashboardSummary:
    open_h = snap.open_holdings
    n = len(open_h)
    has_prices = any(h.last is not None for h in open_h)
    income, _ = snap.income_between(period.start, period.end)
    sub = f"{n} holding{'s' if n != 1 else ''}" if n else "No holdings"
    if n and snap.est_income:
        sub += f" · {fmt.compact_money(snap.est_income)}/yr income"
    return DashboardSummary(
        portfolio=snap.portfolio,
        subtitle=sub,
        value=snap.value,
        day_change=snap.day_change if open_h else None,
        period_pl=curve[-1].total if curve else Decimal(0),
        unrealized_pl=snap.unrealized_pl if has_prices else None,
        income=income,
        open_risk=None,  # no R / stop-based risk budget in a long-term portfolio
        pl_curve=[(p.date, p.total) for p in curve],
        holdings=[Holding(display_symbol(h.symbol), h.market_value, h.day_change, h.day_pct,
                          h.market.sector or h.asset_type)
                  for h in open_h],
        attention=list(attention),
    )
