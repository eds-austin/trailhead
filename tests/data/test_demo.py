import re
import sqlite3
import time
from datetime import date, timedelta
from decimal import Decimal as D

import pytest

from trailhead.core.positions import build_lots
from trailhead.core.stats import closed_lot_units
from trailhead.data.db import connect
from trailhead.data.repo import Repos
from trailhead.demo import CASH, LONG_TERM, SAMPLE_TODAY, SWING, add_months, build_demo

LATER = date(2027, 5, 19)  # a Wednesday, 24 weeks and a day after the sample day
WEEKEND = date(2027, 3, 14)  # a Sunday


def _rows(path) -> list[str]:
    """The database as SQL, without the wall-clock times the repos stamp on new rows."""
    now = re.compile(rf"'{date.today().isoformat()}T[0-9:.]+'")
    conn = sqlite3.connect(path)
    try:
        return [now.sub("'NOW'", line) for line in conn.iterdump()]
    finally:
        conn.close()


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """One database per day, built once for the module (each takes about a second)."""
    out = {}
    for day in (SAMPLE_TODAY, LATER, WEEKEND):
        path = tmp_path_factory.mktemp("demo") / "demo.db"
        build_demo(path, day)
        out[day] = path
    return out


def _open(path) -> Repos:
    return Repos.open(connect(path, migrate_db=False))


def _closed(path) -> list[tuple]:
    r = _open(path)
    try:
        sw = next(p for p in r.portfolios.list() if p.name == SWING)
        lots = build_lots(r.trades.list(sw.id), r.stops.list_for_portfolio(sw.id))
        return sorted((u.label, u.r, u.pl) for u in closed_lot_units(lots))
    finally:
        r.conn.close()


def test_the_same_day_gives_the_same_data(built, tmp_path):
    time.sleep(1.1)  # a later second, so the rows' creation times differ
    again = tmp_path / "again.db"
    build_demo(again, SAMPLE_TODAY)
    assert _rows(again) == _rows(built[SAMPLE_TODAY])


def test_it_has_the_three_sample_portfolios(built):
    r = _open(built[LATER])
    try:
        assert [p.name for p in r.portfolios.list()] == [SWING, LONG_TERM, CASH]
    finally:
        r.conn.close()


@pytest.mark.parametrize("day", [LATER, WEEKEND])
def test_moving_the_data_keeps_every_closed_trade_the_same(built, day):
    assert _closed(built[day]) == _closed(built[SAMPLE_TODAY])


@pytest.mark.parametrize("day", [SAMPLE_TODAY, LATER, WEEKEND])
def test_trades_and_prices_fall_on_weekdays_up_to_today(built, day):
    r = _open(built[day])
    try:
        trades = [t for p in r.portfolios.list() for t in r.trades.list(p.id)]
        assert all(t.trade_date.weekday() < 5 and t.trade_date <= day for t in trades)
        last_weekday = day - timedelta(days=max(0, day.weekday() - 4))
        for sym in {t.symbol for t in trades}:
            bars = r.market.bars(sym)
            assert all(b.date.weekday() < 5 for b in bars)
            assert bars[-1].date == last_weekday  # the made-up prices are never days old
            assert r.market.get_quote(sym).as_of.date() == last_weekday
    finally:
        r.conn.close()


@pytest.mark.parametrize("day", [LATER, WEEKEND])
def test_interest_lands_on_month_ends_before_today(built, day):
    r = _open(built[day])
    try:
        [acct] = r.cash_accounts.list()
        interest = [t for t in r.cash_accounts.txns([acct.id])[acct.id] if t.kind.name == "INTEREST"]
        assert len(interest) == 11
        assert all((t.txn_date + timedelta(days=1)).day == 1 and t.txn_date < day for t in interest)
        assert interest[-1].txn_date == date(day.year, day.month, 1) - timedelta(days=1)  # last month's end
    finally:
        r.conn.close()


def test_it_will_not_write_over_a_database(tmp_path):
    path = tmp_path / "taken.db"
    path.write_bytes(b"")
    with pytest.raises(FileExistsError):
        build_demo(path, SAMPLE_TODAY)


@pytest.mark.parametrize(("d", "n", "expected"), [
    (date(2026, 1, 31), 1, date(2026, 2, 28)),
    (date(2026, 11, 10), 2, date(2027, 1, 10)),
    (date(2026, 3, 10), -3, date(2025, 12, 10)),
])
def test_add_months(d, n, expected):
    assert add_months(d, n) == expected


def test_the_swing_book_has_a_dozen_or_so_open_positions_worth_about_100k(built):
    from trailhead.portfolio_types.stock_trading.service import load_snapshot

    r = _open(built[SAMPLE_TODAY])
    try:
        sw = next(p for p in r.portfolios.list() if p.name == SWING)
        snap = load_snapshot(r, sw, SAMPLE_TODAY)
        open_ = snap.open_positions
        assert 12 <= len(open_) <= 15
        assert 1 <= sum(p.is_short for p in open_) <= 2
        assert 90_000 <= snap.value <= 110_000
        assert snap.deployed <= sw.max_amount * D("0.9")  # under the 90% where the Deployed bar turns amber
        lots = [lv.lot for p in open_ for lv in p.open_views]
        assert len({lot.strategy for lot in lots}) >= 3 and len({lot.timeframe for lot in lots}) >= 3
    finally:
        r.conn.close()
