"""Fields in one dialog start in line, even where the dialog stacks several FieldGrids."""

from decimal import Decimal as D

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication

from trailhead.core.models import Portfolio
from trailhead.ui.dialogs.holding_trade_dialog import HoldingTradeDialog
from trailhead.ui.dialogs.settings_dialog import SettingsDialog
from trailhead.ui.dialogs.trade_dialog import TradeDialog


def _left(dlg, *fields) -> set[int]:
    dlg.show()
    QApplication.processEvents()
    return {f.mapTo(dlg, QPoint(0, 0)).x() for f in fields}


def _portfolio(ctx, window, **kw):
    p = ctx.repos.portfolios.create(Portfolio(None, "P", D(100000), D("0.01"), **kw))
    ctx.events.portfolios_changed.emit()
    window.show_page(f"portfolio:{p.id}")
    return p, window.current_tab()


def test_trade_dialog_fields_line_up(ctx, window):
    p, tab = _portfolio(ctx, window)
    buy = TradeDialog(ctx, p, tab.snapshot, parent=window)
    assert len(_left(buy, buy.symbol, buy.date, buy.shares, buy.price, buy.stop, buy.exit_plan, buy.notes)) == 1
    sell = TradeDialog(ctx, p, tab.snapshot, prefill={"side": "SELL"}, parent=window)
    assert len(_left(sell, sell.symbol, sell.date, sell.lot, sell.sell_shares, sell.notes)) == 1


def test_holding_dialog_notes_line_up(ctx, window):
    p, tab = _portfolio(ctx, window, type="long_term")
    dlg = HoldingTradeDialog(ctx, p, tab.snapshot, prefill={"side": "BUY"}, parent=window)
    assert len(_left(dlg, dlg.symbol, dlg.asset_type, dlg.shares, dlg.stop, dlg.notes)) == 1


def test_settings_sections_line_up(ctx, window):
    dlg = SettingsDialog(ctx, parent=window)
    assert len(_left(dlg, dlg.backup_dir, dlg.keep, dlg.provider, dlg.near, dlg.webhook, dlg.density)) == 1
