from datetime import date
from decimal import Decimal as D

from trailhead.core.attention import AttentionSettings, Kind, Urgency
from trailhead.core.equity import PLPoint
from trailhead.core.models import CashEvent, CashKind, Portfolio
from trailhead.core.price_basis import PriceBasis
from trailhead.core.snapshot import MarketView, evaluate
from trailhead.core.stats import PeriodKey, period_for
from trailhead.portfolio_types.stock_trading.attention import attention
from trailhead.portfolio_types.stock_trading.dashboard import build_summary

from .conftest import buy

TODAY = date(2026, 11, 20)


def _snap(market, cash=()):
    pf = Portfolio(1, "Swing", D(10000))
    trades = [buy(1, "AAA", date(2026, 10, 1), 10, 100, 90), buy(2, "BBB", date(2026, 10, 1), 10, 50, 45)]
    return evaluate(pf, PriceBasis.build(trades), list(cash), market, TODAY)


def test_stop_hit_risk_and_earnings_items():
    market = {"AAA": MarketView(last=D(89), prev_close=D(92), sector="Tech"),
              "BBB": MarketView(last=D(52), prev_close=D(51), next_earnings=date(2026, 11, 24))}
    snap = _snap(market, [CashEvent(1, 1, date(2026, 11, 2), CashKind.DIVIDEND, D(4), "BBB"),
                          CashEvent(2, 1, date(2025, 11, 2), CashKind.DIVIDEND, D(9), "BBB")])
    curve = [PLPoint(TODAY, D(-90), D(0), D(-94), D(4), D(1410))]
    items = attention(snap, AttentionSettings(open_risk_warn_pct=D("0.01")))
    s = build_summary(snap, curve, period_for(PeriodKey.YTD, TODAY), items, open_risk_warn=D("0.01"))
    titles = [a.title for a in s.attention]
    assert titles[0] == "AAA: Stop hit — sell 10 sh"
    assert s.attention[0].urgency == Urgency.URGENT and s.attention[0].button == ("stopout", "Record stop-out")
    assert any(t.startswith("Open risk") for t in titles)
    assert "BBB: Earnings in 4 days" in titles
    assert not any(t.startswith("No sells") for t in titles)
    # earnings use the one "Earnings within days" setting (7), not a longer Dashboard window
    later = _snap({**market, "BBB": MarketView(last=D(52), next_earnings=date(2026, 12, 1))})
    assert not any(i.kind == Kind.EARNINGS for i in attention(later, AttentionSettings()))
    assert s.income == D(4)  # only this year's dividend
    assert s.period_pl == D(-90) and s.value == D(1410)
    assert s.day_change == D(-30 + 10)
    assert {h.symbol: h.sector for h in s.holdings} == {"AAA": "Tech", "BBB": None}
    assert s.subtitle == "2 open positions"


def test_on_plan_item_when_nothing_due():
    market = {"AAA": MarketView(last=D(101), prev_close=D(100)), "BBB": MarketView(last=D(51), prev_close=D(50))}
    snap = _snap(market)
    items = attention(snap, AttentionSettings(open_risk_warn_pct=D("0.5")))
    s = build_summary(snap, [], period_for(PeriodKey.YTD, TODAY), items, open_risk_warn=D("0.5"))
    assert [a.title for a in s.attention] == ["No sells or stop raises due"]
    assert s.period_pl == 0 and not s.open_risk_warn
