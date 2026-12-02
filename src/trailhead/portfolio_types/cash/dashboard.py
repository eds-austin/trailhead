"""Cash → DashboardSummary (pure: no Qt, no SQL)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from decimal import Decimal

from ...core.attention import AttentionItem
from ...core.cash import CashSnapshot
from ...core.models import CashTxnKind, Portfolio
from ...core.money import ZERO
from ...core.stats import Period
from ...ui import format as fmt
from ..base import DashboardSummary


def interest_curve(snap: CashSnapshot, period: Period) -> list[tuple[date, Decimal]]:
    """Cumulative interest received within the period, one point per payment day (0 at the start)."""
    by_day: dict[date, Decimal] = {}
    for a in snap.accounts:
        for f in a.flows:
            if f.kind == CashTxnKind.INTEREST and period.contains(f.date) and f.date <= snap.today:
                by_day[f.date] = by_day.get(f.date, ZERO) + f.amount
    if not by_day:
        return []
    start = period.start or min(by_day)
    out, total = [(start, ZERO)], ZERO
    for d in sorted(by_day):
        total += by_day[d]
        out.append((d, total))
    if out[-1][0] < snap.today:
        out.append((snap.today, total))
    return out


def build_summary(portfolio: Portfolio, snap: CashSnapshot, period: Period,
                  attention: Sequence[AttentionItem] = ()) -> DashboardSummary:
    n = len(snap.open_accounts)
    sub = f"{n} account{'s' if n != 1 else ''}" if n else "No accounts"
    apy = snap.weighted_apy
    if n and apy is not None:
        sub += f" · {fmt.pct(apy, 2)} APY"
    interest = snap.interest_in(period)
    return DashboardSummary(
        portfolio=portfolio,
        subtitle=sub,
        value=snap.balance,
        day_change=None,
        period_pl=interest,
        unrealized_pl=None,
        income=interest,
        open_risk=None,
        pl_curve=interest_curve(snap, period),
        holdings=[],
        attention=list(attention),
    )
