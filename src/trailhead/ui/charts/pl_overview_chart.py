"""Dashboard cumulative P/L: the all-portfolios total (text-coloured, filled green above $0 and red below) and one
line per portfolio in a fixed categorical colour, with a hover crosshair that reads out every line on that day."""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

import pyqtgraph as pg
from PySide6.QtCore import QPointF, Qt
from PySide6.QtWidgets import QLabel

from .. import format as fmt
from .. import theme
from ..theme import tokens
from .base import brush, pen, setup_pg, style_plot, to_ts
from .equity_chart import _MoneyAxis

TOTAL_KEY = "total"


@dataclass
class Series:
    key: str  # TOTAL_KEY or "portfolio:<id>"
    name: str
    color: str
    points: Sequence[tuple[date, Decimal]]


def series_colors(n: int) -> list[str]:
    """Portfolio lines in a fixed order (they never repaint when one is hidden): three categorical slots that stay
    apart from each other and from the near-white total, also for colour-blind readers (checked with the data-viz
    validator: worst CVD ΔE 13.9, normal 16.0). A fourth and later portfolio fold into "Other" (see `fold`)."""
    slots = tokens.PORTFOLIO_SERIES
    return [slots[i] if i < len(slots) else theme.palette().text_muted for i in range(n)]


def extremes(points: Sequence[tuple[date, Decimal]]) -> tuple[tuple[date, Decimal], tuple[date, Decimal]] | None:
    """(high, low) of a curve, the earliest day of each."""
    if not points:
        return None
    hi = max(points, key=lambda p: (p[1], -p[0].toordinal()))
    lo = min(points, key=lambda p: (p[1], p[0].toordinal()))
    return hi, lo


