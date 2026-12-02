"""Attention items: what each portfolio type says needs doing, and how a table row sums it up."""

from datetime import date
from decimal import Decimal as D

from trailhead.core.attention import AttentionSettings, Kind, Urgency, row_attention
from trailhead.core.dividends import DividendProposal
from trailhead.core.holdings import evaluate_holdings
from trailhead.core.models import Portfolio, Side, Trade
from trailhead.core.price_basis import PriceBasis
from trailhead.core.snapshot import MarketView, evaluate
from trailhead.core.splits import SplitProposal
from trailhead.portfolio_types.long_term.attention import attention as lt_attention
from trailhead.portfolio_types.stock_trading.attention import attention as st_attention
from trailhead.portfolio_types.stock_trading.attention import stop_hit_text

TODAY = date(2026, 11, 20)
SETTINGS = AttentionSettings()


def _buy(tid, sym, n, px, stop=None, target=None, pid=1):
    return Trade(tid, pid, sym, Side.BUY, date(2026, 10, 1), D(n), D(px),
                 initial_stop=None if stop is None else D(stop), target_price=None if target is None else D(target))


def test_two_stopped_out_lots_sum_on_the_row_but_not_on_each_lot():
    basis = PriceBasis.build([_buy(1, "W", 40, 50, 45), _buy(2, "W", 20, 52, 46)])
    snap = evaluate(Portfolio(1, "Swing", D(100000)), basis, [], {"W": MarketView(last=D(44))}, TODAY)
    items = st_attention(snap, SETTINGS)
    hits = [i for i in items if i.kind == Kind.STOP_HIT]
    assert sorted(i.text for i in hits) == ["Stop hit — sell 20 sh", "Stop hit — sell 40 sh"]  # each lot's card/alert
    row = row_attention(items, stop_hit_text)
    assert row is not None and row.text == "Stop hit — sell 60 sh" and row.buttons == [("stopout", "Record stop-out")]


def test_stock_trading_dividends_and_split_reviews_show_like_long_term():
    snap = evaluate(Portfolio(1, "Swing", D(100000)), PriceBasis.build([_buy(1, "W", 40, 50, 45)]), [],
                    {"W": MarketView(last=D(60))}, TODAY)
    key = snap.positions[0].key
    div = DividendProposal("W", date(2026, 11, 3), None, D("0.50"), D(40), "y")
    split = SplitProposal("W", date(2026, 11, 5), D("1.241"), D(40), date(2026, 10, 1))
    items = st_attention(snap, SETTINGS, {key: [div]}, {key: [split]})
    texts = {i.kind: i.text for i in items}
    assert texts[Kind.DIVIDEND] == "Confirm dividend $20.00" and texts[Kind.SPINOFF] == "Spin-off Nov 5?"
    assert not any(i.kind == Kind.ALL_CLEAR for i in items)  # something is due
    row = row_attention(items)
    assert ("spinoff", "Record spin-off") in row.buttons and ("dividend", "Confirm div") in row.buttons


def test_long_term_stop_target_near_and_no_price():
    pf = Portfolio(2, "Hold", D(0), type="long_term")
    trades = [_buy(1, "KO", 100, 60, stop=55, pid=2), _buy(2, "SCHD", 10, 25, target=27, pid=2),
              _buy(3, "VTI", 5, 200, stop=196, pid=2), _buy(4, "BRK.B", 1, 400, pid=2), _buy(5, "GC=F", 2, 2000, pid=2)]
    m = {"KO": MarketView(last=D(54)), "SCHD": MarketView(last=D("27.5")), "VTI": MarketView(last=D(199))}
    snap = evaluate_holdings(pf, PriceBasis.build(trades), [], m, {}, TODAY)
    items = lt_attention(snap, SETTINGS)
    by = {(i.symbol, i.kind): i for i in items}
    assert by[("KO", Kind.STOP_HIT)].text == "Stop hit — $55.00" and by[("KO", Kind.STOP_HIT)].urgency == Urgency.URGENT
    assert by[("SCHD", Kind.TARGET)].text == "Target reached — $27.00"
    assert by[("VTI", Kind.NEAR_STOP)].urgency == Urgency.WATCH  # 199 is within 2% of 196
    assert by[("BRK.B", Kind.NO_PRICE)].button == ("symbol", "Find symbol")
    assert by[("GC=F", Kind.NO_PRICE)].button is None  # bullion: no symbol to find
    manual = lt_attention(snap, AttentionSettings(flag_missing_prices=False))
    assert not any(i.kind == Kind.NO_PRICE for i in manual)  # manual-price mode: every price is typed by hand


def test_cash_items(tmp_path):
    from trailhead.core.models import CashAccount, CashAccountKind
    from trailhead.data.db import connect
    from trailhead.data.repo import Repos
    from trailhead.portfolio_types.cash.attention import account_key, attention
    from trailhead.portfolio_types.cash.service import load_cash

    repos = Repos.open(connect(tmp_path / "c.db"))
    p = repos.portfolios.create(Portfolio(None, "Cash", D(0), type="cash"))
    a = repos.cash_accounts.create(CashAccount(None, p.id, "Savings", CashAccountKind.SAVINGS, date(2026, 8, 1)),
                                   D(10000), D("0.04"))
    items = attention(load_cash(repos, p, TODAY))
    kinds = {i.kind: i for i in items}
    assert kinds[Kind.INTEREST].text.startswith("3 interest payments ~$")  # Aug, Sep, Oct
    assert kinds[Kind.INTEREST].key == account_key(a.id) and kinds[Kind.INTEREST].symbol == "Savings"
    assert kinds[Kind.TRUE_UP].text == "True up due"


def test_a_sold_holding_still_lists_its_pending_dividend():
    pf = Portfolio(2, "Hold", D(0), type="long_term")
    trades = [_buy(1, "SGDM", 10, 30, pid=2),
              Trade(2, 2, "SGDM", Side.SELL, date(2026, 11, 10), D(10), D(35), lot_id=1)]
    snap = evaluate_holdings(pf, PriceBasis.build(trades), [], {}, {}, TODAY)
    key = snap.holdings[0].key
    div = DividendProposal("SGDM", date(2026, 11, 3), None, D("0.40"), D(10), "y")
    items = lt_attention(snap, SETTINGS, {key: [div]})
    assert [i.title for i in items] == ["SGDM: Confirm dividend $4.00"]
