"""Long-term Holdings attention items: an optional stop or target reached, near the stop, splits and spin-offs to
review, dividends to confirm, missing prices, and ex-dividend dates coming up (no widgets)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from ...core.attention import AttentionItem, AttentionSettings, Kind, Urgency, ordered
from ...core.holdings import HoldingsSnapshot
from ...core.metals import is_bullion
from ..attention import (
    all_clear,
    date_level,
    dividend_item,
    dollars,
    md,
    near_stop_item,
    no_price_item,
    relative_days,
    split_item,
)

EX_DIV_DAYS = 14  # how far ahead an ex-dividend date shows as coming up


def attention(snap: HoldingsSnapshot, settings: AttentionSettings,
              pending_divs: Mapping[str, Sequence] | None = None,
              pending_splits: Mapping[str, Sequence] | None = None) -> list[AttentionItem]:
    """Every attention item of a Long-term Holdings portfolio, most urgent first."""
    out: list[AttentionItem] = []
    divs, splits = pending_divs or {}, pending_splits or {}
    for h in snap.open_holdings:
        sym, key = h.symbol, h.key
        lot_id = h.open_lots[0].id if h.open_lots else None  # one alert per holding and level
        if h.stop_hit:
            out.append(AttentionItem(Kind.STOP_HIT, Urgency.URGENT, f"Stop hit — {dollars(h.stop)}", sym, key, lot_id,
                                     detail=f"Last {dollars(h.last)} ≤ stop {dollars(h.stop)}",
                                     button=("sell", "Record sell"), level=h.stop, shares=h.open_shares, sort=(0,)))
        elif h.target_hit:
            out.append(AttentionItem(Kind.TARGET, Urgency.DUE, f"Target reached — {dollars(h.target)}", sym, key,
                                     lot_id, detail=f"Last {dollars(h.last)} ≥ target {dollars(h.target)}",
                                     button=("sell", "Record sell"), level=h.target, sort=(1,)))
        if not h.stop_hit:
            near = near_stop_item(sym, key, lot_id, h.last, h.stop, settings)
            if near is not None:
                out.append(near)
        for item in (split_item(sym, key, splits.get(key, ())), dividend_item(sym, key, divs.get(key, ()))):
            if item is not None:
                out.append(item)
        if h.last is None and (np := no_price_item(sym, key, settings, find=not is_bullion(sym))) is not None:
            out.append(np)
    for h in snap.holdings:  # sold since: a dividend or split from while it was held still needs an answer
        if h.is_closed:
            out += [i for i in (split_item(h.symbol, h.key, splits.get(h.key, ())),
                                dividend_item(h.symbol, h.key, divs.get(h.key, ()))) if i is not None]
    for h, nd in snap.upcoming_dividends(EX_DIV_DAYS):
        if nd.ex_date is None or nd.estimated:
            continue
        days = (nd.ex_date - snap.today).days
        out.append(AttentionItem(Kind.EX_DIVIDEND, Urgency.WATCH, f"Ex-dividend {md(nd.ex_date)}", h.symbol, h.key,
                                 detail=relative_days(days), level=date_level(nd.ex_date), sort=(3, nd.ex_date)))
    out += all_clear(out, "No stops or targets hit", len(snap.open_holdings), "holding")
    return ordered(out)