class PLOverviewChart(pg.PlotWidget):
    def __init__(self, parent=None):
        setup_pg()
        super().__init__(parent, axisItems={"bottom": pg.DateAxisItem(), "left": _MoneyAxis("left")})
        p = theme.palette()
        self.setBackground(p.surface)
        plot = self.getPlotItem()
        style_plot(plot)
        plot.getAxis("left").setWidth(56)
        self.setMouseEnabled(x=False, y=False)
        self.zero = pg.InfiniteLine(pos=0, angle=0, movable=False, pen=pen(p.text_faint, 1, Qt.PenStyle.DashLine))
        self.addItem(self.zero)
        self.series: list[Series] = []
        self.items: dict[str, pg.PlotDataItem] = {}
        self.fills: list = []
        self.hidden: set[str] = set()
        self._xs: list[float] = []
        self._days: list[date] = []
        self._values: dict[str, dict[date, Decimal]] = {}
        # hover layer
        self.vline = pg.InfiniteLine(angle=90, movable=False, pen=pen(p.text_faint, 1))
        self.vline.setZValue(5)
        self.addItem(self.vline, ignoreBounds=True)
        self.dots = pg.ScatterPlotItem(size=8, pen=pen(p.surface, 2))  # 2px surface ring on the marks
        self.dots.setZValue(6)
        self.addItem(self.dots, ignoreBounds=True)
        self.tip = QLabel(self)
        self.tip.setTextFormat(Qt.TextFormat.RichText)
        self.tip.setStyleSheet(f"background: {p.surface_3}; border: 1px solid {p.border_strong}; "
                               f"border-radius: {tokens.RADIUS['md']}px; padding: {tokens.SPACE[2]}px; "
                               f"color: {p.text};")
        self.tip.setFont(theme.font("body"))
        self._hide_hover()
        self.scene().sigMouseMoved.connect(self._moved)

    # ------------------------------------------------------------------ data
    def set_series(self, series: list[Series]) -> None:
        p = theme.palette()
        for item in [*self.items.values(), *self.fills]:
            self.removeItem(item)
        self.items, self.fills = {}, []
        self.series = [s for s in series if s.points]
        self._values = {s.key: dict(s.points) for s in self.series}
        self._days = sorted({d for s in self.series for d, _ in s.points})
        self._xs = [to_ts(d) for d in self._days]
        total = next((s for s in self.series if s.key == TOTAL_KEY), None)
        if total is not None:  # gains above $0 in green, losses below in red, at the tint alpha
            xs = [to_ts(d) for d, _ in total.points]
            ys = [float(v) for _, v in total.points]
            # PlotCurveItem: a PlotDataItem without a pen builds no path to fill between
            base = pg.PlotCurveItem(xs, [0.0] * len(xs))
            up = pg.PlotCurveItem(xs, [max(y, 0.0) for y in ys])
            down = pg.PlotCurveItem(xs, [min(y, 0.0) for y in ys])
            for item, color in ((up, p.positive), (down, p.negative)):
                fill = pg.FillBetweenItem(item, base, brush=brush(color, tokens.SOFT_ALPHA))
                self.addItem(fill)
                self.fills.append(fill)
        for s in self.series:  # portfolios first, the total on top
            if s.key == TOTAL_KEY:
                continue
            self._add_line(s, 1.75)
        if total is not None:
            self._add_line(total, 2.5)
        self._apply_hidden()
        self._hide_hover()

    def _add_line(self, s: Series, width: float) -> None:
        item = pg.PlotDataItem([to_ts(d) for d, _ in s.points], [float(v) for _, v in s.points],
                               pen=pen(s.color, width))
        item.setZValue(3 if s.key == TOTAL_KEY else 2)
        self.addItem(item)
        self.items[s.key] = item

    def set_hidden(self, keys: set[str]) -> None:
        self.hidden = set(keys)
        self._apply_hidden()

    def _apply_hidden(self) -> None:
        for key, item in self.items.items():
            item.setVisible(key not in self.hidden)
        for f in self.fills:
            f.setVisible(TOTAL_KEY not in self.hidden)
        self._fit()

    def _fit(self) -> None:
        """x spans the period's days exactly (the fills' bounds would pull in the epoch); y fits the visible lines
        and always shows $0."""
        vb = self.getPlotItem().getViewBox()
        if not self._xs:
            return
        vb.setXRange(self._xs[0], self._xs[-1], padding=0.01)
        ys = [float(v) for s in self.series if s.key not in self.hidden for _, v in s.points] or [0.0]
        lo, hi = min(min(ys), 0.0), max(max(ys), 0.0)
        pad = (hi - lo) * 0.08 or 1.0
        vb.setYRange(lo - pad, hi + pad, padding=0)

    # ------------------------------------------------------------------ hover
    def _hide_hover(self) -> None:
        self.vline.hide()
        self.dots.setData([])
        self.tip.hide()

    def leaveEvent(self, e) -> None:  # noqa: N802
        self._hide_hover()
        super().leaveEvent(e)

    def day_at(self, x: float) -> date | None:
        """The data day nearest to x (a timestamp)."""
        if not self._xs:
            return None
        i = bisect_left(self._xs, x)
        if i >= len(self._xs):
            i = len(self._xs) - 1
        elif i > 0 and x - self._xs[i - 1] < self._xs[i] - x:
            i -= 1
        return self._days[i]

    def values_on(self, d: date) -> list[tuple[Series, Decimal]]:
        """Each visible line's value on day d (carried forward from its last earlier point)."""
        out = []
        for s in self.series:
            if s.key in self.hidden:
                continue
            v = self._values[s.key].get(d)
            if v is None:
                earlier = [pd for pd, _ in s.points if pd <= d]
                if not earlier:
                    continue
                v = self._values[s.key][max(earlier)]
            out.append((s, v))
        total = [x for x in out if x[0].key == TOTAL_KEY]
        return total + sorted((x for x in out if x[0].key != TOTAL_KEY), key=lambda x: -x[1])

    def _moved(self, pos: QPointF) -> None:
        vb = self.getPlotItem().getViewBox()
        if not self._xs or not vb.sceneBoundingRect().contains(pos):
            self._hide_hover()
            return
        d = self.day_at(vb.mapSceneToView(pos).x())
        if d is None:
            return
        rows = self.values_on(d)
        if not rows:
            self._hide_hover()
            return
        x = to_ts(d)
        self.vline.setPos(x)
        self.vline.show()
        self.dots.setData([{"pos": (x, float(v)), "brush": brush(s.color)} for s, v in rows])
        p = theme.palette()
        mono = theme.font("num").family()
        rows_html = "".join(
            f"<tr><td style='color:{s.color}; padding-right:{tokens.SPACE[1]}px'>●</td>"
            f"<td style='padding-right:{tokens.SPACE[4]}px'>{f'<b>{s.name}</b>' if s.key == TOTAL_KEY else s.name}</td>"
            f"<td align='right' style=\"font-family:'{mono}'\">{fmt.signed_money(v)}</td></tr>" for s, v in rows)
        self.tip.setText(f"<div style='color:{p.text_muted}'>{fmt.short_date(d)}</div>"
                         f"<table cellspacing='0' cellpadding='1'>{rows_html}</table>")
        self.tip.adjustSize()
        view_pt = self.mapFromScene(pos)
        gap = tokens.SPACE[3]
        left = view_pt.x() + gap
        if left + self.tip.width() > self.width():  # flip to the left of the crosshair near the right edge
            left = view_pt.x() - gap - self.tip.width()
        top = max(0, min(view_pt.y() - self.tip.height() // 2, self.height() - self.tip.height()))
        self.tip.move(int(left), int(top))
        self.tip.show()
        self.tip.raise_()
