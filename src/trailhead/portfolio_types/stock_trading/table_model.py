"""PositionsTreeModel: position (parent) rows with trade / stop-change child rows (PLAN §7.3)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any

from PySide6.QtCore import QAbstractItemModel, QModelIndex, QPersistentModelIndex, Qt

from ...core.attention import AttentionItem, Kind, RowAttention, Urgency, actionable, row_attention
from ...core.models import Side, StopChange, StopReason, Trade
from ...core.money import ZERO
from ...core.snapshot import PortfolioSnapshot, PositionView
from ...ui import format as fmt

CELL_ROLE = Qt.ItemDataRole.UserRole + 1  # Cell payload for the delegate
SORT_ROLE = Qt.ItemDataRole.UserRole + 2
ROW_STATE_ROLE = Qt.ItemDataRole.UserRole + 3  # "stop_hit" | "action" | "closed" | None
NODE_ROLE = Qt.ItemDataRole.UserRole + 4  # the _Node


@dataclass(frozen=True)
class Column:
    key: str
    title: str
    align: str = "r"  # l | r | c
    width: int = 90
    visible: bool = True
    tooltip: str = ""


COLUMNS: list[Column] = [
    Column("symbol", "Symbol", "l", 150),
    Column("sector", "Sector", "l", 130),
    Column("status", "Status", "l", 96),
    Column("strategy", "Strategy / TF", "l", 150),
    Column("shares", "Shares", "r", 92, tooltip="Open / original shares"),
    Column("avg_entry", "Avg entry", "r", 84),
    Column("last", "Last", "r", 96),
    Column("day_pct", "Day %", "r", 70),
    Column("mkt_value", "Mkt value", "r", 104),
    Column("pct_port", "% port.", "r", 66),
    Column("stop", "Stop", "r", 142, tooltip="Current stop (the nearest exit of the open lots), % from last"),
    Column("target", "Next target", "r", 176, tooltip="Next milestone target (the nearest of the open lots), % away"),
    Column("r_now", "R now", "r", 72, tooltip="Unrealized R of open lots"),
    Column("unreal", "Unreal. P/L", "r", 104),
    Column("real", "Real. P/L", "r", 100),
    Column("total", "Total P/L", "r", 104, tooltip="Unrealized + realized + dividends"),
    Column("open_risk", "Open risk", "r", 92, tooltip="Σ remaining × distance from last to the current stop"),
    Column("earnings", "Earnings", "l", 128),
    Column("div_yield", "Div yield", "r", 74, visible=False),
    Column("days", "Days", "r", 56),
    Column("action", "Action", "l", 260),
]
COL_INDEX = {c.key: i for i, c in enumerate(COLUMNS)}
# Bump when default column widths change so saved layouts pick up the new widths for those columns.
COLUMNS_REV = 5
RESIZED_IN_REV = {2: ("symbol", "stop", "target"), 3: ("action",), 4: ("status",), 5: ("target",)}


@dataclass
class Cell:
    text: str
    kind: str = "text"  # text | num | signed | muted | side | symbol | status | pill | action | earnings | last
    tone: str | None = None  # positive | negative | warning | faint ...
    sub: str = ""
    state: str = "normal"  # pill state: normal | near | hit
    badge: str | None = None
    data: Any = None
    italic: bool = False


@dataclass
class _Node:
    kind: str  # position | trade | stop
    pv: PositionView
    row: int
    trade: Trade | None = None
    stop: StopChange | None = None
    seq: int = 0  # 1-based count of this kind of event (BUY, SELL or STOP) within the position, by date
    children: list[_Node] = field(default_factory=list)
    parent: _Node | None = None


def _event_key(node: _Node) -> tuple[str, int]:
    if node.kind == "stop":
        return ("STOP", id(node.stop))
    return (node.trade.side.value, id(node.trade))  # type: ignore[union-attr]


def _number_events(pv: PositionView) -> dict[tuple[str, int], int]:
    """BUY #n, SELL #n and STOP #n count each kind of event across the whole position in date order (the lot is
    shown separately), so the 3rd sale is SELL #3 and the 2nd stop raise STOP #2 whichever lot they belong to."""
    out: dict[tuple[str, int], int] = {}
    trades = sorted(pv.position.trades, key=lambda t: (t.trade_date, t.id or 0))
    for side in (Side.BUY, Side.SELL):
        for i, t in enumerate((t for t in trades if t.side == side), 1):
            out[(side.value, id(t))] = i
    stops = sorted((sc for lot in pv.position.lots for sc in lot.stops), key=lambda x: (x.effective_date, x.id or 0))
    for i, sc in enumerate(stops, 1):
        out[("STOP", id(sc))] = i
    return out


