"""Detail pane (PLAN §7.4): candle chart with level lines + one ladder card per open lot."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from ...context import AppContext
from ...core.attention import AttentionItem, Kind, Urgency, actionable
from ...core.money import cents
from ...core.price_basis import View
from ...core.r_engine import ActionKind
from ...core.snapshot import LotView, PortfolioSnapshot, PositionView
from ...ui import format as fmt
from ...ui import theme
from ...ui.charts.candle_chart import CandleChart, ChartLevels, TradeMarker
from ...ui.theme import tokens
from ...ui.widgets.badge import Badge
from ...ui.widgets.common import button, icon_button, label
from ...ui.widgets.pill import LevelPill

WEEKLY_WARMUP = timedelta(days=130)  # ~18 weeks before the visible bars, so the 18-week SMA spans the chart
LADDER_KS = ["-1", "-0.5", "0", "1", "2", "3", "6", "9", "12", "15", "18"]


class LadderCard(QFrame):
    confirm = Signal(int)  # lot id
    record_sell = Signal(int)

    def __init__(self, lv: LotView, items: list[AttentionItem]):
        """`items`: the portfolio's attention items for this lot."""
        super().__init__()
        self.setProperty("role", "ladder-card")
        p = theme.palette()
        lot, st = lv.lot, lv.state
        verb = "cover" if lot.is_short else "sell"
        v = QVBoxLayout(self)
        v.setContentsMargins(tokens.SPACE[3], tokens.SPACE[3], tokens.SPACE[3], tokens.SPACE[3])
        v.setSpacing(tokens.SPACE[1] + 2)
        # Two lines: on one, the header is wider than the card column (fixed in DetailPane) and gets cut off.
        head = QHBoxLayout()
        t = QLabel(f"Lot #{lot.no}")
        t.setFont(theme.font("body_strong"))
        head.addWidget(t)
        head.addWidget(label(fmt.short_date(lot.entry_date), role="muted", font_token="num"))
        head.addStretch(1)
        head.addWidget(label(f"{lot.exit_plan} · R {fmt.price(lot.r)}", role="muted", font_token="num"))
        v.addLayout(head)
        v.addWidget(label(f"{fmt.shares(lv.remaining)}/{fmt.shares(lot.shares)} sh @ {fmt.price(lot.entry)}",
                          role="muted", font_token="num"))

        pills = QHBoxLayout()
        pills.setSpacing(tokens.SPACE[2])
        near = any(i.kind == Kind.NEAR_STOP for i in items)
        stop_state = "hit" if lv.stop_hit else "near" if near else "normal"
        pills.addWidget(LevelPill("stop", fmt.price(lot.current_stop), "current", stop_state))
        pills.addWidget(LevelPill("target", fmt.price(st.next_target), f"{st.next_r}R"))
        if lot.is_short:  # the header row has no room to spare
            pills.addWidget(Badge("Short", "short"))
        pills.addStretch(1)
        if lv.current_r is not None:
            r_lab = label(fmt.r_mult(lv.current_r), font_token="num",
                          tone="positive" if lv.current_r > 0 else "negative" if lv.current_r < 0 else None)
            pills.addWidget(r_lab)
        v.addLayout(pills)

        lad = lot.ladder
        last_i = max(st.next_milestone.index, 4)
        for i in range(1, last_i + 1):
            m = lad.milestone(i)
            reached = i <= st.reached.index
            is_next = i == st.next_milestone.index
            row = QHBoxLayout()
            row.setSpacing(tokens.SPACE[2])
            mark = QLabel("✓" if reached else "◆" if is_next else "○")
            mark.setFixedWidth(14)
            mark.setStyleSheet(f"color: {p.positive if reached else p.target if is_next else p.text_faint};")
            row.addWidget(mark)
            name = label(f"{m.name}", font_token="num", tone=None if reached or is_next else "faint")
            name.setFixedWidth(34)
            row.addWidget(name)
            trig = lad.trigger(m)
            row.addWidget(label(f"{m.label:>4} {fmt.price(cents(trig))}", font_token="num",
                                tone=None if reached or is_next else "faint"))
            row.addStretch(1)
            parts = []
            if m.tranche:
                parts.append(f"{verb} {fmt.shares(lad.tranche_sizes()[m.tranche - 1])}")
            parts.append(f"→ {fmt.price(cents(lad.stop_for(m)))}")
            row.addWidget(label(" · ".join(parts), role="muted" if reached or is_next else "faint",
                                font_token="caption"))
            v.addLayout(row)

        sold = label(f"{'Covered' if lot.is_short else 'Sold'} {fmt.shares(st.actual_sold)} of "
                     f"{fmt.shares(st.expected_sold)} expected at "
                     f"{st.reached.name} · ladder stop {fmt.price(cents(st.ladder_stop))}", role="muted")
        sold.setFont(theme.font("caption"))
        sold.setWordWrap(True)
        v.addWidget(sold)
        acts = {a.kind: a for a in st.actions}
        if acts:
            row = QHBoxLayout()
            row.setSpacing(tokens.SPACE[2])
            due = actionable(items)
            if due:
                top = due[0]
                row.addWidget(Badge(top.text, "stop_hit" if top.urgency == Urgency.URGENT else "action"))
            row.addStretch(1)
            if ActionKind.RAISE_STOP in acts:
                b = button(f"Confirm {fmt.price(acts[ActionKind.RAISE_STOP].price)}", "primary", size="small")
                b.setStyleSheet(f"background: {p.stop}; color: {p.text_on_accent};")
                b.clicked.connect(lambda: self.confirm.emit(lot.id))
                row.addWidget(b)
            if ActionKind.SELL_TRANCHE in acts or ActionKind.STOP_HIT in acts:
                b = button("Record stop-out" if ActionKind.STOP_HIT in acts else f"Record {verb}",
                           size="small")
                b.clicked.connect(lambda: self.record_sell.emit(lot.id))
                row.addWidget(b)
            v.addLayout(row)


