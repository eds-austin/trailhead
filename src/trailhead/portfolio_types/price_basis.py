"""Load a portfolio's Price basis from the database, and the P/L curve every portfolio type draws from it."""

from __future__ import annotations

from datetime import date, timedelta

from ..core.price_basis import PriceBasis, View
from ..data.repo import Repos


def load_price_basis(repos: Repos, portfolio_id: int) -> PriceBasis:
    """The portfolio's stored trades and stops, recorded splits and spin-offs."""
    return PriceBasis.build(repos.trades.list(portfolio_id), repos.stops.list_for_portfolio(portfolio_id),
                            repos.splits.list(portfolio_id), repos.spinoffs.list(portfolio_id))


def pl_points(repos: Repos, snap, today: date, start: date | None = None) -> list:
    """Daily cumulative P/L (core.equity.PLPoint) for a Stock Trading or Long-term snapshot: real closes, spin-off
    cost moves on their ex-dates, today's quotes on the last day. With `start`, rebased to P/L earned since then."""
    from ..core.equity import pl_curve

    basis: PriceBasis | None = snap.basis
    if basis is None or not snap.trades:
        return []
    symbols = sorted({t.symbol for t in snap.trades})
    first = min([t.trade_date for t in snap.trades] + [e.event_date for e in snap.cash_events])
    closes = basis.closes(View.REAL, repos.market.closes(symbols, since=first - timedelta(days=7)))
    quotes = repos.market.get_quotes(symbols)
    return pl_curve(basis, snap.cash_events, closes, today, start=start,
                    last_prices={s: q.last for s, q in quotes.items()})
