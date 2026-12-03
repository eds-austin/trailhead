"""The detail pane's ladder card fits its column, and the chart's level labels don't cover each other."""

from datetime import date, datetime, timedelta
from decimal import Decimal as D

from PySide6.QtWidgets import QApplication

from trailhead.core.models import Bar, Portfolio, Quote, Side, Trade
from trailhead.portfolio_types.stock_trading.detail import LadderCard
from trailhead.ui.charts.candle_chart import CandleChart, ChartLevels
from trailhead.ui.theme import tokens


def test_ladder_card_fits_its_column_with_wide_numbers(ctx, window):
    """Four-digit prices and share counts: the card's widest row still fits beside a vertical scroll bar."""
    p = ctx.repos.portfolios.create(Portfolio(None, "Swing", D(10_000_000)))
    ctx.repos.trades.add(Trade(None, p.id, "BKNG", Side.BUY, date(2026, 10, 2), D(1200), D("4234.56"),
                               initial_stop=D("4188.89"), exit_plan="1-2-3"))
    ctx.repos.market.upsert_quote(Quote("BKNG", D("4301.10"), D("4290.00"), datetime(2026, 11, 20, 10), "yfinance"))
    ctx.events.portfolios_changed.emit()
    window.show_page(f"portfolio:{p.id}")
    tab = window.current_tab()
    tab.detail.show_position(tab.snapshot.positions[0], tab.snapshot)
    QApplication.processEvents()
    (card,) = tab.detail.cards_scroll.widget().findChildren(LadderCard)
    scroll = tab.detail.cards_scroll
    room = scroll.width() - scroll.verticalScrollBar().sizeHint().width() - tokens.SPACE[1]
    assert card.minimumSizeHint().width() <= room


def _labels(chart: CandleChart):
    out = []
    for it in chart.price.items:
        label = getattr(it, "label", None)
        if label is not None and it.angle == 0 and label.isVisible() and label.toPlainText().strip():
            m = label.textItem.document().documentMargin()  # empty space round the text may overlap
            out.append((label.toPlainText(), label.sceneBoundingRect().adjusted(0, m, 0, -m)))
    return out


def test_level_labels_do_not_overlap_or_leave_the_plot(qtbot):
    """Entry 120, R 8: the 0R, −0.5R and −1R ladder labels sit on or next to the Entry label and at the bottom
    edge. The ladder labels that would collide or be cut off are hidden; stop, target and entry always show."""
    chart = CandleChart()
    qtbot.addWidget(chart)
    chart.resize(900, 300)
    chart.show()
    start = date(2026, 6, 1)
    bars = [Bar(start + timedelta(days=i), D(121 + i * 0.3), D(122 + i * 0.3), D(120 + i * 0.3), D(121.5 + i * 0.3),
                1_000_000) for i in range(130)]
    r = D(8)
    levels = ChartLevels(entry=D(120), stop=D(136), target=D(160),
                         ladder=[(f"{k}R", D(120) + D(k) * r) for k in ("-1", "-0.5", "0", "1", "2", "3", "6")])
    chart.set_data("NVDA", bars, levels)
    QApplication.processEvents()
    shown = _labels(chart)
    names = [n for n, _ in shown]
    assert any(n.startswith("STOP") for n in names)
    assert any(n.startswith("TGT") for n in names)
    assert any(n.startswith("Entry") for n in names)
    plot = chart.price.getViewBox().sceneBoundingRect()
    for name, rect in shown:
        assert plot.top() <= rect.top() and rect.bottom() <= plot.bottom(), f"{name} sticks out of the plot"
    for i, (a, ra) in enumerate(shown):
        for b, rb in shown[i + 1:]:
            assert not ra.intersects(rb), f"{a} covers {b}"
