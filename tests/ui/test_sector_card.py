from datetime import date, datetime
from decimal import Decimal as D

from PySide6.QtCore import QPointF

from trailhead.core.models import Portfolio, Quote, Side, Trade


def _setup(ctx, ui=None):
    p = ctx.repos.portfolios.create(Portfolio(None, "Swing", D(50000)))
    for sym, sector, shares, last in (("CVX", "Energy", 24, "212.45"), ("KMI", "Energy", 60, "32.07"),
                                      ("EXEL", "Health Care", 50, "67.61"), ("NEW", None, 10, None)):
        ctx.repos.trades.add(Trade(None, p.id, sym, Side.BUY, date(2026, 10, 1), D(shares), D(30),
                                   initial_stop=D(25), strategy="Pullback"))
        if sector:
            ctx.repos.market.set_sector(sym, sector)
        if last:
            ctx.repos.market.upsert_quote(Quote(sym, D(last), D(last), datetime(2026, 11, 20, 10), "yfinance"))
    done = ctx.repos.trades.add(Trade(None, p.id, "OLD", Side.BUY, date(2026, 2, 2), D(10), D(100),
                                      initial_stop=D(90)))
    ctx.repos.trades.add(Trade(None, p.id, "OLD", Side.SELL, date(2026, 2, 12), D(10), D(120), lot_id=done.id))
    if ui is not None:
        ctx.repos.settings.set(f"ui.tab.{p.id}", ui)
    ctx.events.portfolios_changed.emit()
    return p


def test_card_switches_between_r_distribution_and_sectors(ctx, window):
    p = _setup(ctx)
    window.show_page(f"portfolio:{p.id}")
    tab = window.current_tab()
    assert tab.card_stack.currentWidget() is tab.hist
    assert tab.hist_title.text() == "R distribution"

    tab.card_mode.set_value("sector")
    assert tab.card_stack.currentWidget() is tab.sectors
    assert tab.hist_title.text() == "Open by sector"
    # CVX 24 × 212.45 + KMI 60 × 32.07 = 7,023; EXEL 3,380.50; NEW has no quote: 10 × entry 30
    assert tab.sectors.items == [("Energy", D("7023.00")), ("Health Care", D("3380.50")),
                                 ("No sector", D(300))]
    assert tab.sectors.tips == ["CVX, KMI", "EXEL", "NEW"]
    assert tab.sectors.count == 3
    assert tab.hist_sub.text() == "4 open · $10,704"
    assert ctx.repos.settings.get(f"ui.tab.{p.id}")["card"] == "sector"

    tab.sectors.resize(316, 130)
    tab.sectors.grab()  # paint, which lays out the ring and legend
    legend0 = tab.sectors._legend[0].center()
    assert tab.sectors.item_at(legend0) == 0
    assert tab.sectors.tooltip_for(0).startswith("Energy · $7,023 · 65.6%\nCVX, KMI")
    ring = tab.sectors._ring
    assert tab.sectors.item_at(QPointF(ring.center().x() + 1, ring.top())) == 0  # 12 o'clock: first slice
    assert tab.sectors.item_at(ring.center()) is None  # the hole

    tab.unit.set_value("lot")  # other controls leave the sector view in place
    assert tab.card_stack.currentWidget() is tab.sectors and tab.hist_title.text() == "Open by sector"
    tab.card_mode.set_value("r")
    assert tab.hist_title.text() == "R distribution" and tab.hist_sub.text().startswith("1 closed lot")


def test_sector_card_is_remembered(ctx, window):
    p = _setup(ctx, ui={"card": "sector"})
    window.show_page(f"portfolio:{p.id}")
    tab = window.current_tab()
    assert tab.card_mode.value() == "sector" and tab.card_stack.currentWidget() is tab.sectors
