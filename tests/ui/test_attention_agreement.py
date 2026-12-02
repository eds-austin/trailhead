"""The table, the ladder card and the alert say the same thing about a position (one source: core/attention.py)."""

from datetime import date, datetime
from decimal import Decimal as D

from trailhead.alerts.engine import evaluate
from trailhead.core.models import Portfolio, Quote, Side, Trade
from trailhead.portfolio_types.stock_trading.table_model import CELL_ROLE, COL_INDEX
from trailhead.ui.widgets.badge import Badge


def _position(ctx, window, last):
    p = ctx.repos.portfolios.create(Portfolio(None, "Swing", D(100000)))
    ctx.repos.trades.add(Trade(None, p.id, "NVDA", Side.BUY, date(2026, 10, 2), D(100), D(120), initial_stop=D(114)))
    ctx.repos.market.upsert_quote(Quote("NVDA", D(last), D(118), datetime(2026, 11, 20, 10), "yfinance"))
    ctx.events.portfolios_changed.emit()
    window.show_page(f"portfolio:{p.id}")
    return window.current_tab()


def _card_badges(tab):
    pv = tab.snapshot.positions[0]
    tab.detail.show_position(pv, tab.snapshot)
    return [b.text for b in tab.detail.cards_scroll.widget().findChildren(Badge)]


def test_stop_hit_reads_the_same_in_table_card_and_alert(ctx, window):
    tab = _position(ctx, window, "113.90")
    cell = tab.model.index(0, COL_INDEX["action"]).data(CELL_ROLE)
    (alert,) = evaluate(tab.snapshot)
    assert cell.text == "Stop hit — sell 100 sh"
    assert _card_badges(tab) == [cell.text]
    assert alert.title == f"NVDA — {cell.text}"
