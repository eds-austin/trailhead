"""Made-up demo data: Swing trades (Stock Trading), Retirement (Long-term Holdings) and Emergency fund (Cash)
portfolios with invented prices, trades, dividends and interest. No real holdings.

The data was written around SAMPLE_TODAY (2026-12-01). build_demo() moves it to any other day:

- trades, stops and price anchors move by whole weeks, so a trade made on a Tuesday is still on a Tuesday;
- monthly events (dividends, savings interest) move by whole months, so interest still lands on a month end;
- prices continue past the moved "today" up to the real one, so the last close is never days old.

On SAMPLE_TODAY itself nothing moves, so the manual's screenshots (tools/screenshots.py) come out the same each time.
The numbers are random but seeded: the same day always gives the same database.
"""

from __future__ import annotations

import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal as D  # noqa: N817 (as in the tests)
from pathlib import Path

from .core.models import (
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
from .data.db import connect
from .data.repo import Repos

# Portfolio names that can't be mistaken for the type names in the manual's screenshots
SWING, LONG_TERM, CASH = "Swing trades", "Retirement", "Emergency fund"
SAMPLE_TODAY = date(2026, 12, 1)
SEED = 7


def q2(x: float) -> D:
    return D(str(round(x, 2)))


def add_months(d: date, n: int) -> date:
    first = month_after(d, n)
    last_day = (month_after(first, 1) - timedelta(days=1)).day
    return first.replace(day=min(d.day, last_day))


def month_after(d: date, n: int) -> date:
    """The first day of the month n months after d's."""
    y, m = divmod(d.month - 1 + n, 12)
    return date(d.year + y, m + 1, 1)


def last_weekday(d: date) -> date:
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


class _Calendar:
    """Moves the sample's fixed dates to `today` (see the module docstring)."""

    def __init__(self, today: date):
        self.today = today
        self.weeks = (today - SAMPLE_TODAY).days // 7  # never past today
        self.months = (today.year - SAMPLE_TODAY.year) * 12 + today.month - SAMPLE_TODAY.month
        self.sample_today = self.d(SAMPLE_TODAY.year, SAMPLE_TODAY.month, SAMPLE_TODAY.day)
        self.start = self.d(2025, 11, 3)
        self.as_of = last_weekday(today)  # when the made-up prices were "fetched"

    def d(self, y: int, m: int, day: int) -> date:
        """A trade, stop or price date: moved by whole weeks."""
        return date(y, m, day) + timedelta(weeks=self.weeks)

    def monthly(self, y: int, m: int, day: int) -> date:
        """A dividend or interest date: moved by whole months."""
        return add_months(date(y, m, day), self.months)

    def at(self, hour: int, minute: int = 0) -> datetime:
        return datetime.combine(self.as_of, time(hour, minute))


class _Builder:
    def __init__(self, r: Repos, cal: _Calendar, seed: int = SEED):
        self.r, self.cal = r, cal
        self.rng = random.Random(seed)

    def path(self, anchors: list[tuple[date, float]], noise: float = 0.012) -> dict[date, float]:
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
                dev = 0.93 * dev + self.rng.gauss(0, noise)
                fade = min(1.0, (d - d0).days / 6, (d1 - d).days / 6) if d1 > d else 0.0
                out[d] = base * (1 + dev * max(0.0, fade))
            d += timedelta(days=1)
        return out

    def bars(self, closes: dict[date, float]) -> list[Bar]:
        out, prev = [], None
        for d, c in sorted(closes.items()):
            o = prev if prev is not None else c
            hi = max(o, c) * (1 + abs(self.rng.gauss(0, 0.004)))
            lo = min(o, c) * (1 - abs(self.rng.gauss(0, 0.004)))
            out.append(Bar(d, q2(o), q2(hi), q2(lo), q2(c), self.rng.randint(2_000_000, 9_000_000)))
            prev = c
        return out

    def market(self, sym: str, name: str, sector: str, anchors, last_pct: float = 0.006, **inst) -> dict:
        """Price history through `anchors`, which end on the moved sample day; carried on flat to the real today."""
        if self.cal.today > anchors[-1][0]:
            anchors = [*anchors, (self.cal.today, anchors[-1][1])]
        closes = self.path(anchors)
        self.r.market.upsert_bars(sym, self.bars(closes))
        last_day = max(closes)
        c = closes[last_day]
        self.r.market.upsert_quote(Quote(sym, q2(c * (1 + last_pct)), q2(c), datetime.combine(last_day, time(15, 30)),
                                         "yfinance"))
        self.r.market.upsert_instrument(Instrument(sym, name, sector, updated_at=self.cal.at(9), **inst))
        return closes


DEMO_SOURCE = "Demo data (made-up prices)"
DEMO_SETTINGS = {
    "demo": True,
    "market.provider": "manual",  # never fetches, so real quotes can't mix with the made-up ones
    "refresh.on_startup": False,
    "refresh.auto_minutes": 0,
    "alerts.desktop": False,
    "alerts.discord.webhook": "",
    "backup.auto": False,
}


def build_demo_profile(out: Path, today: date | None = None, now: datetime | None = None) -> None:
    """The demo profile's database: the demo data, kept away from Yahoo, notifications and backups."""
    build_demo(out, today)
    now = (now or datetime.now()).replace(microsecond=0).isoformat()
    r = Repos.open(connect(out))
    try:
        for key, value in DEMO_SETTINGS.items():
            r.settings.set(key, value)
        r.settings.set("market.status", {"attempt": now, "success": now, "ok": True, "source": DEMO_SOURCE,
                                         "errors": [], "quotes": 0})
        swing = next(p for p in r.portfolios.list() if p.name == SWING)
        r.settings.set(f"ui.tab.{swing.id}", {"period": "ALL"})  # YTD would show few trades early in a year
    finally:
        r.conn.close()


def build_demo(out: Path, today: date | None = None) -> None:
    """Write the demo data, moved to `today` (default: the real today), into a new database at `out`."""
    out = Path(out)
    if out.exists():
        raise FileExistsError(out)
    cal = _Calendar(today or date.today())
    d, TODAY, START = cal.d, cal.sample_today, cal.start  # noqa: N806 (as in the original script)
    r = Repos.open(connect(out))
    market = _Builder(r, cal).market
    r.settings.set("market.provider", "yfinance")
    stamp = cal.at(15, 30).isoformat()
    r.settings.set("market.status", {"attempt": stamp, "success": stamp,
                                     "ok": True, "source": "yfinance", "errors": [], "quotes": 12})

    # ---------------------------------------------------------------- Swing (Stock Trading)
    sw = r.portfolios.create(Portfolio(None, SWING, D(125000), D("0.01")))
    m = {}
    m["NVDA"] = market("NVDA", "NVIDIA Corporation", "Technology",
                       [(START, 140), (d(2026, 6, 15), 120), (d(2026, 7, 10), 128.4), (d(2026, 9, 14), 145),
                        (d(2026, 10, 20), 152), (TODAY, 158.6)], 0.012)
    m["MSFT"] = market("MSFT", "Microsoft Corporation", "Technology",
                       [(START, 410), (d(2026, 8, 3), 402), (d(2026, 9, 2), 425.5), (TODAY, 431)], 0.004)
    m["AXON"] = market("AXON", "Axon Enterprise, Inc.", "Industrials",
                       [(START, 520), (d(2026, 10, 6), 610), (TODAY, 636)], 0.009)
    m["ANET"] = market("ANET", "Arista Networks, Inc.", "Technology",
                       [(START, 95), (d(2026, 9, 21), 104), (d(2026, 10, 29), 112.2), (TODAY, 118)], 0.015)
    m["W"] = market("W", "Wayfair Inc.", "Consumer Cyclical",
                    [(START, 40), (d(2026, 2, 2), 43.18), (d(2026, 2, 20), 46.1), (d(2026, 4, 15), 52.0),
                     (TODAY, 49)])
    m["CRM"] = market("CRM", "Salesforce, Inc.", "Technology",
                      [(START, 260), (d(2026, 3, 2), 250), (d(2026, 3, 19), 237.5), (TODAY, 255)])
    m["ORCL"] = market("ORCL", "Oracle Corporation", "Technology",
                       [(START, 150), (d(2026, 4, 6), 160), (d(2026, 5, 4), 168.1), (d(2026, 6, 22), 184.3),
                        (d(2026, 7, 24), 171), (TODAY, 190)])

    def buy(sym, dt, n, px, stop, strat="Breakout", tf="Weekly/Daily", plan="1-3-6"):
        return r.trades.add(Trade(None, sw.id, sym, Side.BUY, dt, D(n), D(str(px)), initial_stop=D(str(stop)),
                                  strategy=strat, timeframe=tf, exit_plan=plan))

    def short(sym, dt, n, px, stop, strat="Breakout", tf="Weekly/Daily", plan="1-3-6"):
        """A short sale: the stop is above the price; `sell` on its lot records a cover."""
        return r.trades.add(Trade(None, sw.id, sym, Side.BUY, dt, D(n), D(str(px)), initial_stop=D(str(stop)),
                                  strategy=strat, timeframe=tf, exit_plan=plan, direction=Direction.SHORT))

    def sell(b, dt, n, px, stop_out=False):
        r.trades.add(Trade(None, sw.id, b.symbol, Side.SELL, dt, D(n), D(str(px)), lot_id=b.id,
                           exit_reason="STOP" if stop_out else None))

    w = buy("W", d(2026, 2, 2), 48, 43.18, 40.26, "Pullback", "Monthly/Weekly")
    sell(w, d(2026, 2, 20), 12, 46.10)
    sell(w, d(2026, 4, 15), 36, 52.00)
    crm = buy("CRM", d(2026, 3, 2), 40, 250, 238)
    sell(crm, d(2026, 3, 19), 40, 237.50, stop_out=True)
    orcl = buy("ORCL", d(2026, 4, 6), 120, 160, 152, "Breakout", "Monthly/Weekly")
    sell(orcl, d(2026, 5, 4), 30, 168.10)
    sell(orcl, d(2026, 6, 22), 30, 184.30)
    sell(orcl, d(2026, 7, 24), 60, 171.00)
    nv = buy("NVDA", d(2026, 6, 15), 60, 120, 112)
    sell(nv, d(2026, 7, 10), 15, 128.40)
    sell(nv, d(2026, 9, 14), 15, 145.00)
    r.stops.add(StopChange(None, nv.id, d(2026, 9, 14), D(136), StopReason.LADDER_CONFIRMED))
    ms = buy("MSFT", d(2026, 8, 3), 48, 402, 386, "Pullback", "Daily/Hourly")
    sell(ms, d(2026, 9, 2), 12, 425.50)
    r.stops.add(StopChange(None, ms.id, d(2026, 9, 2), D(402), StopReason.LADDER_CONFIRMED))
    buy("AXON", d(2026, 10, 6), 24, 610, 580)
    an = buy("ANET", d(2026, 9, 21), 160, 104, 98, "Breakout", "Monthly/Weekly")
    sell(an, d(2026, 10, 29), 40, 112.20)

    # shorts: one open (¼ covered at 1R, stop lowered to −0.5R), one closed
    m["INTC"] = market("INTC", "Intel Corporation", "Technology",
                       [(START, 22), (d(2026, 10, 13), 24.0), (d(2026, 11, 6), 22.45), (TODAY, 21.55)], -0.006)
    it = short("INTC", d(2026, 10, 13), 400, 24.00, 25.50, "Breakout", "Weekly/Daily")
    sell(it, d(2026, 11, 6), 100, 22.45)
    r.stops.add(StopChange(None, it.id, d(2026, 11, 6), D("24.75"), StopReason.LADDER_CONFIRMED))
    m["NKE"] = market("NKE", "NIKE, Inc.", "Consumer Cyclical",
                      [(START, 84), (d(2026, 4, 20), 80.0), (d(2026, 5, 5), 75.9), (d(2026, 6, 2), 72.1),
                       (TODAY, 70)])
    nk = short("NKE", d(2026, 4, 20), 248, 80.00, 84.00, "Reversion", "Weekly/Daily")
    sell(nk, d(2026, 5, 5), 62, 75.90)
    sell(nk, d(2026, 6, 2), 186, 72.10)

    # more closed trades, so the statistics and the Performance view have something to compare
    closed = [  # symbol, name, sector, strategy, time frame, plan, (buy date, price, stop, shares), sales
        ("AAPL", "Apple Inc.", "Technology", "Pullback", "Weekly/Daily", "1-3-6",
         (d(2026, 1, 12), 230, 222, 124), [(d(2026, 1, 29), 31, 238.00), (d(2026, 2, 20), 93, 230.00, True)]),
        ("TSLA", "Tesla, Inc.", "Consumer Cyclical", "Reversion", "Daily/Hourly", "1-2-3",
         (d(2026, 3, 9), 210, 198, 80), [(d(2026, 3, 16), 80, 197.00, True)]),
        ("COST", "Costco Wholesale Corporation", "Consumer Defensive", "Pullback", "Monthly/Weekly", "1-3-6",
         (d(2026, 2, 17), 900, 860, 24), [(d(2026, 3, 20), 6, 940.00), (d(2026, 5, 15), 6, 1020.00),
                                          (d(2026, 6, 30), 12, 990.00)]),
        ("AMD", "Advanced Micro Devices, Inc.", "Technology", "Breakout", "Daily/Hourly", "1-2-3",
         (d(2026, 5, 11), 140, 134, 164), [(d(2026, 5, 20), 41, 146.00), (d(2026, 6, 1), 41, 152.00),
                                           (d(2026, 6, 10), 41, 158.00), (d(2026, 6, 24), 41, 163.50)]),
        ("JPM", "JPMorgan Chase & Co.", "Financial Services", "Breakout", "Weekly/Daily", "1-3-6",
         (d(2026, 7, 6), 250, 240, 100), [(d(2026, 7, 21), 100, 239.00, True)]),
        ("LLY", "Eli Lilly and Company", "Healthcare", "Pullback", "Weekly/Daily", "1-3-6",
         (d(2026, 8, 10), 780, 750, 32), [(d(2026, 8, 25), 8, 810.00), (d(2026, 9, 18), 24, 800.00)]),
        ("META", "Meta Platforms, Inc.", "Communication Services", "Reversion", "Weekly/Daily", "1-3-6",
         (d(2026, 9, 8), 600, 580, 48), [(d(2026, 9, 22), 12, 620.00), (d(2026, 10, 20), 36, 655.00)]),
    ]
    for sym, name, sector, strat, tf, plan, (bd, bpx, bstop, n), sales in closed:
        anchors = [(START, bpx * 0.95), (bd, bpx), *[(sd, spx) for sd, _q, spx, *_ in sales],
                   (TODAY, sales[-1][2] * 1.03)]
        m[sym] = market(sym, name, sector, anchors)
        b = buy(sym, bd, n, bpx, bstop, strat, tf, plan)
        for sd, q, spx, *stop_out in sales:
            sell(b, sd, q, spx, bool(stop_out))

    # more open positions, so the book looks like a working one: about a dozen, worth about $100,000 together, in
    # every strategy and time frame, some winning, some flat, one near its stop. Their prices come from a generator
    # of their own, so adding them didn't change the prices above (or the manual's screenshots of them).
    more = _Builder(r, cal, seed=SEED + 1).market
    held = [  # symbol, name, sector, strategy, time frame, plan, (buy date, price, stop, shares), sales,
        #       stop changes, price anchors after the last trade, last price's move from the close
        ("GOOGL", "Alphabet Inc.", "Communication Services", "Pullback", "Monthly/Weekly", "1-3-6",
         (d(2026, 5, 18), 165, 150, 60), [(d(2026, 6, 29), 15, 180.50), (d(2026, 8, 26), 15, 210.50)],
         [(d(2026, 6, 29), 165), (d(2026, 8, 26), 180)], [(d(2026, 10, 14), 226), (TODAY, 245)], 0.006),
        ("CAT", "Caterpillar Inc.", "Industrials", "Breakout", "Monthly/Weekly", "1-3-6",
         (d(2026, 7, 13), 380, 355, 32), [(d(2026, 8, 12), 8, 405.50)],
         [(d(2026, 8, 12), 380)], [(d(2026, 10, 7), 430), (TODAY, 440)], 0.004),
        ("PG", "The Procter & Gamble Company", "Consumer Defensive", "Reversion", "Monthly/Weekly", "1-3-6",
         (d(2026, 8, 3), 148, 140, 45), [(d(2026, 9, 9), 11, 156.20)],
         [(d(2026, 9, 9), 148)], [(TODAY, 163)], 0.003),
        ("V", "Visa Inc.", "Financial Services", "Pullback", "Weekly/Daily", "1-3-6",
         (d(2026, 9, 14), 300, 285, 30), [(d(2026, 10, 7), 8, 315.50)],
         [(d(2026, 10, 7), 300)], [(TODAY, 338)], 0.005),
        ("AVGO", "Broadcom Inc.", "Technology", "Breakout", "Weekly/Daily", "1-3-6",
         (d(2026, 10, 19), 300, 282, 20), [(d(2026, 11, 4), 5, 318.50)],
         [], [(TODAY, 322)], 0.008),
        ("UNH", "UnitedHealth Group Incorporated", "Healthcare", "Reversion", "Weekly/Daily", "1-3-6",
         (d(2026, 10, 26), 310, 285, 20), [], [], [(d(2026, 11, 9), 318), (TODAY, 299)], -0.004),
        ("HD", "The Home Depot, Inc.", "Consumer Cyclical", "Pullback", "Daily/Hourly", "1-2-3",
         (d(2026, 11, 11), 395, 384, 12), [], [], [(TODAY, 391)], 0.006),
        ("XOM", "Exxon Mobil Corporation", "Energy", "Breakout", "Daily/Hourly", "1-2-3",
         (d(2026, 11, 23), 118, 114.50, 40), [], [], [(TODAY, 119.2)], 0.006),
    ]
    for sym, name, sector, strat, tf, plan, (bd, bpx, bstop, n), sales, stops, after, last_pct in held:
        anchors = [(START, bpx * 0.92), (bd, bpx), *[(sd, spx) for sd, _q, spx in sales], *after]
        m[sym] = more(sym, name, sector, sorted(anchors), last_pct)
        b = buy(sym, bd, n, bpx, bstop, strat, tf, plan)
        for sd, q, spx in sales:
            sell(b, sd, q, spx)
        for sd, stop in stops:
            r.stops.add(StopChange(None, b.id, sd, D(str(stop)), StopReason.LADDER_CONFIRMED))

    # ---------------------------------------------------------------- Long-term
    lt = r.portfolios.create(Portfolio(None, LONG_TERM, D(0), type="long_term"))
    holdings = [
        ("SCHD", "Schwab U.S. Dividend Equity ETF", "Income", d(2024, 3, 4), 800, 25.10, 27.4, D("0.26"), 3),
        ("KO", "The Coca-Cola Company", "Equity", d(2023, 6, 1), 150, 58.00, 69.5, D("0.51"), 3),
        ("VTI", "Vanguard Total Stock Market ETF", "Equity", d(2022, 9, 12), 60, 196.0, 318.0, D("0.93"), 3),
        ("JEPI", "JPMorgan Equity Premium Income ETF", "Income", d(2025, 1, 6), 300, 57.2, 58.1, D("0.38"), 0),
    ]
    for sym, name, kind, dt, n, px, now, div, month0 in holdings:
        market(sym, name, "Financial Services" if kind == "Income" else "Consumer Defensive" if sym == "KO"
               else "Diversified", [(START, now * 0.9), (d(2026, 1, 20), now * 0.93), (d(2026, 4, 8), now * 0.84),
                                    (d(2026, 7, 15), now * 0.97), (d(2026, 8, 20), now * 0.92), (TODAY, now)], 0.003,
               div_yield=D(str(round(float(div) * (12 if sym == "JEPI" else 4) / now, 4))),
               annual_dividend=div * (12 if sym == "JEPI" else 4))
        r.trades.add(Trade(None, lt.id, sym, Side.BUY, dt, D(n), D(str(px)), asset_type=kind))
        months = range(1, 12) if sym == "JEPI" else [m_ for m_ in range(1, 12) if m_ % 3 == month0 % 3]
        divs = []
        for mo in months:
            ex = cal.monthly(2026, mo, 10)
            while ex.weekday() >= 5:
                ex += timedelta(days=1)
            pay = ex + timedelta(days=5)
            divs.append(Dividend(sym, ex, div, "yfinance", pay))
            if pay < cal.today:
                r.cash.add(CashEvent(None, lt.id, pay, CashKind.DIVIDEND, (div * n).quantize(D("0.01")), sym, ex,
                                     f"{n} sh × {div}"))
        r.market.upsert_dividends(divs)

    # ---------------------------------------------------------------- Savings (Cash)
    cp = r.portfolios.create(Portfolio(None, CASH, D(0), type="cash"))
    acct = r.cash_accounts.create(CashAccount(None, cp.id, "High-yield savings", CashAccountKind.SAVINGS,
                                              cal.monthly(2026, 1, 2), "Ally"), D(25000), D("0.040"))
    bal = D(25000)
    for mo in range(1, 12):
        end = month_after(cal.monthly(2026, mo, 1), 1) - timedelta(days=1)  # the month's last day
        interest = (bal * D("0.040") / 12).quantize(D("0.01"))
        r.cash_accounts.add(CashTxn(None, acct.id, end, CashTxnKind.INTEREST, interest, period_end=end))
        bal += interest
    r.cash_accounts.link(CashLink(sw.id, acct.id, d(2026, 10, 1)))  # from before the INTC short: sale and cover
    r.conn.close()
