"""Made-up sample data for screenshots: Swing trades (Stock Trading), Retirement (Long-term Holdings) and
Emergency fund (Cash) portfolios with invented prices, trades, dividends and interest. No real holdings.

    uv run python tools/sample_data.py /tmp/sample.db
    uv run trailhead --db /tmp/sample.db

Dates are fixed around TODAY (2026-12-01) so screenshots come out the same each time. Prices are synthetic and
deterministic (seeded); don't refresh prices in the app, or Yahoo's real quotes will overwrite them.
"""

import random
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal as D  # noqa: N817 (as in the tests)
from pathlib import Path

from trailhead.core.models import (
    Bar,
    CashAccount,
    CashAccountKind,
    CashEvent,
    CashKind,
    CashLink,
    CashTxn,
    CashTxnKind,
    Direction,
    Dividend,
    Instrument,
    Portfolio,
    Quote,
    Side,
    StopChange,
    StopReason,
    Trade,
)
from trailhead.data.db import connect
from trailhead.data.repo import Repos

# Portfolio names that can't be mistaken for the type names in the manual's screenshots
SWING, LONG_TERM, CASH = "Swing trades", "Retirement", "Emergency fund"
TODAY = date(2026, 12, 1)
START = date(2025, 11, 3)
rng = random.Random(7)


def q2(x: float) -> D:
    return D(str(round(x, 2)))


def path(anchors: list[tuple[date, float]], noise: float = 0.012) -> dict[date, float]:
    """Daily closes through anchor points (linear between them) plus a mean-reverting random swing that fades to
    zero at each anchor, so anchors are hit exactly."""
    out, d = {}, anchors[0][0]
    i = 0
    dev = 0.0
    while d <= anchors[-1][0]:
        if d.weekday() < 5:
            while i + 1 < len(anchors) - 1 and d > anchors[i + 1][0]:
                i += 1
            (d0, p0), (d1, p1) = anchors[i], anchors[i + 1]
            t = (d - d0).days / max(1, (d1 - d0).days)
            base = p0 + (p1 - p0) * min(1.0, max(0.0, t))
            dev = 0.93 * dev + rng.gauss(0, noise)
            fade = min(1.0, (d - d0).days / 6, (d1 - d).days / 6) if d1 > d else 0.0
            out[d] = base * (1 + dev * max(0.0, fade))
        d += timedelta(days=1)
    return out


def bars(closes: dict[date, float]) -> list[Bar]:
    out, prev = [], None
    for d, c in sorted(closes.items()):
        o = prev if prev is not None else c
        hi, lo = max(o, c) * (1 + abs(rng.gauss(0, 0.004))), min(o, c) * (1 - abs(rng.gauss(0, 0.004)))
        out.append(Bar(d, q2(o), q2(hi), q2(lo), q2(c), rng.randint(2_000_000, 9_000_000)))
        prev = c
    return out


def market(r: Repos, sym: str, name: str, sector: str, anchors, last_pct: float = 0.006, **inst) -> dict:
    closes = path(anchors)
    r.market.upsert_bars(sym, bars(closes))
    last_day = max(closes)
    c = closes[last_day]
    r.market.upsert_quote(Quote(sym, q2(c * (1 + last_pct)), q2(c), datetime(2026, 12, 1, 15, 30), "yfinance"))
    r.market.upsert_instrument(Instrument(sym, name, sector, updated_at=datetime(2026, 12, 1, 9), **inst))
    return closes


