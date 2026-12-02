"""Spin-offs in a Stock Trading portfolio (FDX → FDXF): the parent lot's prices scale from the ex-date, the new
company is its own lot, and dollars and total initial risk are unchanged."""

from dataclasses import replace
from datetime import date
from decimal import Decimal as D

import pytest

from trailhead.core.models import Bar, Dividend, Portfolio, Side, StopChange, StopReason, Trade
from trailhead.core.price_basis import PriceBasis, View
from trailhead.core.spinoffs import Spinoff
from trailhead.data.db import connect
from trailhead.data.repo import RepoError, Repos
from trailhead.portfolio_types.price_basis import load_price_basis
from trailhead.portfolio_types.spinoffs import record_trading_spinoff, undo_spinoff
from trailhead.portfolio_types.stock_trading.service import load_snapshot

EX = date(2026, 6, 1)
PCT = D("0.1942")
KEEP = 1 - PCT
TODAY = date(2026, 12, 1)


@pytest.fixture
def setup(tmp_path):
    repos = Repos.open(connect(tmp_path / "t.db"))
    p = repos.portfolios.create(Portfolio(None, "Stock Trading", D(10000)))
    buy = repos.trades.add(Trade(None, p.id, "FDX", Side.BUY, date(2026, 4, 8), D(12), D(372), initial_stop=D(334),
                                 strategy="Breakout", timeframe="Monthly/Weekly", exit_plan="1-3-6"))
    repos.trades.add(Trade(None, p.id, "FDX", Side.SELL, date(2026, 5, 27), D(3), D("412.39"), lot_id=buy.id))
    repos.splits.upsert_market([("FDX", EX, D("1.241"), "yfinance")])  # how Yahoo records the spin-off
    return repos, p, buy


def _record(repos, p, shares=D(3), stop_before=None):
    if stop_before is not None:
        repos.stops.add(StopChange(None, stop_before[0], date(2026, 5, 27), stop_before[1], StopReason.MANUAL))
    pv = load_snapshot(repos, p, TODAY).positions[0]
    return record_trading_spinoff(repos, p.id, pv, "fdxf", EX, shares, PCT, D("1.241"))


def test_parent_scales_and_child_carries_its_share_of_cost_and_risk(setup):
    repos, p, _buy = setup
    s, child = _record(repos, p)
    assert (s.parent, s.child, child.symbol, child.spinoff_of) == ("FDX", "FDXF", "FDXF", "FDX")
    # child: 9 held × price × 19.42% / 3 shares
    assert child.price == D("216.7272") and child.initial_stop == D("194.5884")
    assert (child.strategy, child.timeframe, child.exit_plan) == ("Breakout", "Monthly/Weekly", "1-3-6")

    snap = load_snapshot(repos, p, TODAY)
    fdx = next(lot for lot in snap.lots if lot.symbol == "FDX")
    fdxf = next(lot for lot in snap.lots if lot.symbol == "FDXF")
    assert fdx.entry == D(372) * KEEP  # 299.7576
    assert fdx.initial_stop == D(334) * KEEP
    assert fdx.r == D(38) * KEEP
    assert fdx.ladder.entry == fdx.entry and fdx.ladder.initial_stop == fdx.initial_stop
    assert fdx.realized_pl == D(3) * (D("412.39") - D(372))  # the sale before the ex-date keeps its dollars
    assert fdx.r_at(date(2026, 5, 27)) == D(38)
    # risk: the 3 shares sold before keep 38 each; the 9 held keep (1 − 19.42%) of it; FDXF has the rest
    assert fdx.risk_dollars == D(38) * (D(12) - D(9) * PCT)
    assert abs(fdx.risk_dollars + fdxf.risk_dollars - D(456)) < D("0.01")
    # cost basis moves, it doesn't vanish
    assert abs(fdx.cost_basis_open + fdxf.cost_basis_open - D(9) * D(372)) < D("0.01")
    # Yahoo's 'split' is marked done for this portfolio
    (sp,) = repos.splits.list(p.id)
    assert (sp.symbol, sp.ex_date, sp.status) == ("FDX", EX, "IGNORED")


