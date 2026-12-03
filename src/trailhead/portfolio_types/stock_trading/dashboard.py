"""Stock-trading portfolio → DashboardSummary (pure: no Qt, no SQL)."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from ...core.attention import AttentionItem
from ...core.equity import PLPoint
from ...core.models import CashKind
from ...core.snapshot import PortfolioSnapshot
from ...core.stats import Period
from ..base import DashboardSummary, Holding


def build_summary(snap: PortfolioSnapshot, curve: Sequence[PLPoint], period: Period,
                  attention: Sequence[AttentionItem] = (),
                  open_risk_warn: Decimal = Decimal("0.06")) -> DashboardSummary:
    open_pos = snap.open_positions
    has_prices = any(p.last is not None for p in open_pos)
    income = sum((e.amount for e in snap.cash_events
                  if e.kind == CashKind.DIVIDEND and period.contains(e.event_date)), Decimal(0))
    risk_pct = snap.open_risk_pct
    n = len(open_pos)
    return DashboardSummary(
        portfolio=snap.portfolio,
        subtitle=f"{n} open position{'s' if n != 1 else ''}" if n else "No open positions",
        value=snap.value,
        day_change=snap.day_change if open_pos else None,
        period_pl=curve[-1].total if curve else Decimal(0),
        unrealized_pl=snap.unrealized_pl if has_prices else None,
        income=income,
        open_risk=snap.open_risk if open_pos else None,
        open_risk_pct=risk_pct if open_pos else None,
        open_risk_warn=risk_pct is not None and risk_pct > open_risk_warn,
        pl_curve=[(p.date, p.total) for p in curve],
        gross=snap.gross_value,
        holdings=[Holding(pv.symbol, pv.exposure, pv.day_change, pv.day_pct, pv.market.sector)
                  for pv in open_pos],
        attention=list(attention),
    )
