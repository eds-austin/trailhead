"""Allocation charts: horizontal bars by position (single accent hue) and a sector donut (categorical)."""

from __future__ import annotations

import math
from decimal import Decimal

import pyqtgraph as pg
from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QToolTip, QWidget

from .. import format as fmt
from .. import theme
from ..theme import tokens
from .base import brush, pen, setup_pg, style_plot


class _SymbolAxis(pg.AxisItem):
    def __init__(self):
        super().__init__("left")
        self.labels: list[str] = []

    def tickStrings(self, values, scale, spacing):  # noqa: N802
        return [self.labels[int(v)] if 0 <= int(v) < len(self.labels) and v == int(v) else "" for v in values]

    def tickValues(self, minVal, maxVal, size):  # noqa: N802, N803
        return [(1, [float(i) for i in range(len(self.labels))])]


class _MoneyAxis(pg.AxisItem):
    def tickStrings(self, values, scale, spacing):  # noqa: N802
        return [fmt.compact_money(v) for v in values]


class PositionBars(pg.PlotWidget):
    def __init__(self, parent=None):
        setup_pg()
        self.axis = _SymbolAxis()
        super().__init__(parent, axisItems={"left": self.axis, "bottom": _MoneyAxis("bottom")})
        self.setBackground(theme.palette().surface)
        style_plot(self.getPlotItem(), grid=False)
        self.setMouseEnabled(x=False, y=False)
        self.bars = pg.BarGraphItem(x0=[], y=[], width=[], height=0.62)
        self.addItem(self.bars)
        self.getPlotItem().getAxis("left").setWidth(56)
        self.getPlotItem().getViewBox().invertY(True)

    def set_items(self, items: list[tuple[str, Decimal]]) -> None:
        p = theme.palette()
        items = sorted(items, key=lambda x: x[1], reverse=True)
        self.axis.labels = [s for s, _ in items]
        n = len(items)
        self.bars.setOpts(x0=[0] * n, y=list(range(n)), width=[float(v) for _, v in items], height=0.62,
                          brush=brush(p.accent, 0.85), pen=pen(p.accent, 0, alpha=0))
        if items:
            self.setYRange(-0.6, n - 0.4, padding=0)
            self.setXRange(0, float(items[0][1]) * 1.08, padding=0)
        self.axis.picture = None
        self.axis.update()


def _ring_pen(color: str, width: float) -> QPen:
    pn = QPen(QColor(color))
    pn.setWidthF(width)
    pn.setCapStyle(Qt.PenCapStyle.FlatCap)
    return pn


