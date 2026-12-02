"""StockTradingType: the R-multiple swing-trading portfolio."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...core.money import ZERO
from ...core.stats import closed_lot_units, trade_stats
from ..base import DashboardSummary, PortfolioSummary, PortfolioType
from .service import load_snapshot

if TYPE_CHECKING:
    from ...context import AppContext
    from ...core.models import Portfolio
    from ...core.stats import Period


class StockTradingType(PortfolioType):
    key = "stock_trading"
    label = "Stock Trading"
    icon = "trending-up"
    entry_label = "New Trade"
    has_cash_ledger = False  # positions only; cash (e.g. dividends) belongs to a separate cash portfolio
    description = "Swing trades sized by risk, with R multiples, a stop ladder and profit tranches."

    def create_tab(self, ctx: AppContext, portfolio: Portfolio):
        from .tab import PortfolioTab

        return PortfolioTab(ctx, portfolio)

    def summary_metrics(self, ctx: AppContext, portfolio: Portfolio) -> PortfolioSummary:
        snap = load_snapshot(ctx.repos, portfolio, ctx.today())
        realized = sum((lot.realized_pl for lot in snap.lots), start=ZERO)
        st = trade_stats(closed_lot_units(snap.lots))
        return PortfolioSummary(
            value=snap.value, cash=ZERO, day_change=snap.day_change, unrealized_pl=snap.unrealized_pl,
            realized_pl=realized, open_risk=snap.open_risk,
            extras={"snapshot": snap, "dividends": snap.dividends, "deployed": snap.deployed,
                    "expectancy": st.expectancy, "open_positions": len(snap.open_positions)},
        )

    def dashboard_summary(self, ctx: AppContext, portfolio: Portfolio, period: Period) -> DashboardSummary:
        from ..attention import pending_by_position, settings_of
        from ..price_basis import pl_points
        from .attention import attention
        from .dashboard import build_summary

        today = ctx.today()
        snap = load_snapshot(ctx.repos, portfolio, today)
        curve = pl_points(ctx.repos, snap, today, start=period.start)
        settings = settings_of(ctx)
        divs, splits = pending_by_position(ctx.repos, portfolio, snap, today)
        return build_summary(snap, curve, period, attention(snap, settings, divs, splits),
                             settings.open_risk_warn_pct)
