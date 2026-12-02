"""Pure alert engine (PLAN §9): evaluate(snapshot, settings) → alerts. No Qt, no I/O.

Alerts are the portfolio's alertable attention items (core/attention.py): a stop hit, near the stop, a target
reached, earnings soon. The text is the item's, the same the table and the Dashboard show.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum

from ..core.attention import AttentionItem, AttentionSettings, Kind, Urgency
from ..core.metals import display_symbol
from ..core.snapshot import PortfolioSnapshot
from ..portfolio_types.attention import date_level as _date_level


class AlertKind(StrEnum):
    STOP_HIT = "STOP_HIT"
    TARGET_REACHED = "TARGET_REACHED"
    NEAR_STOP = "NEAR_STOP"
    EARNINGS_SOON = "EARNINGS_SOON"


# Stored alerts keep only their kind: the severity each kind's attention item has (urgent stop hit, a due target,
# near the stop and earnings to watch).
SEVERITY = {AlertKind.STOP_HIT: "critical", AlertKind.TARGET_REACHED: "warning", AlertKind.NEAR_STOP: "info",
            AlertKind.EARNINGS_SOON: "info"}
SEVERITY_ORDER = {"critical": 0, "warning": 1, "info": 2}


# What an alert is about, finer than its kind: a target alert that suggests a sale is worth more attention than one
# that only moves the stop. Outside channels (Discord) let the user pick categories.
ALERT_CATEGORIES: dict[str, str] = {
    "STOP_HIT": "Stop hit",
    "NEAR_STOP": "Near stop",
    "TARGET_SELL": "Target: sale suggested",
    "TARGET_STOP": "Target: raise stop only",
    "EARNINGS_SOON": "Earnings soon",
}


@dataclass(frozen=True)
class Alert:
    kind: AlertKind
    portfolio_id: int
    symbol: str
    lot_id: int | None
    level: Decimal | None
    title: str
    message: str
    sells: bool = False  # a target alert that suggests selling shares
    severity: str = "info"  # critical | warning | info, from the attention item's urgency

    @property
    def category(self) -> str:
        if self.kind == AlertKind.TARGET_REACHED:
            return "TARGET_SELL" if self.sells else "TARGET_STOP"
        return self.kind.value


DEFAULTS = AttentionSettings()
SEVERITY_OF = {Urgency.URGENT: "critical", Urgency.DUE: "warning", Urgency.WATCH: "info"}
KIND_OF = {Kind.STOP_HIT: AlertKind.STOP_HIT, Kind.NEAR_STOP: AlertKind.NEAR_STOP,
           Kind.SELL: AlertKind.TARGET_REACHED, Kind.RAISE_STOP: AlertKind.TARGET_REACHED,
           Kind.TARGET: AlertKind.TARGET_REACHED, Kind.EARNINGS: AlertKind.EARNINGS_SOON}


def date_level(d: date) -> Decimal:
    """Encode a date as a NUMERIC alert level (yyyymmdd) so dedup works per earnings date."""
    return _date_level(d)


def from_items(pid: int, items: Iterable[AttentionItem]) -> list[Alert]:
    """The alertable attention items as alerts. A lot's sale and stop raise at one milestone are one alert, as the
    log keys it (portfolio, symbol, lot, kind, level)."""
    out: list[Alert] = []
    targets: dict[tuple, list[AttentionItem]] = {}
    for i in items:
        kind = KIND_OF.get(i.kind)
        if kind is None or i.symbol is None:
            continue
        if kind == AlertKind.TARGET_REACHED:
            targets.setdefault((i.symbol, i.lot_id, i.level), []).append(i)
            continue
        out.append(Alert(kind, pid, i.symbol, i.lot_id, i.level, f"{display_symbol(i.symbol)} — {i.text}", i.detail,
                         severity=SEVERITY_OF[i.urgency]))
    for (sym, lot_id, level), group in targets.items():
        first = min(group, key=lambda i: i.urgency)
        out.append(Alert(AlertKind.TARGET_REACHED, pid, sym, lot_id, level,
                         f"{display_symbol(sym)} — " + " · ".join(i.text for i in group), first.detail,
                         sells=any(i.kind in (Kind.SELL, Kind.TARGET) for i in group),
                         severity=SEVERITY_OF[first.urgency]))
    out.sort(key=lambda a: (SEVERITY_ORDER[a.severity], a.symbol))
    return out


def evaluate(snap: PortfolioSnapshot, settings: AttentionSettings = DEFAULTS) -> list[Alert]:
    """Stock Trading: alerts are the portfolio's alertable attention items."""
    from ..portfolio_types.stock_trading.attention import attention

    assert snap.portfolio.id is not None
    return from_items(snap.portfolio.id, attention(snap, settings))


def evaluate_holdings(snap, settings: AttentionSettings = DEFAULTS) -> list[Alert]:
    """Long-term Holdings: the optional stop and target (no ladder, no earnings alerts)."""
    from ..portfolio_types.long_term.attention import attention

    assert snap.portfolio.id is not None
    return from_items(snap.portfolio.id, attention(snap, settings))
