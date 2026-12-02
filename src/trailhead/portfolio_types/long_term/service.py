"""Load a Long-term Holdings portfolio and record dividends (no widgets, no SQL)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from ...core.holdings import DIV_HISTORY_DAYS, HoldingsSnapshot, HoldingView, evaluate_holdings
from ...core.models import CashEvent, CashKind, Portfolio, Side, Trade
from ...data.repo import RepoError, Repos
from ..stock_trading.service import first_buy_dates, market_views


def load_holdings(repos: Repos, portfolio: Portfolio, today: date) -> HoldingsSnapshot:
    from ...core.price_basis import View
    from ..price_basis import load_price_basis

    assert portfolio.id is not None
    basis = load_price_basis(repos, portfolio.id)
    cash = repos.cash.list(portfolio.id)
    firsts = first_buy_dates(basis.trades())
    mv = market_views(repos, firsts, basis, View.REAL)
    history: dict[str, list] = {}
    divs = repos.market.dividends(list(firsts), since=today - timedelta(days=DIV_HISTORY_DAYS))
    for d in basis.dividends(divs):
        history.setdefault(d.symbol, []).append(d)
    return evaluate_holdings(portfolio, basis, cash, mv, history, today)


@dataclass(frozen=True)
class Reinvestment:
    shares: Decimal
    price: Decimal

    @property
    def amount(self) -> Decimal:
        return self.shares * self.price


def record_dividend(repos: Repos, portfolio_id: int, symbol: str, amount: Decimal, paid_on: date,
                    ex_date: date | None, note: str | None = None, reinvest: Reinvestment | None = None,
                    holding: HoldingView | None = None) -> tuple[CashEvent, Trade | None]:
    """Record a received dividend, and optionally the shares it bought (a DRIP BUY added to the holding: same
    investment type, stop and target as the holding's open lots). The BUY is validated before anything is saved."""
    if amount <= 0:
        raise RepoError("A dividend must be positive")
    buy = None
    if reinvest is not None:
        if reinvest.shares <= 0 or reinvest.price <= 0:
            raise RepoError("Enter the shares and price of the reinvestment")
        asset_type = stop = target = None
        if holding is not None:
            asset_type = holding.asset_type if holding.asset_type != "Mixed" else None
            if asset_type is None and holding.lots:
                asset_type = holding.lots[-1].buy.asset_type
            stop, target = holding.stop, holding.target
        ex_txt = f" (ex {ex_date.isoformat()})" if ex_date else ""
        buy = Trade(None, portfolio_id, symbol, Side.BUY, paid_on, reinvest.shares, reinvest.price,
                    initial_stop=stop, notes=f"Reinvested dividend{ex_txt}", asset_type=asset_type,
                    target_price=target, drip=True)
        repos.trades._validate(buy)
    ev = repos.cash.add(CashEvent(None, portfolio_id, paid_on, CashKind.DIVIDEND, amount, symbol, ex_date, note))
    if buy is not None:
        try:
            buy = repos.trades.add(buy)
        except RepoError:
            repos.cash.delete(ev.id)  # type: ignore[arg-type]
            raise
    return ev, buy
