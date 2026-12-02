"""load_portfolio: one call gives every portfolio type's snapshot, pending proposals and attention items."""

from datetime import date, datetime
from decimal import Decimal as D

import pytest

from trailhead.alerts.service import collect_new_alerts
from trailhead.core.attention import Kind
from trailhead.core.models import CashAccount, CashAccountKind, Dividend, Portfolio, Quote, Side, Trade
from trailhead.data.db import connect
from trailhead.data.repo import Repos
from trailhead.portfolio_types.loaded import load_portfolio

TODAY = date(2026, 11, 20)


@pytest.fixture
def repos(tmp_path):
    return Repos.open(connect(tmp_path / "t.db"))


def _stock(repos, type_="stock_trading", last="113.90"):
    p = repos.portfolios.create(Portfolio(None, "P", D(100000), type=type_))
    repos.trades.add(Trade(None, p.id, "NVDA", Side.BUY, date(2026, 6, 2), D(100), D(120), initial_stop=D(114)))
    repos.market.upsert_quote(Quote("NVDA", D(last), D(118), datetime(2026, 11, 20, 10), "yfinance"))
    repos.market.upsert_dividends([Dividend("NVDA", date(2026, 9, 11), D("0.01"), "yfinance")])
    repos.splits.upsert_market([("NVDA", date(2026, 7, 1), D(2), "yfinance")])
    return p


@pytest.mark.parametrize("type_", ["stock_trading", "long_term"])
def test_positions_come_with_their_proposals_and_attention(repos, type_):
    p = _stock(repos, type_)
    loaded = load_portfolio(repos, p, TODAY)
    key = loaded.snapshot.open_positions[0].key if type_ == "stock_trading" else loaded.snapshot.open_holdings[0].key
    assert [d.ex_date for d in loaded.pending_divs[key]] == [date(2026, 9, 11)]
    assert [s.ex_date for s in loaded.pending_splits[key]] == [date(2026, 7, 1)]
    kinds = {i.kind for i in loaded.attention}
    assert {Kind.STOP_HIT, Kind.DIVIDEND, Kind.SPLIT} <= kinds


def test_cash_portfolio_loads_through_the_same_call(repos):
    p = repos.portfolios.create(Portfolio(None, "Savings", D(0), type="cash"))
    repos.cash_accounts.create(CashAccount(None, p.id, "HYSA", CashAccountKind.SAVINGS, date(2026, 1, 2)),
                               D(5000), D("0.04"))
    loaded = load_portfolio(repos, p, TODAY)
    assert loaded.snapshot.balance >= D(5000)
    assert loaded.pending_divs == {} and loaded.pending_splits == {}


def test_alerts_read_the_loaded_attention_for_every_type(repos):
    _stock(repos, "stock_trading")
    _stock(repos, "long_term")
    repos.portfolios.create(Portfolio(None, "Savings", D(0), type="cash"))
    fresh = collect_new_alerts(repos, TODAY)
    assert sorted(a.kind.value for a in fresh) == ["STOP_HIT", "STOP_HIT"]  # dividends and splits aren't alerts
    assert collect_new_alerts(repos, TODAY) == []  # announced once
