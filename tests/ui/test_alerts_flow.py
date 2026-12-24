from datetime import date, datetime
from decimal import Decimal as D

from trailhead.core.models import CashEvent, CashKind, Portfolio, Quote, Side, Trade
from trailhead.portfolio_types.stock_trading.table_model import CELL_ROLE, COL_INDEX, ROW_STATE_ROLE


def _setup(ctx, window):
    p = ctx.repos.portfolios.create(Portfolio(None, "Swing", D(100000), D("0.01")))
    ctx.repos.cash.add(CashEvent(None, p.id, date(2026, 10, 1), CashKind.DEPOSIT, D(100000)))
    ctx.repos.trades.add(Trade(None, p.id, "NVDA", Side.BUY, date(2026, 10, 2), D(100), D(120),
                               initial_stop=D(114)))
    ctx.events.portfolios_changed.emit()
    window.show_page(f"portfolio:{p.id}")
    return p, window.current_tab()


def test_manual_price_below_stop_raises_stop_hit(ctx, window):
    _, tab = _setup(ctx, window)
    ctx.repos.market.upsert_quote(Quote("NVDA", D("113.50"), D(115), datetime(2026, 11, 20, 10), "manual", True))
    ctx.events.market_updated.emit()
    status = tab.model.index(0, COL_INDEX["status"]).data(CELL_ROLE)
    action = tab.model.index(0, COL_INDEX["action"]).data(CELL_ROLE)
    assert (status.text, status.badge) == ("Open", "open")  # the warning is the row tint and the Stop chip
    assert tab.model.index(0, 0).data(ROW_STATE_ROLE) == "stop_hit"
    assert tab.model.index(0, COL_INDEX["stop"]).data(CELL_ROLE).state == "hit"
    assert action.text == "Stop hit — sell 100 sh"
    new = window.run_alerts()
    assert [a.kind.value for a in new] == ["STOP_HIT"]
    assert window.header.bell.count() == 1
    assert window.run_alerts() == []  # dedup
    window.toggle_alerts()
    assert window.alerts_panel.isVisible()
    window.alerts_panel._ack_all()
    assert window.header.bell.count() == 0


def test_confirm_stop_writes_stop_change(ctx, window):
    from trailhead.core.models import Bar

    p, tab = _setup(ctx, window)
    ctx.repos.market.upsert_quote(Quote("NVDA", D("126.50"), D(125), datetime(2026, 11, 20, 10), "yfinance"))
    ctx.events.market_updated.emit()
    assert not tab.snapshot.positions[0].actions  # above 1R only intraday: nothing to do until a close
    ctx.repos.market.upsert_bars("NVDA", [Bar(date(2026, 11, 19), D(125), D(127), D(124), D("126.50"), 1)])
    ctx.events.market_updated.emit()
    pv = tab.snapshot.positions[0]
    assert {a.kind.value for a in pv.actions} == {"SELL_TRANCHE", "RAISE_STOP"}
    assert tab.confirm_stops(pv) == 1
    stops = ctx.repos.stops.list_for_portfolio(p.id)
    assert [(s.stop, s.reason.value) for s in stops] == [(D(117), "LADDER_CONFIRMED")]
    pv = tab.snapshot.positions[0]
    assert {a.kind.value for a in pv.actions} == {"SELL_TRANCHE"}
    # Record sell pre-fill uses the suggested tranche
    from trailhead.ui.dialogs.trade_dialog import TradeDialog

    a = pv.top_action
    d = TradeDialog(ctx, p, tab.snapshot, prefill={"side": "SELL", "symbol": "NVDA", "lot_id": a.lot_id,
                                                   "shares": a.shares, "price": pv.last}, parent=window)
    assert d.sell_shares.value() == 25 and d.sell_price.value() == D("126.50")


