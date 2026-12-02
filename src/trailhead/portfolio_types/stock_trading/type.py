"""StockTradingType: the R-multiple swing-trading portfolio."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..base import DashboardSummary, PortfolioType
from .service import load_snapshot

if TYPE_CHECKING:
    from datetime import date

    from ...context import AppContext
    from ...core.attention import AttentionSettings
    from ...core.models import Portfolio
    from ...core.stats import Period
    from ...data.repo import Repos
    from ..loaded import LoadedPortfolio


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

    def load(self, repos: Repos, portfolio: Portfolio, today: date, settings: AttentionSettings) -> LoadedPortfolio:
        from ..loaded import load_positions
        from .attention import attention

        return load_positions(repos, portfolio, today, settings, load_snapshot(repos, portfolio, today), attention)

    def dashboard_summary(self, ctx: AppContext, portfolio: Portfolio, period: Period) -> DashboardSummary:
        from ..attention import settings_of
        from ..price_basis import pl_points
        from .dashboard import build_summary

        today = ctx.today()
        settings = settings_of(ctx)
        loaded = self.load(ctx.repos, portfolio, today, settings)
        curve = pl_points(ctx.repos, loaded.snapshot, today, start=period.start)
        return build_summary(loaded.snapshot, curve, period, loaded.attention, settings.open_risk_warn_pct)
