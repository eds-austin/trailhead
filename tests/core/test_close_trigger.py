"""Milestones (sales, stop raises, next target) trigger on a daily close above the level, not an intraday cross."""

from datetime import UTC, date, datetime
from decimal import Decimal as D

from trailhead.core.models import Portfolio, Side, Trade
from trailhead.core.price_basis import PriceBasis
from trailhead.core.r_engine import ActionKind
from trailhead.core.snapshot import MarketView, evaluate

TODAY = date(2026, 11, 20)


def _lot(mv):
    p = Portfolio(1, "Swing", D(100000), D("0.01"))
    buy = Trade(1, 1, "W", Side.BUY, date(2026, 11, 2), D(100), D(40), initial_stop=D(38), exit_plan="1-3-6")
    snap = evaluate(p, PriceBasis.build([buy]), [], {"W": mv}, TODAY)
    return snap.positions[0]


def test_an_intraday_cross_or_live_price_above_1r_is_not_a_trigger():
    # 1R = 42. The live quote is 42.50 and an intraday high hit 43, but every close stayed below 42.
    pv = _lot(MarketView(last=D("42.50"), closes=[(date(2026, 11, 18), D("41.80")), (date(2026, 11, 19), D("41.95"))]))
    kinds = {a.kind for a in pv.actions}
    assert ActionKind.SELL_TRANCHE not in kinds and ActionKind.RAISE_STOP not in kinds
    assert pv.next_target == D(42)  # still the 1R target


def test_a_close_above_1r_triggers_the_sale_and_the_raise():
    pv = _lot(MarketView(last=D("41.50"), closes=[(date(2026, 11, 19), D("42.10"))]))  # fell back after the close
    kinds = {a.kind for a in pv.actions}
    assert ActionKind.SELL_TRANCHE in kinds and ActionKind.RAISE_STOP in kinds
    assert pv.next_target == D(44)


def test_a_hand_entered_price_counts_as_a_close():
    pv = _lot(MarketView(last=D("42.50"), is_manual=True))  # manual mode: no history at all
    assert ActionKind.SELL_TRANCHE in {a.kind for a in pv.actions}


def test_todays_bar_is_left_out_while_the_market_is_open(tmp_path):
    from trailhead.core.models import Bar
    from trailhead.data.db import connect
    from trailhead.data.repo import Repos
    from trailhead.portfolio_types.stock_trading.service import completed_closes

    repos = Repos.open(connect(tmp_path / "c.db"))
    repos.market.upsert_bars("W", [Bar(date(2026, 11, 19), D(40), D(41), D(39), D("40.50"), 1),
                                   Bar(date(2026, 11, 20), D(41), D(43), D(40), D("42.60"), 1)])  # partial bar
    open_ = datetime(2026, 11, 20, 17, 0, tzinfo=UTC)  # 12:00 in New York
    after = datetime(2026, 11, 20, 21, 30, tzinfo=UTC)  # 4:30 PM in New York
    assert [d for d, _ in completed_closes(repos, ["W"], None, open_)["W"]] == [date(2026, 11, 19)]
    assert [d for d, _ in completed_closes(repos, ["W"], None, after)["W"]] == [date(2026, 11, 19),
                                                                              date(2026, 11, 20)]
    repos.conn.close()