class DetailPane(QFrame):
    close_requested = Signal()
    confirm = Signal(object, int)  # pv, lot id
    record_sell = Signal(object, int)

    def __init__(self, ctx: AppContext, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.setProperty("role", "panel")
        self.pv: PositionView | None = None
        self.snap: PortfolioSnapshot | None = None
        self.attention: list[AttentionItem] = []  # the portfolio's items, set by the tab on reload
        v = QVBoxLayout(self)
        v.setContentsMargins(tokens.SPACE[4], tokens.SPACE[3], tokens.SPACE[3], tokens.SPACE[3])
        v.setSpacing(tokens.SPACE[2])
        head = QHBoxLayout()
        self.title = QLabel("Select a position")
        self.title.setFont(theme.font("title"))
        head.addWidget(self.title)
        self.subtitle = label("", role="muted")
        head.addWidget(self.subtitle)
        head.addStretch(1)
        self.loading = label("", role="caption")
        head.addWidget(self.loading)
        close = icon_button("x", "Hide detail pane", size=16)
        close.clicked.connect(self.close_requested.emit)
        head.addWidget(close)
        v.addLayout(head)
        body = QHBoxLayout()
        body.setSpacing(tokens.SPACE[3])
        self.chart = CandleChart()
        body.addWidget(self.chart, 1)
        self.cards_scroll = QScrollArea()
        self.cards_scroll.setWidgetResizable(True)
        self.cards_scroll.setFixedWidth(392)
        self.cards_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body.addWidget(self.cards_scroll)
        v.addLayout(body, 1)
        self._fetching: set[str] = set()
        self._history_asked: set[str] = set()  # fetched once this session for the weekly SMA's warm-up

    def show_position(self, pv: PositionView | None, snap: PortfolioSnapshot | None) -> None:
        self.pv, self.snap = pv, snap
        if pv is None:
            self.title.setText("Select a position")
            self.subtitle.setText("")
            self.chart.clear()
            self._set_cards([])
            return
        name = pv.market.name or ""
        self.title.setText(pv.symbol)
        self.subtitle.setText(" · ".join(x for x in ("Short" if pv.is_short else None, name, pv.market.sector) if x))
        self._draw_chart()
        self._set_cards([LadderCard(lv, [i for i in self.attention if i.lot_id == lv.lot.id])
                         for lv in pv.open_views])

    def _set_cards(self, cards: list[LadderCard]) -> None:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, tokens.SPACE[1], 0)
        v.setSpacing(tokens.SPACE[2])
        for c in cards:
            c.confirm.connect(lambda lot_id: self.confirm.emit(self.pv, lot_id))
            c.record_sell.connect(lambda lot_id: self.record_sell.emit(self.pv, lot_id))
            v.addWidget(c)
        if not cards and self.pv is not None:
            msg = label("Position closed.\nRealized " + fmt.signed_money(self.pv.realized_pl) + " · " +
                        fmt.r_mult(self.pv.realized_r), role="muted")
            msg.setWordWrap(True)
            v.addWidget(msg)
        v.addStretch(1)
        self.cards_scroll.setWidget(w)

    def _draw_chart(self) -> None:
        pv = self.pv
        if pv is None:
            return
        today = self.ctx.today()
        end = pv.position.close_date or today
        start = min(pv.position.open_date - timedelta(days=45), end - timedelta(days=183)) - WEEKLY_WARMUP
        bars = self.ctx.repos.market.bars(pv.symbol, start, end + timedelta(days=10))
        # the warm-up weeks are asked for once: a young stock has no history that far back
        short = not bars or bars[0].date > pv.position.open_date \
            or (bars[0].date > start + timedelta(days=10) and pv.symbol not in self._history_asked)
        if short and self.ctx.market is not None and pv.symbol not in self._fetching:
            self._fetching.add(pv.symbol)
            self._history_asked.add(pv.symbol)
            self.loading.setText("Loading history…")
            sym = pv.symbol
            self.ctx.market.fetch_history(sym, start, lambda res, s=sym: self._fetched(s, res))
        levels = ChartLevels()
        sv, tv = pv.stop_view, pv.target_view
        lv = sv or tv or (pv.lot_views[0] if pv.lot_views else None)
        if lv is not None:
            lad = lv.lot.ladder
            levels.entry = lv.lot.entry
            levels.ladder = [(f"{k}R", cents(lad.level(Decimal(k)))) for k in LADDER_KS
                             if Decimal(k) <= max(Decimal(6), lv.state.next_milestone.trigger_k or 0,
                                                  Decimal(lv.state.next_r))]
        if not pv.is_closed:
            levels.stop = pv.stop
            levels.target = pv.next_target
        # after a spin-off, the chart is in the parent's post-spin-off prices: earlier bars and trades too
        basis = self.snap.basis if self.snap is not None else None
        if basis is not None:
            bars = basis.bars(View.TRADING, pv.symbol, bars)

        def at(t) -> Decimal:  # a trade's price as the trading-view chart shows that day
            return basis.price_in_view(View.TRADING, pv.symbol, t.trade_date, t.price) if basis else t.price

        # a short sale is drawn as a sale (▼ above the bar), a cover as a buy (▲ below it)
        markers = [TradeMarker(t.trade_date, "BUY" if t.is_buy != t.is_short else "SELL", at(t),
                               f"{t.label} {t.shares}@{t.price}")
                   for t in pv.position.trades]
        divs = [d.ex_date for d in self.ctx.repos.market.dividends([pv.symbol], start)]
        self.chart.set_data(pv.symbol, bars, levels, markers,
                            pv.market.next_earnings if not pv.is_closed else None, divs)

    def _fetched(self, symbol: str, result) -> None:
        self._fetching.discard(symbol)
        if not self.isVisible():  # window closed (or app shutting down) while the fetch ran
            return
        self.loading.setText("" if not isinstance(result, Exception) else "History unavailable")
        if self.pv is not None and self.pv.symbol == symbol and not isinstance(result, Exception):
            self._draw_chart()
