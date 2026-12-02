"""Price basis (pure): one portfolio's trades, stops and market prices in one consistent set of prices and shares.

Stored trades and stops keep the values as typed, in the prices and shares of their own date. Price basis turns them
into today's terms and back:

- **Recorded splits** (APPLIED) put earlier trades and stops into post-split shares: shares × ratio, prices ÷ ratio,
  cost unchanged. IGNORED splits mean the user already entered them split-adjusted.
- **Spin-offs** move part of a parent lot's cost to the new company from the ex-date: the lot's entry, initial stop,
  target and earlier stops scale by (1 − cost moved) from then on. Sales before the ex-date keep the full cost.
- **Market data** comes in two views. The provider (Yahoo) adjusts a spin-off parent's earlier prices and per-share
  dividends by its own `price_factor`. The **real view** undoes that (actual dollars: Long-term holdings, every P/L
  curve). The **trading view** puts the parent's earlier prices into post-spin-off terms with the user's cost moved
  (Stock Trading: the ladder, stops and chart line up).

Every price it reads out in today's terms is rounded to 0.0001 (the precision prices are typed in). Prices written
for a past date (`price_to_store`) keep full precision, so they read back exactly: a stop of 3.10 stored before a
1-for-3 consolidation comes back as 3.10, not 3.0999…. Nothing here reads the database or the provider: callers hand
it data (see portfolio_types/price_basis.py for the loader).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum

from .models import Bar, Dividend, StopChange, Trade
from .money import dsum
from .positions import PRICE_Q, Lot, build_lots
from .spinoffs import Spinoff
from .splits import APPLIED, SHARE_Q, Split

ONE = Decimal(1)


class View(StrEnum):
    TRADING = "trading"  # Stock Trading: a spin-off parent's earlier prices in its post-spin-off terms
    REAL = "real"  # actual dollars: Long-term holdings and P/L curves


@dataclass(frozen=True)
class BasisCut:
    """Cost a spin-off moved out of one lot on its ex-date (for P/L curves)."""

    lot_id: int
    symbol: str
    on: date
    per_share: Decimal
    shares: Decimal  # lot shares held on the ex-date

    @property
    def amount(self) -> Decimal:
        return self.per_share * self.shares


def _q(price: Decimal) -> Decimal:
    return price.quantize(PRICE_Q)


class PriceBasis:
    """Built once per portfolio from its stored trades and stops, recorded splits (both statuses) and spin-offs."""

    def __init__(self, trades: Sequence[Trade], stops: Sequence[StopChange], splits: Sequence[Split],
                 spinoffs: Sequence[Spinoff]):
        self._stored = {t.id: t for t in trades if t.id is not None}
        self._splits = [s for s in splits if s.status == APPLIED]
        self._spinoffs = sorted(spinoffs, key=lambda s: s.ex_date)
        self._trades = [self._adjust_trade(t) for t in trades]
        symbol_of = {t.id: t.symbol for t in self._trades}
        self._stops = [replace(sc, stop=_q(sc.stop / f)) if (f := self._split(symbol_of.get(sc.lot_id, ""),
                                                                                 sc.effective_date)) != ONE else sc
                       for sc in stops]
        self._recorded = list(splits)
        self._lots: list[Lot] | None = None

    @classmethod
    def build(cls, trades: Sequence[Trade] = (), stops: Sequence[StopChange] = (), splits: Sequence[Split] = (),
              spinoffs: Sequence[Spinoff] = ()) -> PriceBasis:
        return cls(list(trades), list(stops), list(splits), list(spinoffs))

    # ---------------------------------------------------------------- factors (internal)
    def _split(self, symbol: str, on: date) -> Decimal:
        """Shares on `on` × this = today's shares. A trade dated on the ex-date is already post-split."""
        f = ONE
        for s in self._splits:
            if s.symbol == symbol and s.ex_date > on:
                f *= s.ratio
        return f

    def _keep(self, symbol: str, on: date) -> Decimal:
        """A price typed on `on` × this = the same level in today's (post-spin-off) prices."""
        f = ONE
        for s in self._spinoffs:
            if s.parent == symbol and on < s.ex_date:
                f *= ONE - s.cost_pct
        return f

    def _adjust_trade(self, t: Trade) -> Trade:
        f = self._split(t.symbol, t.trade_date)
        if f == ONE:
            return t
        shares = (t.shares * f).quantize(SHARE_Q)
        price = t.price * t.shares / shares if shares else t.price / f  # cost unchanged, even for 1-for-3

        def div(v: Decimal | None) -> Decimal | None:
            return None if v is None else _q(v / f)

        return replace(t, shares=shares, price=price, initial_stop=div(t.initial_stop),
                       target_price=div(t.target_price))

    def _market_factor(self, s: Spinoff, view: View) -> Decimal:
        """Multiplies the provider's prices before `s`'s ex-date into the view."""
        undo = s.price_factor or ONE
        return undo * (ONE - s.cost_pct) if view == View.TRADING else undo

    # ---------------------------------------------------------------- what the user recorded
    def trades(self) -> list[Trade]:
        """All trades in today's shares and prices (after applied splits; spin-off cuts live on the lots)."""
        return list(self._trades)

    def lots(self) -> list[Lot]:
        """Finished lots: post-split shares, spin-off cost cuts, and stops and levels rescaled from the ex-date. The
        same list each call; nothing changes them afterwards."""
        if self._lots is None:
            self._lots = self._finish(build_lots(self._trades, self._stops))
        return self._lots

    def _finish(self, lots: list[Lot]) -> list[Lot]:
        for s in self._spinoffs:
            day = s.ex_date - timedelta(days=1)
            keep = ONE - s.cost_pct
            for lot in lots:
                if lot.symbol != s.parent or lot.entry_date > day:
                    continue
                held = lot.shares - dsum(x.shares for x in lot.sells if x.trade_date <= day)
                if held <= 0:
                    continue
                lot.basis_cuts.append((s.ex_date, lot.entry_at(day) * s.cost_pct, held))
                lot.stops = [replace(sc, stop=_q(sc.stop * keep)) if sc.effective_date < s.ex_date else sc
                             for sc in lot.stops]
        return lots

    def basis_cuts(self) -> list[BasisCut]:
        """Every spin-off cost move, per lot (P/L curves move that cost out of the parent on the ex-date)."""
        return [BasisCut(lot.id, lot.symbol, on, per, n) for lot in self.lots() for on, per, n in lot.basis_cuts]

    def as_entered(self, trade: Trade) -> Trade:
        """The trade as the user typed it (shares and prices of its own date)."""
        return self._stored.get(trade.id, trade) if trade.id is not None else trade

    def events_for(self, symbol: str, open_date: date, close_date: date | None
                   ) -> tuple[list[Split], list[Spinoff]]:
        """The applied splits and the spin-offs that happened while a position in `symbol` was held."""

        def held(ex: date) -> bool:
            return open_date < ex and (close_date is None or ex <= close_date)

        return ([s for s in self._splits if s.symbol == symbol and held(s.ex_date)],
                [s for s in self._spinoffs if s.parent == symbol and held(s.ex_date)])

    # ---------------------------------------------------------------- market data in a view
    def closes(self, view: View, closes_by_symbol: Mapping[str, Mapping[date, Decimal] | Iterable[tuple]]) -> dict:
        """Daily closes in the view. Each symbol's closes may be a {date: close} mapping or (date, close) pairs; the
        same shape comes back."""
        out: dict = {}
        for sym, rows in closes_by_symbol.items():
            sps = [s for s in self._spinoffs if s.parent == sym]
            if isinstance(rows, Mapping):
                out[sym] = {d: self._scale(px, d, sps, view) for d, px in rows.items()}
            else:
                out[sym] = [(d, self._scale(px, d, sps, view)) for d, px in rows]
        return out

    def _scale(self, px: Decimal | None, d: date, spinoffs: Sequence[Spinoff], view: View) -> Decimal | None:
        if px is None or not spinoffs:
            return px
        f = ONE
        for s in spinoffs:
            if d < s.ex_date:
                f *= self._market_factor(s, view)
        return px if f == ONE else _q(px * f)

    def bars(self, view: View, symbol: str, bars: Sequence[Bar]) -> list[Bar]:
        """Daily bars in the view (charts)."""
        sps = [s for s in self._spinoffs if s.parent == symbol]
        if not sps:
            return list(bars)
        return [replace(b, **{k: self._scale(getattr(b, k), b.date, sps, view)
                              for k in ("open", "high", "low", "close")}) for b in bars]

    def price_in_view(self, view: View, symbol: str, on: date, price: Decimal) -> Decimal:
        """A price that traded on `on`, as the view shows that day (trade markers on a chart)."""
        if view == View.REAL:
            return price
        k = self._keep(symbol, on)
        return price if k == ONE else _q(price * k)

    def dividends(self, dividends: Iterable[Dividend]) -> list[Dividend]:
        """Provider dividends with the provider's spin-off adjustment undone: real per-share amounts."""
        out = []
        for d in dividends:
            f = ONE
            for s in self._spinoffs:
                if d.symbol == s.parent and d.ex_date < s.ex_date and s.price_factor:
                    f *= s.price_factor
            out.append(d if f == ONE else replace(d, amount_per_share=_q(d.amount_per_share * f)))
        return out

    # ---------------------------------------------------------------- writing something dated in the past
    def price_to_store(self, symbol: str, on: date, price: Decimal) -> Decimal:
        """A price in today's terms (post-split, post-spin-off) as it is stored for a date: a stop dated `on`, or a
        Long-term level on a buy dated `on`. Not rounded, so it reads back exactly through `lots()`."""
        return price * self._split(symbol, on) / self._keep(symbol, on)

    def shares_to_store(self, symbol: str, on: date, shares: Decimal) -> Decimal:
        """Today's (post-split) shares as that date's shares (a back-dated sale is stored in its own date's terms)."""
        return (shares / self._split(symbol, on)).quantize(SHARE_Q)

    def shares_today(self, symbol: str, on: date, shares: Decimal) -> Decimal:
        """Shares as of `on` (as typed) in today's post-split shares."""
        return (shares * self._split(symbol, on)).quantize(SHARE_Q)


__all__ = ["PRICE_Q", "BasisCut", "PriceBasis", "View"]
