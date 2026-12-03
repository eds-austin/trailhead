"""Attention items every portfolio type shares: dividends to confirm, splits and spin-offs to review, missing prices,
earnings and near-stop warnings (no widgets). Each type's own attention.py adds what's specific to it."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from decimal import Decimal

from ..core.attention import AttentionItem, AttentionSettings, Kind, Urgency
from ..core.splits import looks_like_spinoff
from ..ui import format as fmt


def md(d: date) -> str:
    return f"{d:%b} {d.day}"


def dollars(v: Decimal | None) -> str:
    return f"${fmt.price(v)}" if v is not None else fmt.DASH


def relative_days(days: int) -> str:
    return "today" if days == 0 else "tomorrow" if days == 1 else f"in {days} days"


def dividend_item(symbol: str, key: str, divs: Sequence) -> AttentionItem | None:
    """Dividends proposed for a position, waiting to be confirmed."""
    if not divs:
        return None
    total = sum((d.amount for d in divs), Decimal(0))
    text = f"Confirm dividend {fmt.money(total)}" if len(divs) == 1 else f"Confirm {len(divs)} dividends " \
                                                                          f"{fmt.money(total)}"
    first = min(d.ex_date for d in divs)
    return AttentionItem(Kind.DIVIDEND, Urgency.DUE, text, symbol, key, detail=f"Ex-date {md(first)}",
                         button=("dividend", "Confirm div"), amount=total, sort=(5, first))


def split_item(symbol: str, key: str, splits: Sequence) -> AttentionItem | None:
    """A provider split on a held symbol that the user hasn't answered (an odd ratio is a spin-off)."""
    if not splits:
        return None
    s = splits[0]
    if looks_like_spinoff(s.ratio):
        return AttentionItem(Kind.SPINOFF, Urgency.DUE, f"Spin-off {md(s.ex_date)}?", symbol, key,
                             detail="Record the new company's shares", button=("spinoff", "Record spin-off"),
                             sort=(4, s.ex_date))
    return AttentionItem(Kind.SPLIT, Urgency.DUE, f"Split {s.label}?", symbol, key,
                         detail="Apply it, or confirm it's already in your numbers", button=("split", "Review split"),
                         sort=(4, s.ex_date))


def no_price_item(symbol: str, key: str, settings: AttentionSettings, find: bool = True) -> AttentionItem | None:
    """No price for an open position: probably spelled differently at the provider (BRK-B, not BRK.B). None in
    manual-price mode, where every price is typed by hand. `find`: offer Find symbol (not for bullion)."""
    if not settings.flag_missing_prices:
        return None
    return AttentionItem(Kind.NO_PRICE, Urgency.DUE, "No price", symbol, key,
                         detail="Find its symbol, or set a price by hand" if find else "Refresh prices",
                         button=("symbol", "Find symbol") if find else None, sort=(3,))


def near_stop_item(symbol: str, key: str, lot_id: int | None, last: Decimal | None, stop: Decimal | None,
                   settings: AttentionSettings, direction: int = 1) -> AttentionItem | None:
    """Within Near stop % of the stop and not through it: above a long's stop, below a short's."""
    if last is None or stop is None or direction * (last - stop) <= 0:
        return None
    if direction * (last - stop) > stop * settings.near_stop_pct:
        return None
    return AttentionItem(Kind.NEAR_STOP, Urgency.WATCH,
                         f"Within {fmt.pct(settings.near_stop_pct)} of the {dollars(stop)} stop", symbol, key, lot_id,
                         detail=f"Last {dollars(last)}", level=stop, sort=(1,))


def earnings_item(symbol: str, key: str, next_earnings: date | None, today: date,
                  settings: AttentionSettings) -> AttentionItem | None:
    if next_earnings is None:
        return None
    days = (next_earnings - today).days
    if not 0 <= days <= settings.earnings_days:
        return None
    rel = relative_days(days)
    return AttentionItem(Kind.EARNINGS, Urgency.WATCH, f"Earnings {rel}", symbol, key,
                         detail=f"{md(next_earnings)}", level=date_level(next_earnings), sort=(2, next_earnings))


def date_level(d: date) -> Decimal:
    """A date as an alert level (yyyymmdd), so an earnings alert is announced once per date."""
    return Decimal(d.year * 10000 + d.month * 100 + d.day)


def all_clear(items: Sequence[AttentionItem], text: str, n: int, noun: str) -> list[AttentionItem]:
    """The green line a portfolio shows when nothing is urgent or due."""
    if n == 0 or any(i.urgency <= Urgency.DUE for i in items):
        return []
    return [AttentionItem(Kind.ALL_CLEAR, Urgency.CLEAR, text,
                          detail=f"All {n} {noun}{'s' if n != 1 else ''} on plan")]


def pending_by_position(repos, portfolio, snap, today: date) -> tuple[dict, dict]:
    """Pending dividends and unanswered splits, each matched to the position that held the shares then."""
    from .splits import pending_splits_for
    from .stock_trading.service import dividends_by_position, pending_dividends_for

    divs = dividends_by_position(snap, pending_dividends_for(repos, portfolio, today, snap.basis, snap.cash_events))
    splits = dividends_by_position(snap, pending_splits_for(repos, portfolio, today))  # same matching
    return divs, splits


def settings_of(ctx) -> AttentionSettings:
    return AttentionSettings.from_settings(ctx.setting)
