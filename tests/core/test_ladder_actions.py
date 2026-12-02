"""stock_trading/ladder.py: confirming stop raises, the sale a ladder calls for, rebuilding stop history (no UI)."""

from datetime import date, datetime, timedelta
from decimal import Decimal as D

import pytest

from trailhead.core.models import Bar, Portfolio, Quote, Side, StopChange, StopReason, Trade
from trailhead.data.db import connect
from trailhead.data.repo import Repos
from trailhead.portfolio_types.stock_trading.ladder import (
    apply_stop_history,
    confirm_raises,
    next_sale,
    raise_plans,
    stop_history,
)
from trailhead.portfolio_types.stock_trading.service import load_snapshot

TODAY = date(2026, 11, 20)
LAD = StopReason.LADDER_CONFIRMED


@pytest.fixture
def repos(tmp_path):
    return Repos.open(connect(tmp_path / "t.db"))


def _psx(repos, sold=True):
    """PSX 16 @ 156.84, stop 140.84, 1-3-6; closes at 1R (Mar 12), 2R (Mar 30), 3R (Jul 17) and 6R (Sep 2)."""
    p = repos.portfolios.create(Portfolio(None, "Swing", D(100000), D("0.01")))
    b = repos.trades.add(Trade(None, p.id, "PSX", Side.BUY, date(2026, 2, 6), D(16), D("156.84"),
                               initial_stop=D("140.84"), exit_plan="1-3-6"))
    if sold:
        for d, px in ((date(2026, 3, 12), "175.83"), (date(2026, 8, 11), "218.76"), (date(2026, 9, 15), "263.03")):
            repos.trades.add(Trade(None, p.id, "PSX", Side.SELL, d, D(4), D(px), lot_id=b.id))
    highs = {date(2026, 3, 12): 173, date(2026, 3, 30): 189, date(2026, 7, 17): 205, date(2026, 9, 2): 253}
    bars, d, h = [], date(2026, 2, 6), D(158)
    while d <= TODAY:
        if d.weekday() < 5:
            h = max(h, D(highs.get(d, 0)))
            bars.append(Bar(d, h - 2, h + 1, h - 4, h, 1000))
        d += timedelta(days=1)
    repos.market.upsert_bars("PSX", bars)
    repos.market.upsert_quote(Quote("PSX", D("242.12"), D(236), datetime(2026, 11, 20, 16), "yfinance"))
    return p, b


def _snap(repos, p):
    snap = load_snapshot(repos, p, TODAY)
    return snap, snap.positions[0]


def _stops(repos, p):
    return [(s.effective_date, s.stop) for s in
            sorted(repos.stops.list_for_portfolio(p.id), key=lambda s: (s.effective_date, s.id))]


def test_a_late_confirm_writes_every_missed_raise_on_its_own_date(repos):
    p, b = _psx(repos)
    snap, pv = _snap(repos, p)
    (plan,) = raise_plans(pv, TODAY)
    assert plan.lot_id == b.id and plan.stop == D("204.84")
    assert confirm_raises(repos, snap.basis, pv, TODAY) == [plan]
    assert _stops(repos, p) == [(date(2026, 3, 12), D("148.84")), (date(2026, 3, 30), D("156.84")),
                                (date(2026, 9, 2), D("204.84"))]
    assert raise_plans(_snap(repos, p)[1], TODAY) == []  # nothing left to confirm


def test_raises_are_never_dated_before_the_latest_stop_change(repos):
    p, b = _psx(repos)
    repos.stops.add(StopChange(None, b.id, date(2026, 4, 5), D(150), StopReason.MANUAL))
    snap, pv = _snap(repos, p)
    confirm_raises(repos, snap.basis, pv, TODAY)
    assert _stops(repos, p) == [(date(2026, 4, 5), D(150)), (date(2026, 4, 5), D("156.84")),
                                (date(2026, 9, 2), D("204.84"))]


def test_next_sale_follows_the_ladder(repos):
    p, b = _psx(repos, sold=False)
    _, pv = _snap(repos, p)
    sale = next_sale(pv)  # 1R, 3R and 6R all passed with nothing sold: three tranches at once
    assert not sale.stop_out and sale.lot_id == b.id and sale.shares == D(12) and sale.price == D("242.12")
    repos.market.upsert_quote(Quote("PSX", D(140), D(236), datetime(2026, 11, 20, 16), "yfinance"))
    assert next_sale(_snap(repos, p)[1]).stop_out


def test_next_sale_with_nothing_due_is_a_plain_sale(repos):
    p, b = _psx(repos)
    snap, pv = _snap(repos, p)
    confirm_raises(repos, snap.basis, pv, TODAY)
    sale = next_sale(_snap(repos, p)[1], b.id)
    assert sale == type(sale)(False, b.id, None, D("242.12"))


def test_rebuild_replaces_a_late_jump_and_never_lowers_a_stop(repos):
    p, b = _psx(repos)
    repos.stops.add(StopChange(None, b.id, date(2026, 11, 19), D("204.84"), LAD))
    snap, pv = _snap(repos, p)
    hist = stop_history(pv, TODAY)
    assert hist.held == [] and len(hist.plans) == 1
    assert apply_stop_history(repos, snap.basis, "PSX", hist.plans) == 3
    assert _stops(repos, p) == [(date(2026, 3, 12), D("148.84")), (date(2026, 3, 30), D("156.84")),
                                (date(2026, 9, 2), D("204.84"))]
    assert stop_history(_snap(repos, p)[1], TODAY).plans == []
    # 6R only touched intraday: the ladder on closes is behind the confirmed stop, so the lot is left alone
    repos.conn.execute("UPDATE price_history SET close = 250 WHERE symbol='PSX' AND close >= 252.84")
    hist = stop_history(_snap(repos, p)[1], TODAY)
    assert hist.plans == [] and [lot.id for lot in hist.held] == [b.id]
