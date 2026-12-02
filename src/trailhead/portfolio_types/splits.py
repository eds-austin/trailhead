"""Splits for any portfolio type: find splits to review, record and undo decisions (no widgets)."""

from __future__ import annotations

from datetime import date

from ..core.models import Portfolio
from ..core.price_basis import PriceBasis
from ..core.splits import APPLIED, IGNORED, Split, SplitProposal, pending_splits
from ..data.repo import RepoError, Repos


def pending_splits_for(repos: Repos, portfolio: Portfolio, today: date) -> list[SplitProposal]:
    assert portfolio.id is not None
    trades = repos.trades.list(portfolio.id)
    symbols = sorted({t.symbol for t in trades})
    return pending_splits(trades, repos.splits.market(symbols), repos.splits.list(portfolio.id), today)


def record_split(repos: Repos, portfolio_id: int, symbol: str, ex_date: date, ratio, apply: bool) -> Split:
    return repos.splits.record(Split(symbol, ex_date, ratio, APPLIED if apply else IGNORED, portfolio_id))


def undo_split(repos: Repos, portfolio_id: int, s: Split) -> None:
    """Forget a recorded split. Refused when sells after it would then exceed their lot."""
    if s.status == APPLIED:
        others = [x for x in repos.splits.list(portfolio_id) if (x.symbol, x.ex_date) != (s.symbol, s.ex_date)]
        lots = PriceBasis.build(repos.trades.list(portfolio_id), splits=others).lots()
        bad = [lot for lot in lots if lot.symbol == s.symbol and lot.remaining < 0]
        if bad:
            raise RepoError(f"Without this split, {s.symbol} sells exceed the shares bought (lot of "
                            f"{bad[0].entry_date.isoformat()}). Edit those trades first.")
    repos.splits.delete(portfolio_id, s.symbol, s.ex_date)