def main(out: Path) -> None:
    rng.seed(7)  # the same data on every call, not only the first in a process
    out.unlink(missing_ok=True)
    r = Repos.open(connect(out))
    r.settings.set("market.provider", "yfinance")
    r.settings.set("market.status", {"attempt": "2026-12-01T15:30:00", "success": "2026-12-01T15:30:00",
                                     "ok": True, "source": "yfinance", "errors": [], "quotes": 12})

    # ---------------------------------------------------------------- Swing (Stock Trading)
    sw = r.portfolios.create(Portfolio(None, SWING, D(100000), D("0.01")))
    m = {}
    m["NVDA"] = market(r, "NVDA", "NVIDIA Corporation", "Technology",
                       [(START, 140), (date(2026, 6, 15), 120), (date(2026, 7, 10), 128.4), (date(2026, 9, 14), 145),
                        (date(2026, 10, 20), 152), (TODAY, 158.6)], 0.012)
    m["MSFT"] = market(r, "MSFT", "Microsoft Corporation", "Technology",
                       [(START, 410), (date(2026, 8, 3), 402), (date(2026, 9, 2), 425.5), (TODAY, 431)], 0.004)
    m["AXON"] = market(r, "AXON", "Axon Enterprise, Inc.", "Industrials",
                       [(START, 520), (date(2026, 10, 6), 610), (TODAY, 636)], 0.009)
    m["ANET"] = market(r, "ANET", "Arista Networks, Inc.", "Technology",
                       [(START, 95), (date(2026, 9, 21), 104), (date(2026, 10, 29), 112.2), (TODAY, 118)], 0.015)
    m["W"] = market(r, "W", "Wayfair Inc.", "Consumer Cyclical",
                    [(START, 40), (date(2026, 2, 2), 43.18), (date(2026, 2, 20), 46.1), (date(2026, 4, 15), 52.0),
                     (TODAY, 49)])
    m["CRM"] = market(r, "CRM", "Salesforce, Inc.", "Technology",
                      [(START, 260), (date(2026, 3, 2), 250), (date(2026, 3, 19), 237.5), (TODAY, 255)])
    m["ORCL"] = market(r, "ORCL", "Oracle Corporation", "Technology",
                       [(START, 150), (date(2026, 4, 6), 160), (date(2026, 5, 4), 168.1), (date(2026, 6, 22), 184.3),
                        (date(2026, 7, 24), 171), (TODAY, 190)])

    def buy(sym, d, n, px, stop, strat="Breakout", tf="Weekly/Daily", plan="1-3-6"):
        return r.trades.add(Trade(None, sw.id, sym, Side.BUY, d, D(n), D(str(px)), initial_stop=D(str(stop)),
                                  strategy=strat, timeframe=tf, exit_plan=plan))

    def short(sym, d, n, px, stop, strat="Breakout", tf="Weekly/Daily", plan="1-3-6"):
        """A short sale: the stop is above the price; `sell` on its lot records a cover."""
        return r.trades.add(Trade(None, sw.id, sym, Side.BUY, d, D(n), D(str(px)), initial_stop=D(str(stop)),
                                  strategy=strat, timeframe=tf, exit_plan=plan, direction=Direction.SHORT))

    def sell(b, d, n, px, stop_out=False):
        r.trades.add(Trade(None, sw.id, b.symbol, Side.SELL, d, D(n), D(str(px)), lot_id=b.id,
                           exit_reason="STOP" if stop_out else None))

    w = buy("W", date(2026, 2, 2), 48, 43.18, 40.26, "Pullback", "Monthly/Weekly")
    sell(w, date(2026, 2, 20), 12, 46.10)
    sell(w, date(2026, 4, 15), 36, 52.00)
    crm = buy("CRM", date(2026, 3, 2), 40, 250, 238)
    sell(crm, date(2026, 3, 19), 40, 237.50, stop_out=True)
    orcl = buy("ORCL", date(2026, 4, 6), 120, 160, 152, "Breakout", "Monthly/Weekly")
    sell(orcl, date(2026, 5, 4), 30, 168.10)
    sell(orcl, date(2026, 6, 22), 30, 184.30)
    sell(orcl, date(2026, 7, 24), 60, 171.00)
    nv = buy("NVDA", date(2026, 6, 15), 60, 120, 112)
    sell(nv, date(2026, 7, 10), 15, 128.40)
    sell(nv, date(2026, 9, 14), 15, 145.00)
    r.stops.add(StopChange(None, nv.id, date(2026, 9, 14), D(136), StopReason.LADDER_CONFIRMED))
    ms = buy("MSFT", date(2026, 8, 3), 48, 402, 386, "Pullback", "Daily/Hourly")
    sell(ms, date(2026, 9, 2), 12, 425.50)
    r.stops.add(StopChange(None, ms.id, date(2026, 9, 2), D(402), StopReason.LADDER_CONFIRMED))
    buy("AXON", date(2026, 10, 6), 24, 610, 580)
    an = buy("ANET", date(2026, 9, 21), 160, 104, 98, "Breakout", "Monthly/Weekly")
    sell(an, date(2026, 10, 29), 40, 112.20)

    # shorts: one open (¼ covered at 1R, stop lowered to −0.5R), one closed
    m["INTC"] = market(r, "INTC", "Intel Corporation", "Technology",
                       [(START, 22), (date(2026, 10, 13), 24.0), (date(2026, 11, 6), 22.45), (TODAY, 21.55)], -0.006)
    it = short("INTC", date(2026, 10, 13), 400, 24.00, 25.50, "Breakout", "Weekly/Daily")
    sell(it, date(2026, 11, 6), 100, 22.45)
    r.stops.add(StopChange(None, it.id, date(2026, 11, 6), D("24.75"), StopReason.LADDER_CONFIRMED))
    m["NKE"] = market(r, "NKE", "NIKE, Inc.", "Consumer Cyclical",
                      [(START, 84), (date(2026, 4, 20), 80.0), (date(2026, 5, 5), 75.9), (date(2026, 6, 2), 72.1),
                       (TODAY, 70)])
    nk = short("NKE", date(2026, 4, 20), 248, 80.00, 84.00, "Reversion", "Weekly/Daily")
    sell(nk, date(2026, 5, 5), 62, 75.90)
    sell(nk, date(2026, 6, 2), 186, 72.10)

    # more closed trades, so the statistics and the Performance view have something to compare
    closed = [  # symbol, name, sector, strategy, time frame, plan, (buy date, price, stop, shares), sales
        ("AAPL", "Apple Inc.", "Technology", "Pullback", "Weekly/Daily", "1-3-6",
         (date(2026, 1, 12), 230, 222, 124), [(date(2026, 1, 29), 31, 238.00), (date(2026, 2, 20), 93, 230.00, True)]),
        ("TSLA", "Tesla, Inc.", "Consumer Cyclical", "Reversion", "Daily/Hourly", "1-2-3",
         (date(2026, 3, 9), 210, 198, 80), [(date(2026, 3, 16), 80, 197.00, True)]),
        ("COST", "Costco Wholesale Corporation", "Consumer Defensive", "Pullback", "Monthly/Weekly", "1-3-6",
         (date(2026, 2, 17), 900, 860, 24), [(date(2026, 3, 20), 6, 940.00), (date(2026, 5, 15), 6, 1020.00),
                                             (date(2026, 6, 30), 12, 990.00)]),
        ("AMD", "Advanced Micro Devices, Inc.", "Technology", "Breakout", "Daily/Hourly", "1-2-3",
         (date(2026, 5, 11), 140, 134, 164), [(date(2026, 5, 20), 41, 146.00), (date(2026, 6, 1), 41, 152.00),
                                              (date(2026, 6, 10), 41, 158.00), (date(2026, 6, 24), 41, 163.50)]),
        ("JPM", "JPMorgan Chase & Co.", "Financial Services", "Breakout", "Weekly/Daily", "1-3-6",
         (date(2026, 7, 6), 250, 240, 100), [(date(2026, 7, 21), 100, 239.00, True)]),
        ("LLY", "Eli Lilly and Company", "Healthcare", "Pullback", "Weekly/Daily", "1-3-6",
         (date(2026, 8, 10), 780, 750, 32), [(date(2026, 8, 25), 8, 810.00), (date(2026, 9, 18), 24, 800.00)]),
        ("META", "Meta Platforms, Inc.", "Communication Services", "Reversion", "Weekly/Daily", "1-3-6",
         (date(2026, 9, 8), 600, 580, 48), [(date(2026, 9, 22), 12, 620.00), (date(2026, 10, 20), 36, 655.00)]),
    ]
    for sym, name, sector, strat, tf, plan, (bd, bpx, bstop, n), sales in closed:
        anchors = [(START, bpx * 0.95), (bd, bpx), *[(sd, spx) for sd, _q, spx, *_ in sales],
                   (TODAY, sales[-1][2] * 1.03)]
        m[sym] = market(r, sym, name, sector, anchors)
        b = buy(sym, bd, n, bpx, bstop, strat, tf, plan)
        for sd, q, spx, *stop_out in sales:
            sell(b, sd, q, spx, bool(stop_out))

    # ---------------------------------------------------------------- Long-term
    lt = r.portfolios.create(Portfolio(None, LONG_TERM, D(0), type="long_term"))
    holdings = [
        ("SCHD", "Schwab U.S. Dividend Equity ETF", "Income", date(2024, 3, 4), 800, 25.10, 27.4, D("0.26"), 3),
        ("KO", "The Coca-Cola Company", "Equity", date(2023, 6, 1), 150, 58.00, 69.5, D("0.51"), 3),
        ("VTI", "Vanguard Total Stock Market ETF", "Equity", date(2022, 9, 12), 60, 196.0, 318.0, D("0.93"), 3),
        ("JEPI", "JPMorgan Equity Premium Income ETF", "Income", date(2025, 1, 6), 300, 57.2, 58.1, D("0.38"), 0),
    ]
    for sym, name, kind, d, n, px, now, div, month0 in holdings:
        market(r, sym, name, "Financial Services" if kind == "Income" else "Consumer Defensive" if sym == "KO"
               else "Diversified", [(START, now * 0.9), (date(2026, 1, 20), now * 0.93), (date(2026, 4, 8), now * 0.84),
                (date(2026, 7, 15), now * 0.97), (date(2026, 8, 20), now * 0.92), (TODAY, now)], 0.003,
               div_yield=D(str(round(float(div) * (12 if sym == "JEPI" else 4) / now, 4))),
               annual_dividend=div * (12 if sym == "JEPI" else 4))
        r.trades.add(Trade(None, lt.id, sym, Side.BUY, d, D(n), D(str(px)), asset_type=kind))
        months = range(1, 12) if sym == "JEPI" else [m_ for m_ in range(1, 12) if m_ % 3 == month0 % 3]
        divs = []
        for mo in months:
            ex = date(2026, mo, 10)
            while ex.weekday() >= 5:
                ex += timedelta(days=1)
            pay = ex + timedelta(days=5)
            divs.append(Dividend(sym, ex, div, "yfinance", pay))
            if pay < TODAY:
                r.cash.add(CashEvent(None, lt.id, pay, CashKind.DIVIDEND, (div * n).quantize(D("0.01")), sym, ex,
                                     f"{n} sh × {div}"))
        r.market.upsert_dividends(divs)

    # ---------------------------------------------------------------- Savings (Cash)
    cp = r.portfolios.create(Portfolio(None, CASH, D(0), type="cash"))
    acct = r.cash_accounts.create(CashAccount(None, cp.id, "High-yield savings", CashAccountKind.SAVINGS,
                                              date(2026, 1, 2), "Ally"), D(25000), D("0.040"))
    bal = D(25000)
    for mo in range(1, 12):
        end = (date(2026, mo + 1, 1) - timedelta(days=1)) if mo < 12 else date(2026, 12, 31)
        interest = (bal * D("0.040") / 12).quantize(D("0.01"))
        r.cash_accounts.add(CashTxn(None, acct.id, end, CashTxnKind.INTEREST, interest, period_end=end))
        bal += interest
    r.cash_accounts.link(CashLink(sw.id, acct.id, date(2026, 10, 1)))  # from before the INTC short: sale and cover
    r.conn.close()
    print("wrote", out)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
