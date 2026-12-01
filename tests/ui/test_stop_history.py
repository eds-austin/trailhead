from datetime import date, datetime, timedelta
from decimal import Decimal as D

from trailhead.core.models import Bar, Portfolio, Quote, Side, StopChange, StopReason, Trade


def _psx(ctx, window, late_raise=True):
    """PSX as entered after the fact: 16 @ 156.84, stop 140.84, ¼ sold at 1R, 3R and 6R, then one Confirm that
    jumped the stop straight to 3R and dated it the day the trades were typed in."""
    p = ctx.repos.portfolios.create(Portfolio(None, "Swing", D(100000), D("0.01")))
    b = ctx.repos.trades.add(Trade(None, p.id, "PSX", Side.BUY, date(2026, 2, 6), D(16), D("156.84"),
                                   initial_stop=D("140.84"), exit_plan="1-3-6"))
    for d, px in ((date(2026, 3, 12), "175.83"), (date(2026, 8, 11), "218.76"), (date(2026, 9, 15), "263.03")):
        ctx.repos.trades.add(Trade(None, p.id, "PSX", Side.SELL, d, D(4), D(px), lot_id=b.id))
    if late_raise:
        ctx.repos.stops.add(StopChange(None, b.id, date(2026, 11, 19), D("204.84"), StopReason.LADDER_CONFIRMED))
    highs = {date(2026, 3, 12): 173, date(2026, 3, 30): 189, date(2026, 7, 17): 205, date(2026, 9, 2): 253}
    bars, d, h = [], date(2026, 2, 6), D(158)
    while d <= date(2026, 11, 20):
        if d.weekday() < 5:
            h = max(h, D(highs.get(d, 0)))
            bars.append(Bar(d, h - 2, h + 1, h - 4, h, 1000))  # closes at the level
        d += timedelta(days=1)
    ctx.repos.market.upsert_bars("PSX", bars)
    ctx.repos.market.upsert_quote(Quote("PSX", D("242.12"), D(236), datetime(2026, 11, 20, 16), "yfinance"))
    ctx.events.portfolios_changed.emit()
    window.show_page(f"portfolio:{p.id}")
    return p, b, window.current_tab()


def _stops(ctx, p):
    return [(s.effective_date, s.stop, s.reason) for s in
            sorted(ctx.repos.stops.list_for_portfolio(p.id), key=lambda s: (s.effective_date, s.id))]


def test_rebuild_replaces_a_late_jump_with_dated_ladder_steps(ctx, window, monkeypatch):
    from trailhead.portfolio_types.stock_trading import tab as tab_mod

    p, _b, tab = _psx(ctx, window)
    shown = []
    monkeypatch.setattr(tab_mod, "confirm", lambda _w, _t, text, *a, **k: shown.append(text) or True)
    pv = tab.snapshot.positions[0]
    assert tab.rebuild_stop_history(pv) == 1
    assert "2026-11-19  →  204.84" in shown[0] and "2026-03-30  →  156.84" in shown[0]
    lad = StopReason.LADDER_CONFIRMED
    assert _stops(ctx, p) == [(date(2026, 3, 12), D("148.84"), lad), (date(2026, 3, 30), D("156.84"), lad),
                              (date(2026, 9, 2), D("204.84"), lad)]
    assert tab.snapshot.positions[0].stop == D("204.84")  # the current stop is unchanged
    infos = []
    monkeypatch.setattr(tab_mod, "info", lambda _w, _t, text: infos.append(text))
    assert tab.rebuild_stop_history(tab.snapshot.positions[0]) == 0 and "already follows" in infos[0]


def test_rebuild_keeps_stops_set_by_hand(ctx, window, monkeypatch):
    from trailhead.portfolio_types.stock_trading import tab as tab_mod

    p, b, tab = _psx(ctx, window, late_raise=False)
    ctx.repos.stops.add(StopChange(None, b.id, date(2026, 4, 5), D(150), StopReason.MANUAL))
    ctx.data_changed(p.id)
    monkeypatch.setattr(tab_mod, "confirm", lambda *a, **k: True)
    tab.rebuild_stop_history(tab.snapshot.positions[0])
    lad, man = StopReason.LADDER_CONFIRMED, StopReason.MANUAL
    # the 148.84 step (Mar 12) is below the hand-set 150, and nothing is dated before Apr 5
    assert _stops(ctx, p) == [(date(2026, 4, 5), D(150), man), (date(2026, 4, 5), D("156.84"), lad),
                              (date(2026, 9, 2), D("204.84"), lad)]


def test_confirm_records_every_missed_step(ctx, window):
    p, _b, tab = _psx(ctx, window, late_raise=False)
    pv = tab.snapshot.positions[0]
    assert tab.confirm_stops(pv) == 1
    assert [(d, s) for d, s, _ in _stops(ctx, p)] == [(date(2026, 3, 12), D("148.84")),
                                                      (date(2026, 3, 30), D("156.84")),
                                                      (date(2026, 9, 2), D("204.84"))]


def test_rebuild_never_lowers_a_confirmed_stop(ctx, window, monkeypatch):
    """A raise confirmed after an intraday cross that never closed above the level stays where it is."""
    from trailhead.portfolio_types.stock_trading import tab as tab_mod

    p, b, tab = _psx(ctx, window, late_raise=False)
    # 6R (252.84) was only ever touched intraday: drop the 9/2 close above it
    ctx.repos.conn.execute("UPDATE price_history SET close = 250 WHERE symbol='PSX' AND close >= 252.84")
    ctx.repos.stops.add(StopChange(None, b.id, date(2026, 11, 19), D("204.84"), StopReason.LADDER_CONFIRMED))
    ctx.data_changed(p.id)
    infos = []
    monkeypatch.setattr(tab_mod, "info", lambda _w, _t, text: infos.append(text))
    assert tab.rebuild_stop_history(tab.snapshot.positions[0]) == 0
    assert [s for _, s, _ in _stops(ctx, p)] == [D("204.84")]
    assert "keeps its stop of 204.84" in infos[0] and "never lowered" in infos[0]