class SectorDonut(QWidget):
    """Donut painted with QPainter; legend (name + %) on the right. Uses the categorical palette only.
    Hovering a slice or its legend line shows its value, share and `tips` text (e.g. the symbols in it)."""

    def __init__(self, parent=None, empty_text: str = "No open\npositions"):
        super().__init__(parent)
        self.items: list[tuple[str, Decimal]] = []
        self.tips: list[str] = []
        self.count = 0
        self.empty_text = empty_text
        self._legend: list[QRectF] = []
        self._ring = QRectF()
        self._thick = 0.0
        self.setMinimumHeight(80)
        self.setMouseTracking(True)

    def set_items(self, items: list[tuple[str, Decimal]], tips: list[str] | None = None,
                  count: int | None = None) -> None:
        """Slices in the order given (largest first, an "Other" slice last). `count` is the number of sectors
        for the centre label when some were folded into "Other"."""
        tips = tips or [""] * len(items)
        pairs = [(i, t) for i, t in zip(items, tips, strict=True) if i[1] > 0]
        self.items = [i for i, _ in pairs]
        self.tips = [t for _, t in pairs]
        self.count = count if count is not None else len(self.items)
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(360, 220)

    def _total(self) -> Decimal:
        return sum((v for _, v in self.items), Decimal(0))

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = theme.palette()
        qp = QPainter(self)
        qp.setRenderHint(QPainter.RenderHint.Antialiasing)
        total = self._total()
        pad = tokens.SPACE[1]
        r = QRectF(self.rect()).adjusted(pad, pad, -pad, -pad)
        d = min(r.height(), r.width() * 0.45)
        circle = QRectF(r.left(), r.center().y() - d / 2, d, d)
        self._legend = []
        if total <= 0:
            qp.setPen(_ring_pen(p.surface_3, d * 0.18))
            inset = d * 0.09
            qp.drawEllipse(circle.adjusted(inset, inset, -inset, -inset))
            qp.setPen(QColor(p.text_faint))
            qp.setFont(theme.font("body"))
            qp.drawText(circle, Qt.AlignmentFlag.AlignCenter, self.empty_text)
            qp.end()
            return
        thick = d * 0.18
        inset = thick / 2
        ring = circle.adjusted(inset, inset, -inset, -inset)
        self._ring, self._thick = ring, thick
        start = 90 * 16
        cols = tokens.CATEGORICAL
        for i, (_name, v) in enumerate(self.items):
            span = -round(float(v / total) * 360 * 16)
            qp.setPen(_ring_pen(cols[i % len(cols)], thick))
            qp.drawArc(ring, start, span)
            start += span
        qp.setPen(QColor(p.text))
        qp.setFont(theme.font("body_strong"))
        n = self.count
        qp.drawText(circle, Qt.AlignmentFlag.AlignCenter, f"{n}\nsector{'s' if n != 1 else ''}")
        lx = circle.right() + tokens.SPACE[4]
        fm = QFontMetrics(theme.font("body"))
        rows = self.items[:11]
        line_h = min(max(20, fm.height() + 4), r.height() / max(len(rows), 1))
        y = r.center().y() - len(rows) * line_h / 2
        for i, (name, v) in enumerate(rows):
            qp.setPen(Qt.PenStyle.NoPen)
            qp.setBrush(QColor(cols[i % len(cols)]))
            qp.drawRoundedRect(QRectF(lx, y + line_h / 2 - 5, 10, 10), 2, 2)
            qp.setPen(QColor(p.text))
            qp.setFont(theme.font("body"))
            pct = fmt.pct(v / total)
            w = r.right() - lx - 18
            qp.drawText(QRectF(lx + 18, y, w - 52, line_h), Qt.AlignmentFlag.AlignVCenter,
                        fm.elidedText(name, Qt.TextElideMode.ElideRight, int(w - 56)))
            qp.setPen(QColor(p.text_muted))
            qp.setFont(theme.font("num"))
            qp.drawText(QRectF(lx + 18, y, w, line_h), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                        pct)
            self._legend.append(QRectF(lx, y, r.right() - lx, line_h))
            y += line_h
        qp.end()

    def item_at(self, pos: QPointF) -> int | None:
        """Index of the slice under `pos` (on the ring or its legend line), else None."""
        for i, rect in enumerate(self._legend):
            if rect.contains(pos):
                return i
        total = self._total()
        if total <= 0 or self._ring.isEmpty():
            return None
        c = self._ring.center()
        dx, dy = pos.x() - c.x(), pos.y() - c.y()
        if abs(math.hypot(dx, dy) - self._ring.width() / 2) > self._thick / 2:
            return None
        clockwise_from_top = (math.degrees(math.atan2(dx, -dy)) + 360) % 360
        acc = 0.0
        for i, (_n, v) in enumerate(self.items):
            acc += float(v / total) * 360
            if clockwise_from_top < acc:
                return i
        return len(self.items) - 1

    def tooltip_for(self, i: int) -> str:
        name, v = self.items[i]
        text = f"{name} · {fmt.money(v, 0)} · {fmt.pct(v / self._total())}"
        return f"{text}\n{self.tips[i]}" if self.tips[i] else text

    def mouseMoveEvent(self, e) -> None:  # noqa: N802
        i = self.item_at(e.position())
        if i is None:
            QToolTip.hideText()
        else:
            QToolTip.showText(e.globalPosition().toPoint(), self.tooltip_for(i), self)
        super().mouseMoveEvent(e)
