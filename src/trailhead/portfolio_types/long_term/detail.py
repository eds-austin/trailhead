"""Long-term detail pane: candle chart (average cost, optional stop / target, trades, dividend ex-dates) beside a
holding card (value, return, income, open lots). Same layout as the Stock Trading pane, without the R ladder."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from ...context import AppContext
from ...core.holdings import HoldingsSnapshot, HoldingView
from ...core.metals import display_symbol
from ...ui import format as fmt
from ...ui import theme
from ...ui.charts.candle_chart import CandleChart, ChartLevels, TradeMarker
from ...ui.theme import tokens
from ...ui.widgets.common import icon_button, label
from ...ui.widgets.pill import LevelPill

CHART_DAYS = 730  # two years of bars; the chart opens on the last ~6 months and scrolls back


def chart_start(h: HoldingView, today: date) -> date:
    end = h.position.close_date or today
    return max(h.position.open_date - timedelta(days=45), end - timedelta(days=CHART_DAYS))


def _tone(v: Decimal | None) -> str | None:
    if v is None or v == 0:
        return None
    return "positive" if v > 0 else "negative"


def _signed(money: Decimal | None, pct: Decimal | None = None) -> str:
    if money is None:
        return fmt.DASH
    return fmt.signed_money(money) + (f"  {fmt.signed_pct(pct)}" if pct is not None else "")


class HoldingCard(QFrame):
    def __init__(self, h: HoldingView, near_pct: Decimal):
        super().__init__()
        self.setProperty("role", "ladder-card")
        v = QVBoxLayout(self)
        v.setContentsMargins(tokens.SPACE[3], tokens.SPACE[3], tokens.SPACE[3], tokens.SPACE[3])
        v.setSpacing(tokens.SPACE[2])

        head = QHBoxLayout()
        t = QLabel("Sold" if h.is_closed else f"{fmt.shares(h.open_shares)} sh")
        t.setFont(theme.font("body_strong"))
        head.addWidget(t)
        since = f"since {fmt.short_date(h.position.open_date)}"
        if h.days_held is not None:
            yrs = Decimal(h.days_held) / Decimal("365.25")
            since += f" · {yrs:.1f} yr" if yrs >= 1 else f" · {h.days_held} d"
        head.addWidget(label(since, role="muted", font_token="num"))
        head.addStretch(1)
        v.addLayout(head)

        if not h.is_closed and (h.stop is not None or h.target is not None):
            pills = QHBoxLayout()
            pills.setSpacing(tokens.SPACE[2])
            if h.stop is not None:
                near = h.last is not None and h.last <= h.stop * (1 + near_pct)
                pills.addWidget(LevelPill("stop", fmt.price(h.stop), "stop",
                                          "hit" if h.stop_hit else "near" if near else "normal"))
            if h.target is not None:
                pills.addWidget(LevelPill("target", fmt.price(h.target), "target"))
            pills.addStretch(1)
            v.addLayout(pills)

        rows: list[tuple[str, str, str | None]] = []
        if not h.is_closed:
            rows += [
                ("Avg cost", fmt.price(h.avg_cost), None),
                ("Cost basis", fmt.money(h.cost_basis), None),
                ("Market value", fmt.money(h.market_value) if h.last is not None else fmt.DASH, None),
                ("Unrealized", _signed(h.unrealized_pl, h.unrealized_pct), _tone(h.unrealized_pl)),
            ]
        rows += [
            ("Realized", _signed(h.realized_pl), _tone(h.realized_pl)),
            ("Dividends", fmt.money(h.dividends), None),
            ("Total return", _signed(h.total_return, h.total_return_pct), _tone(h.total_return)),
        ]
        if not h.is_closed and h.est_income:
            rows.append(("Est. income / yr", fmt.money(h.est_income), None))
            rows.append(("Yield · on cost", f"{fmt.pct(h.div_yield)} · {fmt.pct(h.yield_on_cost)}", None))
            nd = h.next_dividend
            if nd is not None and nd.date is not None:
                what = "ex" if nd.ex_date and nd.date == nd.ex_date else "pay"
                rows.append(("Next dividend", f"{fmt.month_day(nd.date)} {what}"
                             + (f" · {fmt.price(nd.per_share)}" if nd.per_share else "")
                             + (" est." if nd.estimated else ""), None))
        grid = QGridLayout()
        grid.setHorizontalSpacing(tokens.SPACE[3])
        grid.setVerticalSpacing(tokens.SPACE[1])
        for r, (name, value, tone) in enumerate(rows):
            grid.addWidget(label(name, role="muted"), r, 0)
            val = label(value, font_token="num", tone=tone)
            val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            grid.addWidget(val, r, 1)
        grid.setColumnStretch(1, 1)
        v.addLayout(grid)

        lots = [lot for lot in h.lots if not lot.is_closed]
        if lots:
            v.addSpacing(tokens.SPACE[1])
            v.addWidget(label(f"OPEN LOTS · {len(lots)}", role="caption"))
            shown = lots if len(lots) <= 8 else lots[-8:]
            for lot in shown:
                kind = "DRIP" if lot.buy.drip else "SPIN-OFF" if lot.buy.spinoff_of else ""
                row = QHBoxLayout()
                row.setSpacing(tokens.SPACE[2])
                row.addWidget(label(fmt.short_date(lot.entry_date), font_token="num", role="muted"))
                row.addWidget(label(f"{fmt.shares(lot.remaining)} @ {fmt.price(lot.entry)}", font_token="num"))
                row.addStretch(1)
                if kind:
                    row.addWidget(label(kind, role="caption"))
                v.addLayout(row)
            if len(lots) > len(shown):
                v.addWidget(label(f"+ {len(lots) - len(shown)} earlier lots in the table", role="muted"))


class HoldingDetailPane(QFrame):
    close_requested = Signal()

    def __init__(self, ctx: AppContext, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.setProperty("role", "panel")
        self.h: HoldingView | None = None
        self.snap: HoldingsSnapshot | None = None
        v = QVBoxLayout(self)
        v.setContentsMargins(tokens.SPACE[4], tokens.SPACE[3], tokens.SPACE[3], tokens.SPACE[3])
        v.setSpacing(tokens.SPACE[2])
        head = QHBoxLayout()
        self.title = QLabel("Select a holding")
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
        self.cards_scroll.setFixedWidth(392)  # as Stock Trading's ladder cards
        self.cards_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body.addWidget(self.cards_scroll)
        v.addLayout(body, 1)
        self._fetching: set[str] = set()

    def show_holding(self, h: HoldingView | None, snap: HoldingsSnapshot | None) -> None:
        self.h, self.snap = h, snap
        if h is None:
            self.title.setText("Select a holding")
            self.subtitle.setText("")
            self.chart.clear()
            self._set_card(None)
            return
        self.title.setText(display_symbol(h.symbol))
        self.subtitle.setText(" · ".join(x for x in (h.market.name, h.market.sector) if x))
        self._draw_chart()
        near = Decimal(str(self.ctx.setting("alerts.near_stop_pct") or 0.02))
        self._set_card(HoldingCard(h, near))

    def _set_card(self, card: QWidget | None) -> None:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, tokens.SPACE[1], 0)
        v.setSpacing(tokens.SPACE[2])
        if card is not None:
            v.addWidget(card)
        v.addStretch(1)
        self.cards_scroll.setWidget(w)

    def _draw_chart(self) -> None:
        from ...core.spinoffs import restore_bars

        h = self.h
        if h is None:
            return
        today = self.ctx.today()
        end = h.position.close_date or today
        start = chart_start(h, today)
        bars = self.ctx.repos.market.bars(h.symbol, start, end + timedelta(days=10))
        want = max(h.position.open_date, start + timedelta(days=10))
        if (not bars or bars[0].date > want) and self.ctx.market is not None and h.symbol not in self._fetching:
            self._fetching.add(h.symbol)
            self.loading.setText("Loading history…")
            sym = h.symbol
            self.ctx.market.fetch_history(sym, start, lambda res, s=sym: self._fetched(s, res))
        spinoffs = self.ctx.repos.spinoffs.list(self.snap.portfolio.id) if self.snap is not None else []  # type: ignore[arg-type]
        bars = restore_bars(bars, h.symbol, spinoffs)  # real prices, like the trades
        levels = ChartLevels(entry_label="Avg cost")
        if not h.is_closed:
            levels.entry = h.avg_cost
            levels.stop = h.stop
            levels.target = h.target
        markers = []
        for t in h.position.trades:
            if t.trade_date < start:
                continue
            what = "DRIP" if t.drip else "SPIN-OFF" if t.spinoff_of else t.side.value
            markers.append(TradeMarker(t.trade_date, t.side.value, t.price,
                                       f"{what} {fmt.shares(t.shares)} @ {fmt.price(t.price)}"))
        divs = [d.ex_date for d in self.ctx.repos.market.dividends([h.symbol], start)]
        self.chart.set_data(display_symbol(h.symbol), bars, levels, markers,
                            h.market.next_earnings if not h.is_closed else None, divs)

    def _fetched(self, symbol: str, result) -> None:
        self._fetching.discard(symbol)
        if not self.isVisible():
            return
        self.loading.setText("" if not isinstance(result, Exception) else "History unavailable")
        if self.h is not None and self.h.symbol == symbol and not isinstance(result, Exception):
            self._draw_chart()
