"""CashType: savings accounts and money market funds, with expected interest and links to other portfolios."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..base import DashboardSummary, PortfolioType
from .service import load_cash

if TYPE_CHECKING:
    from datetime import date

    from ...context import AppContext
    from ...core.attention import AttentionSettings
    from ...core.models import Portfolio
    from ...core.stats import Period
    from ...data.repo import Repos
    from ..loaded import LoadedPortfolio


class CashType(PortfolioType):
    key = "cash"
    label = "Cash"
    icon = "piggy-bank"
    entry_label = "New Account"
    cash_label = "Move Money"
    has_cash_ledger = True
    uses_risk_settings = False
    tracks_dividends = False
    description = ("Savings accounts and money market funds. Tracks balances, APY and interest (proposed each "
                   "month for you to confirm). Link a Stock Trading or Long-term portfolio to an account to settle "
                   "its buys, sells and dividends there.")

    def create_tab(self, ctx: AppContext, portfolio: Portfolio):
        from .tab import CashTab

        return CashTab(ctx, portfolio)

    def load(self, repos: Repos, portfolio: Portfolio, today: date, settings: AttentionSettings) -> LoadedPortfolio:
        from ..loaded import LoadedPortfolio
        from .attention import attention

        snap = load_cash(repos, portfolio, today)
        return LoadedPortfolio(portfolio, snap, attention(snap), today)

    def dashboard_summary(self, ctx: AppContext, portfolio: Portfolio, period: Period) -> DashboardSummary:
        from ..attention import settings_of
        from .dashboard import build_summary

        loaded = self.load(ctx.repos, portfolio, ctx.today(), settings_of(ctx))
        return build_summary(portfolio, loaded.snapshot, period, loaded.attention)
