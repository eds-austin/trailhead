"""Stock Trading spin-off through the UI: FDX held into the FDXF spin-off (2026-06-01)."""

from datetime import date, datetime, timedelta
from decimal import Decimal as D

from trailhead.core.models import Bar, Portfolio, Quote, Side, Trade
from trailhead.core.r_engine import ActionKind

EX = date(2026, 6, 1)
YAHOO = D("1.241")


def _fdx(ctx, window):
    r = ctx.repos
    p = r.portfolios.create(Portfolio(None, "Stock Trading", D(100000), D("0.01")))
    b = r.trades.add(Trade(None, p.id, "FDX", Side.BUY, date(2026, 4, 8), D(12), D(372), initial_stop=D(334),
                           strategy="Breakout", exit_plan="1-3-6"))
    r.trades.add(Trade(None, p.id, "FDX", Side.SELL, date(2026, 5, 27), D(3), D("412.39"), lot_id=b.id))
    # Yahoo scales FDX's closes before the ex-date by 1/1.241: real 372 → 415 by May 27, then ~300 after
    bars, d = [], date(2026, 4, 8)
    while d <= date(2026, 11, 27):
        if d.weekday() < 5:
            real = (D(372) + D(43) * min(1, D((d - date(2026, 4, 8)).days) / 49)) if d < EX else D(305)
            px = real / YAHOO if d < EX else real
            bars.append(Bar(d, px, px + 1, px - 1, px, 1000))
        d += timedelta(days=1)
    r.market.upsert_bars("FDX", bars)
    r.market.upsert_quote(Quote("FDX", D(310), D(305), datetime(2026, 11, 27, 16), "yfinance"))
    r.market.upsert_quote(Quote("FDXF", D(115), D(114), datetime(2026, 11, 27, 16), "yfinance"))
    r.splits.upsert_market([("FDX", EX, YAHOO, "yfinance")])
    ctx.events.portfolios_changed.emit()
    window.show_page(f"portfolio:{p.id}")
    return p, b, window.current_tab()


def test_record_trading_spinoff_from_the_dialog(ctx, window):
    from trailhead.ui.dialogs.spinoff_dialog import SpinoffDialog

    p, _b, tab = _fdx(ctx, window)
    pv = tab.snapshot.positions[0]
    dlg = SpinoffDialog(ctx, p, pv, parent=window)
    assert dlg.trading and dlg.pct.value() == D("19.42") and dlg._ex() == EX
    dlg.child.setText("FDXF")
    dlg.shares.set_value(D(6))
    assert "299.76" in dlg.line.text() and "269.14" in dlg.line.text()
    assert dlg.submit(), dlg.error_label.text()
    ctx.data_changed(p.id)

    snap = tab.snapshot
    fdx = next(x for x in snap.positions if x.symbol == "FDX")
    fdxf = next(x for x in snap.positions if x.symbol == "FDXF")
    lot = fdx.lot_views[0]
    keep = 1 - D("0.1942")
    assert lot.lot.entry == D(372) * keep and lot.lot.initial_stop == D(334) * keep
    # the 1R milestone reached before the ex-date stays reached in the scaled prices; nothing to sell again
    assert lot.state.reached.trigger_k is not None and lot.state.reached.trigger_k >= 1
    assert not [a for a in fdx.actions if a.kind == ActionKind.SELL_TRANCHE]
    assert fdx.realized_pl == D(3) * D("40.39")
    assert abs(fdx.position.risk_dollars + fdxf.position.risk_dollars - D(456)) < D("0.01")
    assert fdxf.position.lots[0].buy.spinoff_of == "FDX"
    assert tab.model.pending_divs is not None
    assert window.update_pending_splits() == 0  # Yahoo's 1.241 "split" is handled

    # the chart shows FDX's earlier bars in post-spin-off prices (continuous with the entry line)
    tab.detail.show_position(fdx, snap)
    assert tab._spinoffs_of(fdx)[0].child == "FDXF"