def test_stop_hit_goes_to_discord_when_selected(ctx, window, qtbot):
    url = "https://discord.com/api/webhooks/1/token"
    sent = []
    window.discord.poster = lambda u, body: sent.append((u, body))
    ctx.repos.settings.set("alerts.discord.webhook", url)
    _, _tab = _setup(ctx, window)
    ctx.repos.market.upsert_quote(Quote("NVDA", D("116"), D(115), datetime(2026, 11, 20, 10), "manual", True))
    ctx.events.market_updated.emit()
    assert [a.kind.value for a in window.run_alerts()] == ["NEAR_STOP"]  # not in the default categories
    ctx.repos.market.upsert_quote(Quote("NVDA", D("113.50"), D(115), datetime(2026, 11, 20, 11), "manual", True))
    ctx.events.market_updated.emit()
    assert [a.kind.value for a in window.run_alerts()] == ["STOP_HIT"]
    qtbot.waitUntil(lambda: len(sent) == 1, timeout=3000)
    u, body = sent[0]
    assert u == url and [e["title"] for e in body["embeds"]] == ["NVDA — Stop hit — sell 100 sh"]
    assert body["embeds"][0]["footer"]["text"] == "Swing"


def test_discord_failure_toasts(ctx, window):
    before = len(window.toasts.toasts())
    window.discord_done.emit(None, [], False)
    assert len(window.toasts.toasts()) == before
    window.discord_done.emit("Discord answered HTTP 500", [], False)
    t = window.toasts.toasts()[-1]
    assert len(window.toasts.toasts()) == before + 1 and t.severity == "warning"


def test_settings_discord_section(ctx, window, qtbot):
    from trailhead.ui.dialogs.settings_dialog import SettingsDialog

    d = SettingsDialog(ctx, window)
    assert [k for k, cb in d.discord_cats.items() if cb.isChecked()] == ["STOP_HIT", "TARGET_SELL"]
    d.webhook.setText("not a url")
    assert not d.submit()
    d._send_test()
    assert d.test_btn.isEnabled()  # refused before sending
    sent = []
    d._sender.poster = lambda u, body: sent.append(body)
    d.webhook.setText("https://discord.com/api/webhooks/1/token")
    d.discord_cats["NEAR_STOP"].setChecked(True)
    d._send_test()
    qtbot.waitUntil(lambda: d.test_btn.isEnabled(), timeout=3000)
    assert "sent" in d.test_status.text() and "connected" in sent[0]["content"]
    assert d.submit()
    assert ctx.repos.settings.get("alerts.discord.categories") == ["STOP_HIT", "NEAR_STOP", "TARGET_SELL"]
    assert ctx.repos.settings.get("alerts.discord.webhook") == "https://discord.com/api/webhooks/1/token"


def test_stop_hit_discord_missed_is_sent_at_the_next_check(ctx, window, qtbot):
    sent, tries = [], []

    def down(url, body):
        tries.append(body)
        raise OSError("down")

    window.discord.poster = down
    ctx.repos.settings.set("alerts.discord.webhook", "https://discord.com/api/webhooks/1/token")
    _setup(ctx, window)
    ctx.repos.market.upsert_quote(Quote("NVDA", D("113.50"), D(115), datetime(2026, 11, 20, 11), "manual", True))
    before = len(window.toasts.toasts())
    with qtbot.waitSignal(window.discord_done, timeout=3000):
        window.run_alerts()
    failed = [t for t in window.toasts.toasts()[before:] if t.severity == "warning"]
    assert len(tries) == 1 and len(failed) == 1
    with qtbot.waitSignal(window.discord_done, timeout=3000):
        assert window.run_alerts() == []  # nothing new, but the missed one is tried again
    assert len(tries) == 2
    assert len([t for t in window.toasts.toasts()[before:] if t.severity == "warning"]) == 1  # told once
    window.discord.poster = lambda url, body: sent.append(body)
    with qtbot.waitSignal(window.discord_done, timeout=3000):
        window.run_alerts()
    window.run_alerts()
    qtbot.wait(200)
    assert [e["title"] for b in sent for e in b["embeds"]] == ["NVDA — Stop hit — sell 100 sh"]