def test_stops_before_the_ex_date_scale_and_a_raised_stop_carries_to_the_child(setup):
    repos, p, buy = setup
    _record(repos, p, stop_before=(buy.id, D(372)))  # raised to break-even after the 1R sale
    snap = load_snapshot(repos, p, TODAY)
    fdx = next(lot for lot in snap.lots if lot.symbol == "FDX")
    assert fdx.current_stop == D(372) * KEEP == fdx.entry  # still break-even
    fdxf = next(lot for lot in snap.lots if lot.symbol == "FDXF")
    assert fdxf.current_stop == fdxf.entry  # the child is at break-even too
    # a stop typed in today's prices for a day before the ex-date is stored in that day's prices, and reads back
    basis = load_price_basis(repos, p.id)
    assert basis.price_to_store("FDX", date(2026, 5, 29), D("299.7576")) == D(372)
    assert basis.price_to_store("FDX", EX, D(300)) == D(300)
    stored = basis.price_to_store("FDX", date(2026, 5, 29), D("269.14"))
    repos.stops.add(StopChange(None, fdx.id, date(2026, 5, 29), stored, StopReason.MANUAL))
    again = next(lot for lot in load_snapshot(repos, p, TODAY).lots if lot.symbol == "FDX")
    assert any(sc.stop == D("269.14") for sc in again.stops)


def test_closes_bars_and_dividends_in_each_view():
    s = Spinoff("FDX", "FDXF", EX, PCT, D("1.241"))
    basis = PriceBasis.build(spinoffs=[s])
    yahoo = {"FDX": [(date(2026, 5, 29), D(300)), (EX, D(250))], "MSFT": [(EX, D(400))]}
    trading = basis.closes(View.TRADING, yahoo)
    assert trading["FDX"] == [(date(2026, 5, 29), (D(300) * D("1.241") * KEEP).quantize(D("0.0001"))), (EX, D(250))]
    assert trading["MSFT"] == yahoo["MSFT"]
    assert basis.closes(View.REAL, {"FDX": {date(2026, 5, 29): D(300)}}) == {"FDX": {date(2026, 5, 29): D("372.3000")}}
    (b0, b1) = basis.bars(View.TRADING, "FDX", [Bar(date(2026, 5, 29), D(300), D(310), None, D(305)),
                                                Bar(EX, D(1), D(1), D(1), D(1))])
    assert b0.high == (D(310) * D("1.241") * KEEP).quantize(D("0.0001")) and b0.low is None and b1.close == D(1)
    assert basis.price_in_view(View.TRADING, "FDX", date(2026, 5, 27), D("412.39")) == D("332.3039")
    assert basis.price_in_view(View.REAL, "FDX", date(2026, 5, 27), D("412.39")) == D("412.39")
    (d,) = basis.dividends([Dividend("FDX", date(2026, 3, 9), D("1.1684"), "y")])
    assert d.amount_per_share == D("1.4500")


def test_long_term_stop_and_target_rescale_after_a_spinoff():
    """A Long-term level set before a spin-off moves down with the price, so the spin-off doesn't trigger it."""
    buy = Trade(1, 2, "FDX", Side.BUY, date(2024, 1, 2), D(100), D(250), initial_stop=D(220), target_price=D(400))
    basis = PriceBasis.build([buy], spinoffs=[Spinoff("FDX", "FDXF", EX, PCT, D("1.241"))])
    (lot,) = basis.lots()
    assert lot.stop_level == (D(220) * KEEP).quantize(D("0.0001")) and lot.target == D(400) * KEEP
    # a level set today (in today's prices) is stored in the buy's terms and reads back as set
    stored = basis.price_to_store("FDX", buy.trade_date, D("200.00"))
    again = PriceBasis.build([replace(buy, initial_stop=D(str(float(stored))))],
                             spinoffs=[Spinoff("FDX", "FDXF", EX, PCT, D("1.241"))]).lots()[0]
    assert again.stop_level == D("200.00")


def test_undo_and_validation(setup):
    repos, p, _buy = setup
    with pytest.raises(RepoError):
        _record(repos, p, shares=D(0))
    s, child = _record(repos, p)
    undo_spinoff(repos, s)
    assert repos.spinoffs.list(p.id) == [] and repos.trades.get(child.id) is None
    snap = load_snapshot(repos, p, TODAY)
    assert snap.lots[0].entry == D(372) and snap.lots[0].initial_stop == D(334)
