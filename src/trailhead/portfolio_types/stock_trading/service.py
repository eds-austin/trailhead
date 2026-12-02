"""Load a stock-trading portfolio's rows and evaluate them into a snapshot (no widgets, no SQL)."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, date, datetime
from decimal import Decimal

from ...core.models import Portfolio, Side
from ...core.price_basis import PriceBasis, View
from ...core.snapshot import MarketView, PortfolioSnapshot, evaluate
from ...data.repo import Repos


def market_views(repos: Repos, first_dates: dict[str, date], basis: PriceBasis, view: View) -> dict[str, MarketView]:
    """Quotes, profiles and completed daily closes, the closes in the Price basis's `view` (Stock Trading's lots and
    ladder work in the trading view)."""
    symbols = list(first_dates)
    quotes = repos.market.get_quotes(symbols)
    instruments = repos.market.get_instruments(symbols)
    since = min(first_dates.values()) if first_dates else None
    closes = basis.closes(view, completed_closes(repos, symbols, since))
    out: dict[str, MarketView] = {}
    for s in symbols:
        q = quotes.get(s)
        i = instruments.get(s)
        out[s] = MarketView(
            last=q.last if q else None,
            prev_close=q.prev_close if q else None,
            is_manual=bool(q and q.is_manual),
            closes=closes.get(s, ()),
            name=i.name if i else None,
            sector=i.sector if i else None,
            sector_manual=bool(i and i.sector_manual),
            next_earnings=i.next_earnings_date if i else None,
            div_yield=i.div_yield if i else None,
            annual_dividend=i.annual_dividend if i else None,
            ex_div_date=i.ex_div_date if i else None,
            div_pay_date=i.div_pay_date if i else None,
        )
    return out


def completed_closes(repos: Repos, symbols: list[str], since: date | None,
                     now: datetime | None = None) -> dict[str, list[tuple[date, Decimal]]]:
    """Daily closes by symbol, oldest first, leaving out today's bar while the US market is open (its "close" is
    the live price until 4 PM New York time)."""
    from ...market.service import in_market_hours

    now = now or datetime.now(UTC)
    try:
        from zoneinfo import ZoneInfo

        session = now.astimezone(ZoneInfo("America/New_York")).date()
    except Exception:
        session = now.date()
    live = session if in_market_hours(now) else None
    return {s: sorted((d, c) for d, c in by_day.items() if d != live)
            for s, by_day in repos.market.closes(symbols, since=since).items()}


def first_buy_dates(trades: Iterable) -> dict[str, date]:
    out: dict[str, date] = {}
    for t in trades:
        if t.side == Side.BUY and (t.symbol not in out or t.trade_date < out[t.symbol]):
            out[t.symbol] = t.trade_date
    return out


def load_snapshot(repos: Repos, portfolio: Portfolio, today: date) -> PortfolioSnapshot:
    from ..price_basis import load_price_basis

    assert portfolio.id is not None
    basis = load_price_basis(repos, portfolio.id)
    cash = repos.cash.list(portfolio.id)
    mv = market_views(repos, first_buy_dates(basis.trades()), basis, View.TRADING)
    return evaluate(portfolio, basis, cash, mv, today)


def pending_dividends_for(repos: Repos, portfolio: Portfolio, today: date, basis: PriceBasis | None = None,
                          cash_events=None):
    """Dividends to confirm. `basis` / `cash_events`: the portfolio's, when already loaded (a snapshot's)."""
    from ...core.dividends import pending_dividends
    from ..price_basis import load_price_basis

    assert portfolio.id is not None
    if basis is None:
        basis = load_price_basis(repos, portfolio.id)
    if cash_events is None:
        cash_events = repos.cash.list(portfolio.id)
    trades = basis.trades()  # provider dividends are per post-split share
    symbols = sorted({t.symbol for t in trades})
    first = min((t.trade_date for t in trades), default=today)
    divs = basis.dividends(repos.market.dividends(symbols, first))
    return pending_dividends(trades, cash_events, divs, repos.dividend_reviews.dismissed(portfolio.id), today)


def dividends_by_position(snapshot: PortfolioSnapshot, proposals) -> dict[str, list]:
    """Assign each pending dividend to the position that held the shares on the day before its ex-date."""
    out: dict[str, list] = {}
    for d in proposals:
        for pv in snapshot.positions:
            pos = pv.position
            if pv.symbol != d.symbol or pos.open_date >= d.ex_date:
                continue
            if pos.close_date is not None and pos.close_date < d.ex_date:
                continue
            out.setdefault(pv.key, []).append(d)
            break
    return out


def accept_dividend(repos: Repos, portfolio_id: int, d, amount, today: date):
    """Record a proposed dividend as a DIVIDEND cash event (dated on the pay date when known and past)."""
    from ...core.models import CashEvent, CashKind
    from ...ui import format as fmt

    when = d.pay_date if d.pay_date and d.pay_date <= today else min(d.ex_date, today)
    return repos.cash.add(CashEvent(None, portfolio_id, when, CashKind.DIVIDEND, amount, d.symbol, d.ex_date,
                                    f"{fmt.shares(d.shares)} sh × {d.amount_per_share}"))
