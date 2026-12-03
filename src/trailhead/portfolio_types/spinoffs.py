"""Record and undo spin-offs (no widgets)."""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal

from ..core.models import Side, StopChange, StopReason, Trade
from ..core.spinoffs import Spinoff
from ..core.splits import IGNORED
from ..data.repo import RepoError, Repos

SHORT_SPINOFF = ("Spin-offs can't be recorded on a short position: you'd owe the lender the new company's shares "
                 "as well. Cover the short, or enter the new shares by hand as their own short.")


def held_lots(lots, day: date) -> list[tuple]:
    """(lot, shares held) for the lots held at the end of `day`."""
    out = []
    for lot in lots:
        if lot.entry_date > day:
            continue
        held = lot.shares - sum((s.shares for s in lot.sells if s.trade_date <= day), Decimal(0))
        if held > 0:
            out.append((lot, held))
    return out


def _check(symbol: str, open_date: date, child: str, ex_date: date, shares: Decimal, cost_pct: Decimal) -> str:
    child = child.strip().upper()
    if not child or child == symbol:
        raise RepoError("Enter the new company's symbol")
    if shares <= 0:
        raise RepoError("Enter the shares you received")
    if not (0 < cost_pct < 1):
        raise RepoError("The share of cost moved must be between 0 and 100%")
    if ex_date <= open_date:
        raise RepoError(f"{symbol} was bought on or after that date")
    return child


def _store(repos: Repos, portfolio_id: int, parent: str, buy: Trade, ex_date: date, cost_pct: Decimal,
           price_factor: Decimal | None, stop: Decimal | None = None) -> tuple[Spinoff, Trade]:
    buy = repos.trades.add(buy)
    s = Spinoff(parent, buy.symbol, ex_date, cost_pct, price_factor, buy.id, portfolio_id)
    try:
        repos.spinoffs.add(s)
        if stop is not None:
            repos.stops.add(StopChange(None, buy.id, ex_date, stop, StopReason.MANUAL))  # type: ignore[arg-type]
    except Exception:
        repos.trades.delete(buy.id)  # type: ignore[arg-type]
        repos.spinoffs.delete(portfolio_id, parent, ex_date)
        raise
    for m in repos.splits.market([parent]):
        if m.ex_date == ex_date:
            repos.splits.record(replace(m, status=IGNORED, portfolio_id=portfolio_id))
    return s, buy


def record_spinoff(repos: Repos, portfolio_id: int, holding, child: str, ex_date: date, shares: Decimal,
                   cost_pct: Decimal, price_factor: Decimal | None = None) -> tuple[Spinoff, Trade]:
    """The new company's shares become a BUY lot on the ex-date carrying cost_pct of the parent's cost basis then
    (`holding` is the parent HoldingView). A provider 'split' on that date (how Yahoo records it) is marked done."""
    child = _check(holding.symbol, holding.position.open_date, child, ex_date, shares, cost_pct)
    day_before = date.fromordinal(ex_date.toordinal() - 1)
    basis = sum((lot.entry_at(day_before) * held for lot, held in held_lots(holding.lots, day_before)), Decimal(0))
    if basis <= 0:
        raise RepoError(f"No {holding.symbol} shares were held the day before {ex_date.isoformat()}")
    moved = basis * cost_pct
    asset_type = next((lot.buy.asset_type for lot in reversed(holding.lots) if lot.buy.asset_type), None)
    buy = Trade(None, portfolio_id, child, Side.BUY, ex_date, shares, moved / shares,
                asset_type=asset_type, spinoff_of=holding.symbol,
                notes=f"Spun off from {holding.symbol} ({cost_pct * 100:.4g}% of its cost)")
    return _store(repos, portfolio_id, holding.symbol, buy, ex_date, cost_pct, price_factor)


def trading_child_lot(lots, parent: str, portfolio_id: int, child: str, ex_date: date, shares: Decimal,
                      cost_pct: Decimal) -> tuple[Trade, Decimal | None]:
    """Stock Trading: the new company's BUY and the stop to set on it (None: keep the initial stop).

    Every price of the parent lots held the day before (entry, initial stop, current stop) maps to the new shares
    as held × price × cost_pct / shares, so the new lot carries the same share of the cost as of the initial risk,
    and a stop already raised on the parent protects the new shares as much."""
    day_before = date.fromordinal(ex_date.toordinal() - 1)
    held = held_lots(lots, day_before)
    if not held:
        raise RepoError(f"No {parent} shares were held the day before {ex_date.isoformat()}")

    def mapped(price_of) -> Decimal:
        return (sum((n * price_of(lot) for lot, n in held), Decimal(0)) * cost_pct / shares).quantize(Decimal("0.0001"))

    def stop_then(lot) -> Decimal:
        before = [x for x in lot.stops if x.effective_date <= day_before]
        if not before:
            return lot.initial_stop
        return max(before, key=lambda x: (x.effective_date, x.created_at or x.effective_date, x.id or 0)).stop

    first = held[0][0].buy
    buy = Trade(None, portfolio_id, child, Side.BUY, ex_date, shares, mapped(lambda lot: lot.entry_at(day_before)),
                initial_stop=mapped(lambda lot: lot.initial_stop), strategy=first.strategy,
                timeframe=first.timeframe, exit_plan=first.exit_plan, spinoff_of=parent,
                notes=f"Spun off from {parent} ({cost_pct * 100:.4g}% of its cost and risk)")
    stop = mapped(stop_then)
    return buy, (stop if stop > buy.initial_stop else None)  # type: ignore[operator]


def record_trading_spinoff(repos: Repos, portfolio_id: int, pv, child: str, ex_date: date, shares: Decimal,
                           cost_pct: Decimal, price_factor: Decimal | None = None) -> tuple[Spinoff, Trade]:
    """Stock Trading (`pv` is the parent PositionView, loaded before this spin-off): the parent lots' entry, stops
    and ladder scale by (1 − cost_pct) from the ex-date (done at load), and the new shares become their own lot.
    Refused for a short position: you'd owe the lender the new shares too, which Trailhead doesn't model."""
    if pv.position.is_short:
        raise RepoError(SHORT_SPINOFF)
    child = _check(pv.symbol, pv.position.open_date, child, ex_date, shares, cost_pct)
    buy, stop = trading_child_lot(pv.position.lots, pv.symbol, portfolio_id, child, ex_date, shares, cost_pct)
    return _store(repos, portfolio_id, pv.symbol, buy, ex_date, cost_pct, price_factor, stop)


def undo_spinoff(repos: Repos, s: Spinoff) -> None:
    """Remove a spin-off and the new company's lot (refused once that lot has sells)."""
    assert s.portfolio_id is not None
    if s.child_trade_id is not None:
        repos.trades.delete(s.child_trade_id)  # raises RepoError when it has sells
    repos.spinoffs.delete(s.portfolio_id, s.parent, s.ex_date)
    repos.splits.delete(s.portfolio_id, s.parent, s.ex_date)  # the provider's 'split' is proposed again

