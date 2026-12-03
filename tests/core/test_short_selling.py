"""Short selling in Stock Trading (decided 2026-12-02): a short lot is a BUY with direction SHORT, closed by its
SELLs (covers). Its ladder, P/L and risk mirror a long's; value nets it against longs, while exposure, Deployed,
open risk and allocation count it positive."""

from datetime import date, timedelta
from decimal import Decimal as D

import pytest

from trailhead.core.attention import AttentionSettings
from trailhead.core.dividends import pending_dividends
from trailhead.core.equity import pl_curve
from trailhead.core.models import Direction, Dividend, Portfolio, Side, Trade
from trailhead.core.performance import group_performance
from trailhead.core.positions import build_lots, build_positions, validate
from trailhead.core.price_basis import PriceBasis
from trailhead.core.r_engine import SHORT, ActionKind, Ladder, evaluate_ladder, high_water_mark, ladder_stop_steps
from trailhead.core.sizing import check_buy, suggested_shares
from trailhead.core.snapshot import MarketView, evaluate
from trailhead.portfolio_types.stock_trading.attention import attention

from .conftest import buy, sell

TODAY = date(2026, 11, 20)


def short(tid, symbol, d, shares, price, stop, pid=1, **kw):
    return Trade(tid, pid, symbol, Side.BUY, d, D(shares), D(price), initial_stop=D(stop),
                 direction=Direction.SHORT, **kw)


def cover(tid, symbol, d, shares, price, lot_id, pid=1, **kw):
    return Trade(tid, pid, symbol, Side.SELL, d, D(shares), D(price), lot_id=lot_id, direction=Direction.SHORT,
                 **kw)


# ---------------------------------------------------------------- ladder
def test_short_ladder_mirrors_a_long_one():
    lad = Ladder(D(100), D(110), D(40), direction=SHORT)  # short at 100, stop 110: R = 10
    assert lad.r == 10
    assert [lad.level(k) for k in (-1, 1, 2, 3)] == [D(110), D(90), D(80), D(70)]
    assert lad.r_multiple(D(85)) == D("1.5")
    assert lad.highest_reached(D(79)).name == "M2"  # the low reached 2.1R
    assert lad.next_whole_r(D(79)) == 3
    with pytest.raises(ValueError, match="above entry"):
        Ladder(D(100), D(95), D(40), direction=SHORT)


def test_short_high_water_mark_is_the_lowest_close():
    closes = [(date(2026, 10, d), D(p)) for d, p in ((1, 99), (2, 92), (3, 95))]
    assert high_water_mark(date(2026, 10, 1), closes, None, SHORT) == D(92)
    assert high_water_mark(date(2026, 10, 1), closes, None) == D(99)


def test_short_stop_hit_tranche_and_lowered_stop():
    lad = Ladder(D(100), D(110), D(40), direction=SHORT)
    # down to 89 (1.1R): cover the first quarter, and the 1-3-6 ladder stop moves down to E + 0.5R = 105
    st = evaluate_ladder(lad, lot_id=1, hwm=D(89), last=D(91), current_stop=D(110), actual_sold=D(0))
    kinds = {a.kind: a for a in st.actions}
    assert kinds[ActionKind.SELL_TRANCHE].shares == 10
    assert kinds[ActionKind.RAISE_STOP].price == D(105)
    assert st.next_target == D(80)
    # back up through the stop: stop hit
    hit = evaluate_ladder(lad, lot_id=1, hwm=D(95), last=D(110), current_stop=D(110), actual_sold=D(0))
    assert hit.actions[0].kind == ActionKind.STOP_HIT
    # a stop already below the ladder's is never moved back up
    tight = evaluate_ladder(lad, lot_id=1, hwm=D(89), last=D(91), current_stop=D(100), actual_sold=D(10))
    assert not any(a.kind == ActionKind.RAISE_STOP for a in tight.actions)


def test_short_stop_steps_are_dated_when_the_close_first_reached_them():
    lad = Ladder(D(100), D(110), D(40), direction=SHORT)
    start = date(2026, 10, 1)
    closes = [(start + timedelta(days=i), D(p)) for i, p in enumerate((98, 89, 85, 79))]
    steps = ladder_stop_steps(lad, start, closes, None, TODAY)
    assert [(s.date.day, s.stop) for s in steps] == [(2, D(105)), (4, D(100))]  # 1R → E+0.5R, 2R → E


# ---------------------------------------------------------------- lots, snapshot, sizing
def _snap(trades, market):
    pf = Portfolio(1, "Swing", D(100000))
    return evaluate(pf, PriceBasis.build(trades), [], market, TODAY)


def test_short_lot_pl_r_and_risk():
    lots = build_lots([short(1, "XYZ", date(2026, 10, 1), 40, 100, 110),
                       cover(2, "XYZ", date(2026, 10, 9), 10, 88, 1), cover(3, "XYZ", date(2026, 10, 20), 30, 104, 1)])
    lot = lots[0]
    assert lot.direction == -1 and lot.r == 10 and lot.risk_dollars == 400
    assert lot.realized_pl == 10 * 12 + 30 * -4  # covered 10 at 88 (+12) and 30 at 104 (−4)
    assert lot.realized_r == 0
    assert validate([short(1, "XYZ", date(2026, 10, 1), 40, 100, 95)]) == [
        "Lot #1 XYZ needs an initial stop above entry"]


