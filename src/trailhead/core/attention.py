"""Attention items (pure): what needs doing about a position or a portfolio, said once.

Each portfolio type builds one list for the whole portfolio (portfolio_types/<type>/attention.py). Every place that
shows "what needs doing" reads that list instead of deciding for itself: the table's Action column (its most
important urgent or due item, with every due item's button), the detail pane's ladder card (the items for its lot),
alerts (the alertable items not announced before) and the Dashboard's Needs attention panel (all of them, the
symbol in front). The same text, the same thresholds, everywhere.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from decimal import Decimal
from enum import IntEnum, StrEnum
from typing import Any

from .metals import display_symbol


class Urgency(IntEnum):
    URGENT = 0  # red: a stop hit, a balance below zero
    DUE = 1  # amber: something to do (a sale, a stop raise, a confirmation, a review)
    WATCH = 2  # muted: nothing to do yet (near the stop, earnings or an ex-dividend date coming up)
    CLEAR = 3  # green: the all-clear line a portfolio shows when nothing is urgent or due


class Kind(StrEnum):
    STOP_HIT = "STOP_HIT"
    SELL = "SELL"  # the ladder's tranche sale
    RAISE_STOP = "RAISE_STOP"
    TARGET = "TARGET"  # a Long-term holding at its profit target
    DIVIDEND = "DIVIDEND"  # dividends to confirm
    SPLIT = "SPLIT"  # a split to review
    SPINOFF = "SPINOFF"  # a spin-off to record
    NO_PRICE = "NO_PRICE"
    INTEREST = "INTEREST"  # cash interest to confirm
    TRUE_UP = "TRUE_UP"
    BELOW_ZERO = "BELOW_ZERO"
    OPEN_RISK = "OPEN_RISK"  # the portfolio's open risk over the limit
    NEAR_STOP = "NEAR_STOP"
    EARNINGS = "EARNINGS"
    EX_DIVIDEND = "EX_DIVIDEND"
    ALL_CLEAR = "ALL_CLEAR"


# Alert categories (Settings ▸ Discord lets the user pick them) for the kinds that alert.
ALERT_CATEGORY: dict[Kind, str] = {
    Kind.STOP_HIT: "STOP_HIT", Kind.NEAR_STOP: "NEAR_STOP", Kind.SELL: "TARGET_SELL",
    Kind.TARGET: "TARGET_SELL", Kind.RAISE_STOP: "TARGET_STOP", Kind.EARNINGS: "EARNINGS_SOON",
}


@dataclass(frozen=True)
class AttentionSettings:
    """The thresholds every view applies, read once from the user's settings."""

    near_stop_pct: Decimal = Decimal("0.02")
    earnings_days: int = 7
    open_risk_warn_pct: Decimal = Decimal("0.06")
    flag_missing_prices: bool = True  # off in manual-price mode: no "Find symbol" for a missing price

    @classmethod
    def from_settings(cls, get: Callable[[str], Any]) -> AttentionSettings:
        return cls(Decimal(str(get("alerts.near_stop_pct") or 0.02)), int(get("alerts.earnings_days") or 7),
                   Decimal(str(get("alerts.open_risk_warn_pct") or 0.06)), get("market.provider") != "manual")


@dataclass(frozen=True)
class AttentionItem:
    kind: Kind
    urgency: Urgency
    text: str  # "Sell 83 sh @1R": the table, the ladder card and the alert show this
    symbol: str | None = None  # None for a portfolio-wide item
    key: str | None = None  # the table row it belongs to (position key, account id)
    lot_id: int | None = None  # the lot it's about, when one
    detail: str = ""  # the second line on the Dashboard
    button: tuple[str, str] | None = None  # (action key, label) the table offers for it
    level: Decimal | None = None  # what makes it the same alert next time (a stop, a target, a date)
    shares: Decimal | None = None  # the shares to sell, for a sale or a stop-out
    amount: Decimal | None = None  # the money to confirm, for a dividend or interest
    sort: tuple = ()  # order within the same urgency

    @property
    def title(self) -> str:
        """The Dashboard line: the symbol (or account) in front of the text."""
        return f"{display_symbol(self.symbol)}: {self.text}" if self.symbol else self.text

    @property
    def alert_category(self) -> str | None:
        return ALERT_CATEGORY.get(self.kind)


def ordered(items: Iterable[AttentionItem]) -> list[AttentionItem]:
    return sorted(items, key=lambda i: (i.urgency, i.sort, i.symbol or "", i.text))


def actionable(items: Iterable[AttentionItem]) -> list[AttentionItem]:
    """Urgent and due items: the ones a table row shows."""
    return [i for i in ordered(items) if i.urgency <= Urgency.DUE]


@dataclass(frozen=True)
class RowAttention:
    """What a table row's Action cell shows: the most important urgent or due item, every due item's button."""

    top: AttentionItem
    text: str
    buttons: list[tuple[str, str]]


def row_attention(items: Sequence[AttentionItem], stop_hit_text: Callable[[list[AttentionItem]], str] | None = None
                  ) -> RowAttention | None:
    """The Action cell of one row from its items. Several lots of one position can be stopped out at once: the row
    sums them (`stop_hit_text`) while each lot's card and alert keep their own."""
    acts = actionable(items)
    if not acts:
        return None
    top = acts[0]
    text = top.text
    hits = [i for i in acts if i.kind == Kind.STOP_HIT]
    if top.kind == Kind.STOP_HIT and len(hits) > 1 and stop_hit_text is not None:
        text = stop_hit_text(hits)
    buttons: list[tuple[str, str]] = []
    for i in acts:
        if i.button and i.button not in buttons:
            buttons.append(i.button)
    return RowAttention(top, text, buttons)


def by_key(items: Iterable[AttentionItem]) -> dict[str | None, list[AttentionItem]]:
    out: dict[str | None, list[AttentionItem]] = {}
    for i in items:
        out.setdefault(i.key, []).append(i)
    return out


__all__ = ["ALERT_CATEGORY", "AttentionItem", "AttentionSettings", "Kind", "RowAttention", "Urgency", "actionable",
           "by_key", "ordered", "row_attention"]
