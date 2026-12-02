"""LongTermType: buy-and-hold stocks, ETFs, income investments and precious metals (no R multiples)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..base import DashboardSummary, PortfolioType
from .service import load_holdings

if TYPE_CHECKING:
    from datetime import date

    from ...context import AppContext
    from ...core.attention import AttentionSettings
    from ...core.models import Portfolio
    from ...core.stats import Period
    from ...data.repo import Repos
    from ..loaded import LoadedPortfolio


class LongTermType(PortfolioType):
    key = "long_term"
    label = "Long-term Holdings"
    icon = "briefcase"
    entry_label = "New Trade"
    has_cash_ledger = False
    uses_risk_settings = False
    description = ("Buy-and-hold stocks, ETFs, income investments and precious metals. Tracks total return, "
                   "dividends, yield on cost and income; stops and targets are optional.")

    def create_tab(self, ctx: AppContext, portfolio: Portfolio):
        from .tab import LongTermTab

        return LongTermTab(ctx, portfolio)

    def load(self, repos: Repos, portfolio: Portfolio, today: date, settings: AttentionSettings) -> LoadedPortfolio:
        from ..loaded import load_positions
        from .attention import attention

        return load_positions(repos, portfolio, today, settings, load_holdings(repos, portfolio, today), attention)

    def dashboard_summary(self, ctx: AppContext, portfolio: Portfolio, period: Period) -> DashboardSummary:
        from ..attention import settings_of
        from ..price_basis import pl_points
        from .dashboard import build_summary

        today = ctx.today()
        loaded = self.load(ctx.repos, portfolio, today, settings_of(ctx))
        curve = pl_points(ctx.repos, loaded.snapshot, today, period.start)
        return build_summary(loaded.snapshot, curve, period, loaded.attention)
