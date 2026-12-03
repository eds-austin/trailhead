"""Short selling on screen: the trade dialog's SHORT and COVER sides, the positions table, the detail pane and the
stop-out dialog."""

from datetime import date, datetime
from decimal import Decimal as D

from trailhead.core.models import Bar, Direction, Portfolio, Quote, Side, Trade
from trailhead.portfolio_types.stock_trading.table_model import CELL_ROLE, COL_INDEX
from trailhead.ui.dialogs.trade_dialog import TradeDialog


def _portfolio(ctx, window):
    p = ctx.repos.portfolios.create(Portfolio(None, "Swing", D(100000), D("0.01")))
    ctx.events.portfolios_changed.emit()
    window.show_page(f"portfolio:{p.id}")
    return p, window.current_tab()


def _price(ctx, symbol, price, day=date(2026, 11, 19)):
    ctx.repos.market.upsert_bars(symbol, [Bar(day, D(price), D(price), D(price), D(price), 1)])
    ctx.repos.market.upsert_quote(Quote(symbol, D(price), D(price), datetime(2026, 11, 20, 10), "yfinance"))
    ctx.events.market_updated.emit()


def _short(ctx, p, symbol="XYZ", shares=100, price="50", stop="55", day=date(2026, 11, 2)):
    return ctx.repos.trades.add(Trade(None, p.id, symbol, Side.BUY, day, D(shares), D(price), initial_stop=D(stop),
                                      direction=Direction.SHORT))


def test_short_through_the_dialog(ctx, window):
    p, tab = _portfolio(ctx, window)
    dlg = TradeDialog(ctx, p, tab.snapshot, parent=window)
    dlg.side.set_value("SHORT")
    assert dlg.windowTitle() == "New short"
    dlg.symbol.setText("XYZ")
    dlg.price.setText("50.00")
    dlg.stop.setText("48.00")  # below the price: wrong way round for a short
    assert not dlg.submit()
    dlg.stop.setText("52.00")
    dlg._update_live()
    assert dlg._suggested() == 500  # $1,000 risk / $2 R
    assert "Proceeds" not in dlg.risk_line.text()  # no shares yet
    dlg.shares.setText("100")
    dlg._update_live()
    assert "Proceeds $5,000.00" in dlg.risk_line.text()
    assert dlg.levels_line.text().startswith("1R 48.00 · 2R 46.00")  # targets go down
    assert dlg.submit()
    t = dlg.result_trades[0]
    assert t.is_short and t.side == Side.BUY and t.initial_stop == D(52)


def test_cover_prefills_from_a_short_position(ctx, window):
    p, tab = _portfolio(ctx, window)
    _short(ctx, p)
    _price(ctx, "XYZ", "44")  # 1.2R in the short's favour
    dlg = TradeDialog(ctx, p, tab.snapshot, prefill={"side": "SELL", "symbol": "XYZ"}, parent=window)
    assert dlg.side.value() == "COVER" and dlg.windowTitle() == "New cover"
    assert dlg.lot.count() == 1
    dlg.sell_shares.setText("25")
    dlg.sell_price.setText("45.00")
    dlg._update_live()
    assert dlg.realized_line.text() == "Realized: +$125.00 · +0.25R"
    assert not dlg.stop_out.isChecked()
    dlg.sell_price.setText("55.50")  # above the stop: a stop-out
    dlg._update_live()
    assert dlg.stop_out.isChecked()
    dlg.sell_price.setText("45.00")
    dlg.stop_out.setChecked(False)
    assert dlg.submit()
    assert dlg.result_trades[0].is_short and dlg.result_trades[0].label == "COVER"


def test_buy_while_held_short_is_flagged(ctx, window):
    p, tab = _portfolio(ctx, window)
    _short(ctx, p)
    _price(ctx, "XYZ", "50")
    dlg = TradeDialog(ctx, p, tab.snapshot, parent=window)
    dlg.side.set_value("BUY")
    dlg.symbol.setText("XYZ")
    dlg.price.setText("50")
    dlg.stop.setText("45")
    dlg._update_live()
    texts = [dlg.warn_box.itemAt(i).widget().findChild(type(dlg.risk_line)).text()
             for i in range(dlg.warn_box.count())]
    assert any("held short" in t for t in texts)
    # an add-on from the position's menu becomes a SHORT
    add = TradeDialog(ctx, p, tab.snapshot, prefill={"side": "BUY", "symbol": "XYZ"}, parent=window)
    assert add.side.value() == "SHORT"


def test_table_rows_say_short_and_cover(ctx, window):
    p, tab = _portfolio(ctx, window)
    b = _short(ctx, p)
    ctx.repos.trades.add(Trade(None, p.id, "XYZ", Side.SELL, date(2026, 11, 10), D(25), D(45), lot_id=b.id))
    _price(ctx, "XYZ", "44")
    m = tab.model
    pos = m.index(0, COL_INDEX["symbol"])
    cell = pos.data(CELL_ROLE)
    assert cell.text == "XYZ" and cell.badge == "short"
    assert m.index(0, COL_INDEX["mkt_value"]).data(CELL_ROLE).text.startswith("−")  # negative: netted value
    kids = [m.index(r, COL_INDEX["sector"], pos.siblingAtColumn(0)).data(CELL_ROLE) for r in range(m.rowCount(
        pos.siblingAtColumn(0)))]
    assert [(c.text, c.tone) for c in kids] == [("▼ SHORT  #1", "negative"), ("▲ COVER  #1", "positive")]
    real = m.index(1, COL_INDEX["real"], pos.siblingAtColumn(0)).data(CELL_ROLE)
    assert real.text == "+$125.00"


def test_detail_pane_and_stop_out_for_a_short(ctx, window):
    from trailhead.ui.dialogs.stop_out_dialog import StopOutDialog

    p, tab = _portfolio(ctx, window)
    _short(ctx, p)
    _price(ctx, "XYZ", "56")  # through the 55 stop
    pv = tab.snapshot.positions[0]
    assert pv.stop_hit
    tab.detail.show_position(pv, tab.snapshot)
    assert tab.detail.subtitle.text().startswith("Short")
    dlg = StopOutDialog(ctx, p, pv, parent=window)
    assert dlg.primary_btn.text() == "Record cover"
    assert dlg.price.value() == D(55)
    dlg.price.setText("56.00")
    dlg._update()
    assert dlg.result_line.text() == "Realized: −$600.00 · −1.20R"
    assert dlg.submit()
    t = dlg.result_trades[0]
    assert t.is_short and t.is_stop_out
