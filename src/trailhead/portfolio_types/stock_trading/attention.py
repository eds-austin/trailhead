"""Stock Trading attention items: the exit ladder's actions per lot, plus dividends, split reviews, missing prices,
near-stop and earnings warnings per position, and the portfolio's open risk (no widgets)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from ...core.attention import AttentionItem, AttentionSettings, Kind, Urgency, ordered
from ...core.r_engine import ActionKind
from ...core.snapshot import PortfolioSnapshot, PositionView
from ...ui import format as fmt
from ..attention import (
    all_clear,
    dividend_item,
    dollars,
    earnings_item,
    near_stop_item,
    no_price_item,
    split_item,
)


def exit_verb(short: bool) -> str:
    """What closing shares is called: you sell a long and cover a short."""
    return "cover" if short else "sell"


def stop_hit_text(hits: Sequence[AttentionItem], short: bool = False) -> str:
    """One row for several stopped-out lots: the shares left in all of them."""
    total = sum((i.shares or 0 for i in hits), start=0)
    return f"Stop hit — {exit_verb(short)} {fmt.shares(total)} sh"


def _position_items(pv: PositionView, divs: Sequence, splits: Sequence, settings: AttentionSettings,
                    today) -> list[AttentionItem]:
    out: list[AttentionItem] = []
    sym, key = pv.symbol, pv.key
    short = pv.is_short
    verb = exit_verb(short)
    for lv in pv.open_views:
        lot, st = lv.lot, lv.state
        if lv.stop_hit:
            out.append(AttentionItem(Kind.STOP_HIT, Urgency.URGENT, f"Stop hit — {verb} {fmt.shares(lv.remaining)} sh",
                                     sym, key, lot.id,
                                     detail=f"Last {dollars(lv.last)} {'≥' if short else '≤'} stop "
                                            f"{dollars(lot.current_stop)}",
                                     button=("stopout", "Record stop-out"), level=lot.current_stop,
                                     shares=lv.remaining, sort=(0,)))
        else:
            near = near_stop_item(sym, key, lot.id, lv.last, lot.current_stop, settings, lot.direction)
            if near is not None:
                out.append(near)
        trigger = lot.ladder.trigger(st.reached) if st.reached.index >= 1 else None
        for a in st.actions:
            if a.kind == ActionKind.SELL_TRANCHE:
                out.append(AttentionItem(Kind.SELL, Urgency.DUE,
                                         f"{verb.capitalize()} {fmt.shares(a.shares)} sh @{st.reached.label}",
                                         sym, key, lot.id, detail=f"{st.reached.label} target reached",
                                         button=("sell", f"Record {verb}"), level=trigger, shares=a.shares,
                                         sort=(1,)))
            elif a.kind == ActionKind.RAISE_STOP:
                out.append(AttentionItem(Kind.RAISE_STOP, Urgency.DUE,
                                         f"{'Lower' if short else 'Raise'} stop → {dollars(a.price)}", sym, key,
                                         lot.id, detail=f"{st.reached.label} reached · ladder stop moved "
                                                        f"{'down' if short else 'up'}",
                                         button=("confirm", "Confirm stop"), level=trigger, sort=(2,)))
    for item in (split_item(sym, key, splits), dividend_item(sym, key, divs)):
        if item is not None:
            out.append(item)
    if pv.last is None and (np := no_price_item(sym, key, settings)) is not None:
        out.append(np)
    e = earnings_item(sym, key, pv.market.next_earnings, today, settings)
    if e is not None:
        out.append(e)
    return out


def attention(snap: PortfolioSnapshot, settings: AttentionSettings,
              pending_divs: Mapping[str, Sequence] | None = None,
              pending_splits: Mapping[str, Sequence] | None = None) -> list[AttentionItem]:
    """Every attention item of a Stock Trading portfolio, most urgent first. `pending_divs` / `pending_splits`:
    proposals matched to positions (stock_trading.service.dividends_by_position)."""
    out: list[AttentionItem] = []
    divs, splits = pending_divs or {}, pending_splits or {}
    for pv in snap.open_positions:
        out += _position_items(pv, divs.get(pv.key, ()), splits.get(pv.key, ()), settings, snap.today)
    for pv in snap.positions:  # sold since: a dividend or split from while it was held still needs an answer
        if pv.is_closed:
            out += [i for i in (split_item(pv.symbol, pv.key, splits.get(pv.key, ())),
                                dividend_item(pv.symbol, pv.key, divs.get(pv.key, ()))) if i is not None]
    pct = snap.open_risk_pct
    if pct is not None and pct > settings.open_risk_warn_pct:
        out.append(AttentionItem(Kind.OPEN_RISK, Urgency.DUE,
                                 f"Open risk {fmt.pct(pct)} is above your {fmt.pct(settings.open_risk_warn_pct)} "
                                 "limit", detail="Raise stops or trim", sort=(3,)))
    out += all_clear(out, "No sells or stop raises due", len(snap.open_positions), "position")
    return ordered(out)