def test_short_values_net_while_exposure_and_risk_count_positive():
    trades = [buy(1, "AAA", date(2026, 10, 1), 10, 100, 90), short(2, "BBB", date(2026, 10, 1), 20, 50, 55)]
    snap = _snap(trades, {"AAA": MarketView(last=D(104), prev_close=D(102)),
                          "BBB": MarketView(last=D(48), prev_close=D(49))})
    bbb = next(p for p in snap.positions if p.symbol == "BBB")
    assert bbb.is_short and bbb.market_value == D(-960) and bbb.exposure == D(960)
    assert bbb.unrealized_pl == D(40)  # sold at 50, worth 48 now
    assert bbb.current_r == D("0.4")
    assert bbb.open_risk == 20 * 7  # 7 below the 55 stop
    assert bbb.day_change == D(20)  # 49 → 48 is a gain on a short
    assert snap.value == D(1040) - D(960)
    assert snap.gross_value == D(2000)
    assert snap.deployed == D(1000) + D(1000)
    assert snap.open_risk_pct == (10 * 14 + 20 * 7) / D(2000)
    assert bbb.pct_of_portfolio == D("0.48")
    assert snap.day_change_pct == (D(20) + D(20)) / (10 * 102 + 20 * 49)
    assert not bbb.stop_hit
    hit = _snap(trades, {"AAA": MarketView(last=D(104)), "BBB": MarketView(last=D(56))})
    assert next(p for p in hit.positions if p.symbol == "BBB").stop_hit


def test_short_sizing_puts_the_stop_above_the_price():
    assert suggested_shares(D(1000), D(50), D(55), direction=-1) == 200
    assert suggested_shares(D(1000), D(50), D(45), direction=-1) == 0
    bad = check_buy(price=D(50), stop=D(45), shares=D(10), deployed=D(0), max_amount=D(100000),
                    risk_per_trade=D(1000), direction=-1)
    assert bad.blocking and bad.warnings[0].message == "Initial stop must be above the price"
    ok = check_buy(price=D(50), stop=D(55), shares=D(200), deployed=D(0), max_amount=D(100000),
                   risk_per_trade=D(1000), direction=-1)
    assert not ok.warnings and ok.risk_dollars == 1000 and ok.cost == 10000


def test_long_and_short_lots_never_share_a_position():
    lots = build_lots([buy(1, "XYZ", date(2026, 9, 1), 10, 40, 36), short(2, "XYZ", date(2026, 9, 5), 10, 41, 45)])
    pos = build_positions(lots)
    assert [(p.key, p.direction) for p in pos] == [("XYZ#0", 1), ("XYZ#1", -1)]


# ---------------------------------------------------------------- what needs doing, dividends, P/L curve
def test_short_attention_says_cover_and_lower_stop():
    trades = [short(1, "XYZ", date(2026, 10, 1), 40, 100, 110)]
    closes = [(date(2026, 10, 1) + timedelta(days=i), D(p)) for i, p in enumerate((98, 89))]
    snap = _snap(trades, {"XYZ": MarketView(last=D(90), closes=closes)})
    titles = [i.text for i in attention(snap, AttentionSettings())]
    assert "Cover 10 sh @1R" in titles and "Lower stop → $105.00" in titles
    hit = _snap(trades, {"XYZ": MarketView(last=D(111))})
    (top, *_) = attention(hit, AttentionSettings())
    assert top.text == "Stop hit — cover 40 sh" and top.detail == "Last $111.00 ≥ stop $110.00"
    near = _snap(trades, {"XYZ": MarketView(last=D("108.5"))})
    assert any(i.text.startswith("Within 2") for i in attention(near, AttentionSettings()))


def test_dividend_on_a_short_is_owed():
    trades = [short(1, "XYZ", date(2026, 10, 1), 40, 100, 110)]
    (p,) = pending_dividends(trades, [], [Dividend("XYZ", date(2026, 11, 3), D("0.25"), "yfinance")])
    assert p.shares == -40 and p.amount == D("-10.00") and p.owed


def test_pl_curve_counts_a_short_gain_as_the_price_falls():
    trades = [short(1, "XYZ", date(2026, 11, 2), 10, 100, 110), cover(2, "XYZ", date(2026, 11, 4), 4, 90, 1)]
    closes = {"XYZ": {date(2026, 11, 2): D(100), date(2026, 11, 3): D(95), date(2026, 11, 4): D(90)}}
    pts = {p.date: p for p in pl_curve(PriceBasis.build(trades), [], closes, date(2026, 11, 4))}
    assert pts[date(2026, 11, 3)].unrealized == 50
    assert pts[date(2026, 11, 4)].realized == 40 and pts[date(2026, 11, 4)].unrealized == 60
    assert pts[date(2026, 11, 4)].market_value == -540


def test_performance_groups_by_direction():
    lots = build_lots([buy(1, "AAA", date(2026, 9, 1), 10, 100, 90), sell(2, "AAA", date(2026, 9, 9), 10, 110, 1),
                       short(3, "BBB", date(2026, 9, 1), 10, 50, 55), cover(4, "BBB", date(2026, 9, 9), 10, 55, 3)])
    rows = group_performance(lots, [], "direction")
    assert [(r.label, r.n, r.stats.expectancy) for r in rows] == [
        ("Long", 1, D(1)), ("Short", 1, D(-1)), ("Long and short", 2, D(0))]
