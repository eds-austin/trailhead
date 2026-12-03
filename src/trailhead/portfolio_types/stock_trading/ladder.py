"""Acting on a position's exit ladder: confirm stop raises, pick the sale it calls for, rebuild a lot's stop history
from the ladder (no widgets). The tab asks the user and reports; the decisions and the writes are here."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from ...core.models import StopChange, StopReason
from ...core.positions import Lot
from ...core.price_basis import PriceBasis
from ...core.r_engine import ActionKind, StopStep, beyond, ladder_stop_steps, steps_to_record
from ...core.snapshot import PositionView
from ...data.repo import Repos


def ladder_steps(pv: PositionView, lot: Lot, today: date) -> list[StopStep]:
    """Every raise the lot's ladder has called for, dated the day the price first reached each milestone."""
    return ladder_stop_steps(lot.ladder, lot.entry_date, pv.market.closes,
                             pv.market.last if pv.market.is_manual else None, today,
                             until=lot.close_date if lot.is_closed else None)


def _lot(pv: PositionView, lot_id: int | None) -> Lot | None:
    return next((lv.lot for lv in pv.lot_views if lv.lot.id == lot_id), None)


# ---------------------------------------------------------------- stop raises
@dataclass(frozen=True)
class RaisePlan:
    """The stop changes that confirm one lot's due raise: one per milestone the stop is behind, each dated the day
    the price first reached it (today only when there's no price history to date them)."""

    lot_id: int
    steps: list[StopStep]

    @property
    def stop(self) -> Decimal:
        return self.steps[-1].stop


def raise_plans(pv: PositionView, today: date, lot_id: int | None = None) -> list[RaisePlan]:
    """A plan for every (or one) lot of the position with a RAISE_STOP action. Confirming late, or after entering
    past trades, keeps the real history: −0.5R, then break-even, then 3R …"""
    out: list[RaisePlan] = []
    for a in pv.actions:
        if a.kind != ActionKind.RAISE_STOP or a.lot_id is None or a.price is None:
            continue
        if lot_id is not None and a.lot_id != lot_id:
            continue
        lot = _lot(pv, a.lot_id)
        steps: list[StopStep] = []
        if lot is not None:
            last = max((x.effective_date for x in lot.stops), default=None)
            steps = steps_to_record(ladder_steps(pv, lot, today), lot.current_stop, last, lot.direction)
        if not steps or steps[-1].stop != a.price:
            steps = [StopStep(today, a.price, a.milestone or "")]
        out.append(RaisePlan(a.lot_id, steps))
    return out


def add_ladder_stops(repos: Repos, basis: PriceBasis, symbol: str, lot_id: int, steps) -> None:
    """Store LADDER_CONFIRMED stops in the prices of their own date (before a split or a spin-off the Price basis
    reads them back in today's terms)."""
    for st in steps:
        repos.stops.add(StopChange(None, lot_id, st.date, basis.price_to_store(symbol, st.date, st.stop),
                                   StopReason.LADDER_CONFIRMED))


def confirm_raises(repos: Repos, basis: PriceBasis, pv: PositionView, today: date,
                   lot_id: int | None = None) -> list[RaisePlan]:
    """Write the raise plans of every (or one) lot; returns what was written."""
    plans = raise_plans(pv, today, lot_id)
    for plan in plans:
        add_ladder_stops(repos, basis, pv.symbol, plan.lot_id, plan.steps)
    return plans


# ---------------------------------------------------------------- sales
@dataclass(frozen=True)
class Sale:
    """The sale a position's ladder calls for: a stop-out (sell what's left of the hit lots), a tranche of one lot,
    or, when nothing is due, a plain sale at the last price for the user to fill in."""

    stop_out: bool
    lot_id: int | None
    shares: Decimal | None
    price: Decimal | None


def next_sale(pv: PositionView, lot_id: int | None = None) -> Sale:
    acts = [a for a in pv.actions if a.kind in (ActionKind.STOP_HIT, ActionKind.SELL_TRANCHE)
            and (lot_id is None or a.lot_id == lot_id)]
    a = acts[0] if acts else None
    if a is not None and a.kind == ActionKind.STOP_HIT:
        return Sale(True, lot_id, None, pv.last)
    if a is not None:
        return Sale(False, a.lot_id, a.shares, pv.last)
    return Sale(False, lot_id, None, pv.last)


# ---------------------------------------------------------------- stop history
@dataclass(frozen=True)
class HistoryPlan:
    """One lot's ladder-confirmed stop changes to remove and the dated ladder raises to add in their place."""

    lot: Lot
    remove: list[StopChange]
    add: list[StopStep]


@dataclass(frozen=True)
class StopHistory:
    plans: list[HistoryPlan] = field(default_factory=list)
    # Lots left alone: a raise confirmed after an intraday cross that never closed above the level puts the stop
    # above where the ladder (on closes) now has it, and a stop is never lowered.
    held: list[Lot] = field(default_factory=list)


def stop_history(pv: PositionView, today: date, lot_id: int | None = None) -> StopHistory:
    """For each (or one) lot whose recorded ladder raises differ from the ladder's dated steps, the plan to rebuild
    them. Stops set by hand stay, and no new raise is dated before the latest."""
    out = StopHistory()
    for lv in pv.lot_views:
        lot = lv.lot
        if lot_id is not None and lot.id != lot_id:
            continue
        old = sorted((x for x in lot.stops if x.reason == StopReason.LADDER_CONFIRMED),
                     key=lambda x: (x.effective_date, x.id or 0))
        manual = [x for x in lot.stops if x.reason != StopReason.LADDER_CONFIRMED]
        latest = max(manual, key=lambda x: (x.effective_date, x.id or 0), default=None)
        base = latest.stop if latest else lot.initial_stop
        new = steps_to_record(ladder_steps(pv, lot, today), base, latest.effective_date if latest else None,
                              lot.direction)
        if beyond(lot.direction, lot.current_stop, new[-1].stop if new else base):  # a tighter stop is recorded
            out.held.append(lot)
            continue
        if [(x.effective_date, x.stop) for x in old] != [(x.date, x.stop) for x in new]:
            out.plans.append(HistoryPlan(lot, old, new))
    return out


def apply_stop_history(repos: Repos, basis: PriceBasis, symbol: str, plans: list[HistoryPlan]) -> int:
    """Carry out `stop_history` plans: returns the number of raises written."""
    n = 0
    for p in plans:
        for x in p.remove:
            assert x.id is not None
            repos.stops.delete(x.id)
        assert p.lot.id is not None
        add_ladder_stops(repos, basis, symbol, p.lot.id, p.add)
        n += len(p.add)
    return n