def action_buttons(data) -> list[tuple[str, str]]:
    """Inline hover buttons for the Action cell: every urgent or due item's button (`data` is a RowAttention)."""
    return list(data.buttons) if data is not None else []


def action_badge(item: AttentionItem) -> str:
    """The Action cell's badge for its most important item."""
    if item.urgency == Urgency.URGENT:
        return "stop_hit"
    return {Kind.DIVIDEND: "info", Kind.NO_PRICE: "stale"}.get(item.kind, "action")


def dividend_text(divs) -> str:
    total = sum((d.amount for d in divs), Decimal(0))
    return f"Dividend {fmt.money(total)}" + (f" ({len(divs)})" if len(divs) > 1 else "")


def _signed_tone(v: Decimal | None) -> str | None:
    s = fmt.sign_of(v)
    return "positive" if s > 0 else "negative" if s < 0 else None


class PositionsTreeModel(QAbstractItemModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._snapshot: PortfolioSnapshot | None = None
        self._nodes: list[_Node] = []
        self._filter = "open"
        self._search = ""
        self._sort: tuple[int, Qt.SortOrder] | None = None
        self.pending_divs: dict[str, list] = {}  # position key → pending dividend proposals
        self.attention: dict[str | None, list[AttentionItem]] = {}  # position key → its attention items
        self.earnings_days = 7
        self.flag_missing_prices = True  # off in manual (offline) mode
        self._show_stops = True  # stop changes as their own child rows (View › Show stop changes)

    # ---------------------------------------------------------------- loading
    def set_snapshot(self, snap: PortfolioSnapshot | None) -> None:
        self._snapshot = snap
        self._rebuild()

    def snapshot(self) -> PortfolioSnapshot | None:
        return self._snapshot

    def set_filter(self, mode: str, search: str | None = None) -> None:
        self._filter = mode
        if search is not None:
            self._search = search.strip().upper()
        self._rebuild()

    def set_search(self, text: str) -> None:
        self._search = text.strip().upper()
        self._rebuild()

    @property
    def show_stop_changes(self) -> bool:
        return self._show_stops

    def set_show_stop_changes(self, show: bool) -> None:
        """Stop changes as their own child rows (default), or only in the BUY row's tooltip."""
        if show != self._show_stops:
            self._show_stops = show
            self._rebuild()

    def total_positions(self) -> int:
        return len(self._snapshot.positions) if self._snapshot else 0

    def _visible_positions(self) -> list[PositionView]:
        snap = self._snapshot
        if snap is None:
            return []
        out = []
        for pv in snap.positions:
            if self._search and self._search not in pv.symbol:
                continue
            if self._filter != "all" and pv.is_closed != (self._filter == "closed"):
                continue
            out.append(pv)
        return out

    def _rebuild(self) -> None:
        self.beginResetModel()
        pvs = self._visible_positions()
        if self._sort is not None:
            col, order = self._sort
            pvs = self._sorted(pvs, col, order, self._action_order())
        self._nodes = []
        for i, pv in enumerate(pvs):
            node = _Node("position", pv, i)
            items: list[tuple[tuple, _Node]] = []
            for t in pv.position.trades:
                items.append(((t.trade_date, 0 if t.side == Side.BUY else 1, t.id or 0),
                              _Node("trade", pv, 0, trade=t, parent=node)))
            if self._show_stops:  # after the same day's trades: a ladder raise follows its sale
                for lot in pv.position.lots:
                    for sc in lot.stops:
                        items.append(((sc.effective_date, 2, sc.id or 0),
                                      _Node("stop", pv, 0, stop=sc, parent=node)))
            items.sort(key=lambda x: x[0])
            for j, (_, child) in enumerate(items):
                child.row = j
                node.children.append(child)
            seq = _number_events(pv)
            for child in node.children:
                child.seq = seq.get(_event_key(child), 0)
            self._nodes.append(node)
        self.endResetModel()

    # ---------------------------------------------------------------- Qt model API
    def index(self, row: int, column: int, parent: QModelIndex | QPersistentModelIndex = QModelIndex()) -> QModelIndex:  # noqa: B008
        if not self.hasIndex(row, column, parent):
            return QModelIndex()
        if not parent.isValid():
            return self.createIndex(row, column, self._nodes[row])
        pnode: _Node = parent.internalPointer()
        if pnode.kind != "position" or row >= len(pnode.children):
            return QModelIndex()
        return self.createIndex(row, column, pnode.children[row])

    def parent(self, index: QModelIndex | QPersistentModelIndex = QModelIndex()) -> QModelIndex:  # type: ignore[override]  # noqa: B008
        if not index.isValid():
            return QModelIndex()
        node: _Node = index.internalPointer()
        if node.parent is None:
            return QModelIndex()
        return self.createIndex(node.parent.row, 0, node.parent)

    def rowCount(self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()) -> int:  # noqa: N802, B008
        if not parent.isValid():
            return len(self._nodes)
        if parent.column() != 0:
            return 0
        node: _Node = parent.internalPointer()
        return len(node.children) if node.kind == "position" else 0

    def columnCount(self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()) -> int:  # noqa: N802, B008
        return len(COLUMNS)

    def flags(self, index):
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable

    def headerData(self, section: int, orientation, role=Qt.ItemDataRole.DisplayRole):  # noqa: N802
        if orientation != Qt.Orientation.Horizontal:
            return None
        col = COLUMNS[section]
        if role == Qt.ItemDataRole.DisplayRole:
            return col.title
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return _align(col.align)
        if role == Qt.ItemDataRole.ToolTipRole and col.tooltip:
            return col.tooltip
        return None

    def data(self, index: QModelIndex | QPersistentModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        node: _Node = index.internalPointer()
        col = COLUMNS[index.column()]
        if role == NODE_ROLE:
            return node
        if role == ROW_STATE_ROLE:
            return self._row_state(node)
        if node.kind != "position":
            if role == CELL_ROLE:
                return child_cell(node, col.key)
            if role == Qt.ItemDataRole.DisplayRole:
                return child_cell(node, col.key).text
            if role == Qt.ItemDataRole.TextAlignmentRole:
                return _align(col.align)
            if role == Qt.ItemDataRole.ToolTipRole:
                return child_tooltip(node, self._snapshot.basis if self._snapshot else None)
            return None
        if role == CELL_ROLE:
            return self._cell(node.pv, col.key)
        if role == Qt.ItemDataRole.DisplayRole:
            return self._cell(node.pv, col.key).text
        if role == SORT_ROLE:
            return self._sort_value_for(node.pv, col.key)
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return _align(col.align)
        if role == Qt.ItemDataRole.ToolTipRole:
            return self._tooltip(node.pv, col.key)
        return None

    def sort(self, column: int, order: Qt.SortOrder = Qt.SortOrder.AscendingOrder) -> None:
        self._sort = (column, order)
        self._rebuild()

    @staticmethod
    def _sorted(pvs: list[PositionView], column: int, order: Qt.SortOrder, divs: dict | None = None
                ) -> list[PositionView]:
        key = COLUMNS[column].key
        present = [p for p in pvs if PositionsTreeModel._sort_value(p, key, divs) is not None]
        missing = [p for p in pvs if PositionsTreeModel._sort_value(p, key, divs) is None]
        present.sort(key=lambda p: PositionsTreeModel._sort_value(p, key, divs),
                     reverse=order == Qt.SortOrder.DescendingOrder)
        return present + missing

    # ---------------------------------------------------------------- helpers
    def position_index(self, key: str) -> QModelIndex:
        for n in self._nodes:
            if n.pv.key == key:
                return self.index(n.row, 0)
        return QModelIndex()

    def position_keys(self) -> list[str]:
        return [n.pv.key for n in self._nodes]

    def node(self, index: QModelIndex) -> _Node | None:
        return index.internalPointer() if index.isValid() else None

    def _row_state(self, node: _Node) -> str | None:
        if node.kind != "position":
            return "child"
        pv = node.pv
        if pv.status == "STOP_HIT":
            return "stop_hit"
        if pv.is_closed:
            return "closed"
        if actionable(self.attention.get(pv.key, ())):
            return "action"
        return None

    def row_attention(self, pv: PositionView) -> RowAttention | None:
        from .attention import stop_hit_text

        return row_attention(self.attention.get(pv.key, ()), lambda hits: stop_hit_text(hits, pv.is_short))

    def _action_order(self) -> dict[str, tuple]:
        """Position key → how its Action cell sorts (most urgent first)."""
        out = {}
        for key, items in self.attention.items():
            acts = actionable(items)
            if key is not None and acts:
                out[key] = (acts[0].urgency, acts[0].sort)
        return out

    def _sort_value_for(self, pv: PositionView, key: str):
        return self._sort_value(pv, key, self._action_order())

    @staticmethod
    def _sort_value(pv: PositionView, key: str, divs: dict | None = None):
        divs = divs or {}
        closed = pv.is_closed  # closed rows show a dash for these, so they sort with the blanks
        stop_pct = pv.stop_distance[0]
        tgt_pct = pv.target_distance[0]
        return {
            "symbol": pv.symbol,
            "sector": pv.market.sector or "",
            "status": "CLOSED" if closed else "OPEN",
            "strategy": f"{pv.position.strategy or ''} {pv.position.timeframe or ''} {pv.position.exit_plan or ''}",
            "shares": pv.open_shares,
            "avg_entry": pv.position.avg_entry,
            "last": pv.last,
            "day_pct": None if closed else pv.day_pct,
            "mkt_value": None if closed else pv.market_value,
            "pct_port": pv.pct_of_portfolio,
            "stop": stop_pct,
            "target": tgt_pct,
            "r_now": pv.current_r,
            "unreal": None if closed else pv.unrealized_pl,
            "real": pv.realized_pl,
            "total": pv.total_pl,
            "open_risk": None if closed else pv.open_risk,
            "earnings": None if closed else pv.market.next_earnings,
            "div_yield": pv.market.div_yield,
            "days": pv.days_held,
            "action": divs.get(pv.key),
        }[key]

    def _cell(self, pv: PositionView, key: str) -> Cell:
        closed = pv.is_closed
        if key == "symbol":
            return Cell(pv.symbol, "symbol", badge="short" if pv.is_short else None)
        if key == "sector":
            return Cell(pv.market.sector or fmt.DASH, "muted")
        if key == "status":
            if pv.last is None and not closed and self.flag_missing_prices:
                return Cell("No price", "status", badge="stale")
            # A hit stop stays Open here: the red row tint and the Stop column's chip carry the warning
            if closed:
                return Cell("Closed", "status", badge="closed")
            return Cell("Open", "status", badge="open")
        if key == "strategy":
            parts = [p for p in (pv.position.strategy, pv.position.timeframe, pv.position.exit_plan) if p]
            return Cell(" · ".join(parts) if parts else fmt.DASH, "muted")
        if key == "shares":
            if closed:
                return Cell(f"0 / {fmt.shares(pv.position.original_shares)}", "num", "faint")
            return Cell(f"{fmt.shares(pv.open_shares)} / {fmt.shares(pv.position.original_shares)}", "num")
        if key == "avg_entry":
            return Cell(fmt.price(pv.position.avg_entry), "num")
        if key == "last":
            return Cell(fmt.price(pv.last), "last", badge="manual" if pv.market.is_manual else None)
        if key == "day_pct":
            v = None if closed else pv.day_pct
            return Cell(fmt.signed_pct(v), "signed", _signed_tone(v))
        if key == "mkt_value":
            return Cell(fmt.DASH if closed else fmt.money(pv.market_value), "num")
        if key == "pct_port":
            return Cell(fmt.pct(pv.pct_of_portfolio), "num")
        if key == "stop":
            if closed or pv.stop is None:
                return Cell(fmt.DASH, "num", "faint")
            pct, _r = pv.stop_distance
            near = any(i.kind == Kind.NEAR_STOP for i in self.attention.get(pv.key, ()))
            state = "hit" if pv.stop_hit else "near" if near else "normal"
            sub = fmt.signed_pct(pct) if pct is not None else ""
            return Cell(fmt.price(pv.stop), "pill", sub=sub, state=state, data="stop")
        if key == "target":
            if closed or pv.next_target is None:
                return Cell(fmt.DASH, "num", "faint")
            pct, _r = pv.target_distance
            if pv.target_pending:  # past the target intraday: say so in words as well as the solid fill
                return Cell(fmt.price(pv.next_target), "pill", sub=f"{fmt.pct(abs(pct))} {_past(pv)}"
                            if pct is not None else "", state="pending", data="target")
            sub = fmt.signed_pct(pct) if pct is not None else ""
            return Cell(fmt.price(pv.next_target), "pill", sub=sub, data="target")
        if key == "r_now":
            v = pv.current_r
            return Cell(fmt.r_mult(v), "signed", _signed_tone(v))
        if key == "unreal":
            v = None if closed else pv.unrealized_pl
            return Cell(fmt.signed_money(v), "signed", _signed_tone(v))
        if key == "real":
            v = pv.realized_pl if pv.realized_pl != 0 or closed else None
            return Cell(fmt.signed_money(v), "signed", _signed_tone(v))
        if key == "total":
            v = pv.total_pl
            return Cell(fmt.signed_money(v), "signed", _signed_tone(v))
        if key == "open_risk":
            return Cell(fmt.DASH if closed else fmt.money(pv.open_risk), "num", "faint" if closed else None)
        if key == "earnings":
            d = pv.market.next_earnings
            if d is None or closed:
                return Cell(fmt.DASH, "muted")
            days = pv.earnings_soon_days
            if days is not None and 0 <= days <= self.earnings_days:
                return Cell(f"Earnings {fmt.month_day(d)}", "earnings", badge="earnings")
            return Cell(fmt.short_date(d), "muted")
        if key == "div_yield":
            return Cell(fmt.pct(pv.market.div_yield, 2), "num")
        if key == "days":
            return Cell(str(pv.days_held) if pv.days_held is not None else fmt.DASH, "num")
        if key == "action":
            ra = self.row_attention(pv)
            if ra is None:
                return Cell("", "action")
            return Cell(ra.text, "action", badge=action_badge(ra.top), data=ra)
        return Cell("")

    def _tooltip(self, pv: PositionView, key: str) -> str | None:
        if key == "symbol":
            name = pv.market.name
            tip = f"{pv.symbol} — {name}" if name else pv.symbol
            if pv.is_short:
                tip += ("\nShort position: it gains when the price falls. Mkt value is negative (what buying the "
                        "shares back would cost); the stop is above the price and the targets below it.")
            return tip
        if key == "sector":
            if pv.market.sector_manual:
                return f"{pv.market.sector} (set manually) — double-click to change"
            return (f"{pv.market.sector} — double-click to change" if pv.market.sector
                    else "No sector yet — double-click to enter one")
        if key == "day_pct" and pv.is_short and not pv.is_closed and pv.day_pct:
            moved = "fell" if pv.day_pct < 0 else "rose"
            return (f"{pv.symbol} {moved} {fmt.pct(abs(pv.day_pct), 1)} today: "
                    f"{'a gain' if pv.day_pct < 0 else 'a loss'} for this short")
        if key == "last" and pv.market.is_manual:
            return "Manual price override"
        if key in ("status", "last") and pv.last is None and not pv.is_closed:
            return (f"No price for {pv.symbol}. Yahoo Finance may spell it differently (BRK-B, not BRK.B): "
                    "double-click to find its symbol.")
        if key == "action" and actionable(self.attention.get(pv.key, ())):
            names = {lv.lot.id: f"lot #{lv.lot.no}" for lv in pv.lot_views}
            return "\n".join(f"{i.text}" + (f" ({names[i.lot_id]})" if i.lot_id in names else "")
                             + (f" · {i.detail}" if i.detail else "")
                             for i in actionable(self.attention.get(pv.key, ())))
        if key == "stop" and pv.stop_view is not None:
            lv = pv.stop_view
            return (f"Current stop {fmt.price(lv.lot.current_stop)} (lot #{lv.lot.no})\n"
                    f"Ladder stop {fmt.price(lv.state.ladder_stop)} at {lv.state.reached.name}")
        if key == "target" and pv.target_view is not None:
            lv = pv.target_view
            st = lv.state
            action_px = fmt.price(lv.lot.ladder.trigger(st.next_milestone))
            text = (f"Next target {st.next_r}R ({fmt.price(st.next_target)}) — lot #{lv.lot.no}, "
                    f"{lv.lot.exit_plan} plan\nNext action at {st.next_milestone.label} ({action_px})")
            if pv.target_pending:
                text = (f"{pv.symbol} is {_past(pv)} {fmt.price(st.next_target)} today. Targets count on the close: "
                        f"if it closes at or {_past(pv)} it, {st.next_r}R is reached.\n" + text)
            return text
        return None


def _past(pv: PositionView) -> str:
    """Which side of a target is past it: above for a long, below for a short."""
    return "below" if pv.is_short else "above"


def _align(a: str) -> Qt.AlignmentFlag:
    h = {"l": Qt.AlignmentFlag.AlignLeft, "r": Qt.AlignmentFlag.AlignRight, "c": Qt.AlignmentFlag.AlignHCenter}[a]
    return h | Qt.AlignmentFlag.AlignVCenter


def _lot_view(node: _Node, lot_id: int | None):
    return next((lv for lv in node.pv.lot_views if lv.lot.id == lot_id), None)


def _stop_lot(node: _Node):
    """(lot, the stop before this change) for a stop-change row."""
    sc = node.stop
    assert sc is not None
    lot = next((lot for lot in node.pv.position.lots if lot.id == sc.lot_id), None)
    if lot is None:
        return None, None
    ordered = sorted(lot.stops, key=lambda x: (x.effective_date, x.id or 0))
    i = next((i for i, x in enumerate(ordered) if x is sc or (x.id is not None and x.id == sc.id)), 0)
    return lot, ordered[i - 1].stop if i > 0 else lot.initial_stop


def stop_cell(node: _Node, key: str) -> Cell:
    """Cell for a stop-change row: date, STOP #lot, the new stop under Stop, and where it came from."""
    sc = node.stop
    assert sc is not None
    lot, prev = _stop_lot(node)
    arrow = "▲" if prev is None or sc.stop >= prev else "▼"
    how = "ladder" if sc.reason == StopReason.LADDER_CONFIRMED else "manual"
    latest = lot is not None and max(lot.stops, key=lambda x: (x.effective_date, x.id or 0)) is sc
    in_effect = latest and not lot.is_closed  # type: ignore[union-attr]
    cells = {
        "symbol": Cell(fmt.short_date(sc.effective_date), "num", "muted"),
        "sector": Cell(f"{arrow} STOP  #{node.seq or '?'}", "side", "stop"),
        "status": Cell(f"lot #{lot.no if lot else '?'}", "muted"),
        "strategy": Cell(f"from {fmt.price(prev)} · {how}" if prev is not None else how, "muted", italic=True),
        # reading down the Stop column gives the stop's history; only the one in effect is in the stop colour
        "stop": Cell(fmt.price(sc.stop), "num", "stop" if in_effect else "muted"),
    }
    return cells.get(key, Cell("", "text"))


def _open_label(t: Trade, node: _Node) -> str:
    """▲ BUY #n, ▲ SPIN-OFF #n or ▼ SHORT #n: a short sale's arrow points down, as a sale's does."""
    if t.is_short:
        return f"▼ SHORT  #{node.seq or '?'}"
    return f"▲ {'SPIN-OFF' if t.spinoff_of else 'BUY'}  #{node.seq or '?'}"


def child_cell(node: _Node, key: str) -> Cell:
    """Cell for a child row: each value sits under the column whose heading it matches.
    Stop changes are rows too (unless hidden in the View menu); the BUY row's tooltip also lists them."""
    if node.kind == "stop":
        return stop_cell(node, key)
    empty = Cell("", "text")
    t = node.trade
    assert t is not None
    note = Cell("✎ " + t.notes.splitlines()[0][:80], "muted", "faint") if t.notes else empty
    if t.side == Side.BUY:
        lv = _lot_view(node, t.id)
        lot = lv.lot if lv else None
        closed = lot is None or lot.is_closed
        unreal = None if closed or lv is None else lv.unrealized_pl
        r_now = None if lv is None else lv.current_r
        cells = {
            "symbol": Cell(fmt.short_date(t.trade_date), "num", "muted"),
            "sector": Cell(_open_label(t, node), "side", "negative" if t.is_short else "positive"),
            "status": Cell(f"lot #{lot.no if lot else '?'}", "muted"),
            "strategy": Cell(" · ".join(x for x in (t.strategy, t.timeframe, lot.exit_plan if lot else None) if x)
                             or fmt.DASH, "muted"),
            "shares": Cell(fmt.shares(t.shares), "num"),  # shares bought in this transaction
            "avg_entry": Cell(fmt.price(lot.entry if lot else t.price), "num"),  # after a spin-off: its prices
            # the initial stop: later stops are on the STOP rows below, the current one on the position row
            "stop": Cell(fmt.price(lot.initial_stop if lot else t.initial_stop), "num", "faint" if closed else "muted"),
            "r_now": Cell(fmt.r_mult(r_now) if r_now is not None else "", "signed", _signed_tone(r_now)),
            "unreal": Cell(fmt.signed_money(unreal) if unreal is not None else "", "signed", _signed_tone(unreal)),
            "open_risk": Cell(fmt.money(lv.open_risk) if lv is not None and not closed else "", "num"),
            "days": Cell(str((node.pv.today - t.trade_date).days) if node.pv.today and not closed else "", "num",
                         "muted"),
            "action": note,
        }
        return cells.get(key, empty)
    lv = _lot_view(node, t.lot_id)
    lot = lv.lot if lv else None
    # a spin-off cuts the entry from its date
    pl = lot.direction * t.shares * (t.price - lot.entry_at(t.trade_date)) if lot else None
    rr = pl / (lot.shares * lot.r_at(t.trade_date)) if lot is not None and pl is not None else None
    cells = {
        "symbol": Cell(fmt.short_date(t.trade_date), "num", "muted"),
        "sector": Cell(f"{'▲' if t.is_short else '▼'} {t.label}  #{node.seq or '?'}", "side",
                       "positive" if t.is_short else "negative"),
        "status": (Cell("Stop-out", "status", badge="negative") if t.is_stop_out
                   else Cell(f"lot #{lot.no if lot else '?'}", "muted")),
        "shares": Cell(fmt.shares(t.shares), "num"),
        "last": Cell(fmt.price(t.price), "num"),
        "r_now": Cell(fmt.r_mult(rr), "signed", _signed_tone(rr)),
        "real": Cell(fmt.signed_money(pl), "signed", _signed_tone(pl)),
        "action": note,
    }
    return cells.get(key, empty)


def _stop_history(lv) -> str:
    if lv is None:
        return ""
    lines = [f"\nStop → {fmt.price(sc.stop)} on {fmt.short_date(sc.effective_date)}"
             f" ({'ladder' if sc.reason == StopReason.LADDER_CONFIRMED else 'manual'})"
             for sc in sorted(lv.lot.stops, key=lambda x: (x.effective_date, x.id or 0))]
    return "".join(lines)


def child_tooltip(node: _Node, basis=None) -> str | None:
    tip = _child_tooltip(node)
    t = node.trade
    if tip and t is not None and basis is not None:
        e = basis.as_entered(t)
        if (e.shares, e.price) != (t.shares, t.price):
            tip += f"\nEntered as {fmt.shares(e.shares)} @ {fmt.price(e.price)} · shown in post-split shares"
    return tip


def _stop_tooltip(node: _Node) -> str:
    sc = node.stop
    assert sc is not None
    lot, prev = _stop_lot(node)
    how = "confirmed from the ladder" if sc.reason == StopReason.LADDER_CONFIRMED else "set by hand"
    tip = (f"{node.pv.symbol} STOP #{node.seq or '?'} for lot #{lot.no if lot else '?'}: "
           f"{fmt.price(prev) if prev is not None else '?'} → {fmt.price(sc.stop)} "
           f"on {fmt.short_date(sc.effective_date)} ({how})")
    if lot is not None and lot.r:
        locked = lot.direction * (sc.stop - lot.entry) / lot.r
        if locked == 0:
            tip += "\nAt break-even: the shares still held can no longer lose"
        elif locked > 0:
            tip += f"\nLocks in {fmt.r_mult(locked)} on the shares still held"
        else:
            tip += f"\nStill risks {fmt.r_mult(locked)} on the shares still held"
    return tip


def _child_tooltip(node: _Node) -> str | None:
    if node.kind == "stop":
        return _stop_tooltip(node)
    t = node.trade
    if t is None:
        return None
    lv = _lot_view(node, t.id if t.side == Side.BUY else t.lot_id)
    lot_no = lv.lot.no if lv else "?"
    if t.side == Side.BUY and t.initial_stop is not None:
        r = t.sign * (t.price - t.initial_stop)
        lot = lv.lot if lv else None
        spun = ""
        if lot is not None and lot.basis_cuts:
            spun = (f"\nAfter the spin-off{'s' if len(lot.basis_cuts) > 1 else ''} on "
                    + ", ".join(fmt.short_date(on) for on, _p, _n in lot.basis_cuts)
                    + f": entry {fmt.price(lot.entry)}, initial stop {fmt.price(lot.initial_stop)}, "
                    f"R/share {fmt.price(lot.r)} (×{lot.scale:.4f}); initial risk now {fmt.money(lot.risk_dollars)}")
        kind = "SHORT" if t.is_short else "SPIN-OFF" if t.spinoff_of else "BUY"
        return (f"{t.symbol} {kind} #{node.seq or '?'} (lot #{lot_no}): "
                f"{fmt.shares(t.shares)} @ {fmt.price(t.price)}\n"
                f"Initial stop {fmt.price(t.initial_stop)}"
                f" · R/share {fmt.price(r)} · initial risk {fmt.money(r * t.shares)}" + spun
                + _stop_history(lv) + (f"\n{t.notes}" if t.notes else ""))
    if t.side == Side.SELL:
        return (f"{t.symbol} {t.label} #{node.seq or '?'}{' (stop-out)' if t.is_stop_out else ''}: "
                f"{fmt.shares(t.shares)} @ {fmt.price(t.price)} {'for' if t.is_short else 'from'} lot #{lot_no}"
                + (f"\n{t.notes}" if t.notes else ""))
    return None


def lot_label(lot, today: date | None = None) -> str:
    rem = lot.remaining
    return (f"#{lot.no} · {fmt.short_date(lot.entry_date)} · {fmt.shares(rem)} rem · "
            f"@ {fmt.price(lot.entry)} · R {fmt.price(lot.r)}")


__all__ = [
    "CELL_ROLE",
    "COLUMNS",
    "COL_INDEX",
    "NODE_ROLE",
    "ROW_STATE_ROLE",
    "SORT_ROLE",
    "ZERO",
    "Cell",
    "PositionsTreeModel",
    "action_badge",
    "child_cell",
    "dividend_text",
    "lot_label",
]
