"""Storing short trades: the direction column (migration 010) and the repo's rules for shorts."""

from datetime import date
from decimal import Decimal as D

import pytest

from trailhead.core.models import CashLink, Direction, Portfolio, Side, Trade
from trailhead.data.repo import RepoError
from trailhead.portfolio_types.cash.service import linked_flows
from trailhead.portfolio_types.spinoffs import SHORT_SPINOFF, record_trading_spinoff


def _short(pid, shares=40, price="100", stop="110", d=date(2026, 10, 1), symbol="XYZ"):
    return Trade(None, pid, symbol, Side.BUY, d, D(shares), D(price), initial_stop=D(stop), direction=Direction.SHORT)


def _swing(repos):
    return repos.portfolios.create(Portfolio(None, "Swing trades", D(100000)))


def test_short_round_trips_and_a_cover_takes_its_lots_direction(repos):
    p = _swing(repos)
    s = repos.trades.add(_short(p.id))
    c = repos.trades.add(Trade(None, p.id, "XYZ", Side.SELL, date(2026, 10, 9), D(10), D(88), lot_id=s.id))
    assert c.direction == Direction.SHORT and c.label == "COVER" and s.label == "SHORT"
    assert [t.direction for t in repos.trades.list(p.id)] == [Direction.SHORT, Direction.SHORT]
    assert s.cash_flow == 4000 and c.cash_flow == -880


def test_short_rules(repos):
    p = _swing(repos)
    with pytest.raises(RepoError, match="above the price"):
        repos.trades.add(_short(p.id, stop="95"))
    lt = repos.portfolios.create(Portfolio(None, "Retirement", D(0), type="long_term"))
    with pytest.raises(RepoError, match="Only a Stock Trading portfolio"):
        repos.trades.add(_short(lt.id))
    repos.trades.add(Trade(None, p.id, "XYZ", Side.BUY, date(2026, 9, 1), D(10), D(90), initial_stop=D(85)))
    with pytest.raises(RepoError, match="XYZ is held long in this portfolio"):
        repos.trades.add(_short(p.id))


def test_a_short_can_follow_a_closed_long(repos):
    p = _swing(repos)
    b = repos.trades.add(Trade(None, p.id, "XYZ", Side.BUY, date(2026, 9, 1), D(10), D(90), initial_stop=D(85)))
    repos.trades.add(Trade(None, p.id, "XYZ", Side.SELL, date(2026, 9, 20), D(10), D(99), lot_id=b.id))
    assert repos.trades.add(_short(p.id)).is_short


def test_a_lot_with_covers_cannot_switch_direction(repos):
    p = _swing(repos)
    s = repos.trades.add(_short(p.id))
    repos.trades.add(Trade(None, p.id, "XYZ", Side.SELL, date(2026, 10, 9), D(10), D(88), lot_id=s.id))
    from dataclasses import replace

    with pytest.raises(RepoError, match="long and short"):
        repos.trades.update(replace(s, direction=Direction.LONG, initial_stop=D(90)))


def test_linked_cash_credits_a_short_and_debits_its_cover(repos):
    p = _swing(repos)
    s = repos.trades.add(_short(p.id))
    repos.trades.add(Trade(None, p.id, "XYZ", Side.SELL, date(2026, 10, 9), D(10), D(88), lot_id=s.id))
    flows = linked_flows(repos, [CashLink(p.id, 7, date(2026, 1, 1))])[7]
    assert [(f.kind, f.amount) for f in flows] == [("SHORT", D(4000)), ("COVER", D(-880))]


def test_spin_offs_are_refused_on_a_short(repos):
    from trailhead.portfolio_types.loaded import load_portfolio

    p = _swing(repos)
    repos.trades.add(_short(p.id))
    loaded = load_portfolio(repos, p, date(2026, 11, 20))
    (pv,) = loaded.snapshot.positions
    with pytest.raises(RepoError, match="short position"):
        record_trading_spinoff(repos, p.id, pv, "NEWCO", date(2026, 11, 2), D(10), D("0.2"))
    assert "short position" in SHORT_SPINOFF
