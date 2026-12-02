"""Cash attention items: a balance below zero, interest to confirm, and accounts due a true-up (no widgets)."""

from __future__ import annotations

from decimal import Decimal

from ...core.attention import AttentionItem, Kind, Urgency, ordered
from ...core.cash import TRUE_UP_STALE_DAYS, CashSnapshot
from ...ui import format as fmt
from ..attention import md


def account_key(account_id: int | None) -> str:
    return f"account:{account_id}"


def attention(snap: CashSnapshot) -> list[AttentionItem]:
    """Every attention item of a Cash portfolio, most urgent first. Each is keyed to its account's table row."""
    out: list[AttentionItem] = []
    stale = {a.account.id for a in snap.stale_true_ups()}
    for a in snap.open_accounts:
        name, key = a.account.name, account_key(a.account.id)
        if a.balance < 0:
            out.append(AttentionItem(Kind.BELOW_ZERO, Urgency.URGENT, "Balance below zero", name, key,
                                     detail=f"{fmt.money(a.balance)} · record a deposit or true it up", sort=(0,)))
        props = a.proposals()
        if props:
            total = sum((p.amount for p in props), Decimal(0))
            text = (f"Interest {md(props[0].period_end)} ~{fmt.money(total)}" if len(props) == 1
                    else f"{len(props)} interest payments ~{fmt.money(total)}")
            out.append(AttentionItem(Kind.INTEREST, Urgency.DUE, text, name, key, detail="Confirm the amount paid",
                                     button=("dividend", "Confirm interest"), amount=total,
                                     sort=(2, props[0].period_end)))  # before a true-up, as the table shows
        if a.account.id in stale:
            t = a.last_true_up
            when = f"last {md(t.txn_date)}" if t else "never trued up"
            out.append(AttentionItem(Kind.TRUE_UP, Urgency.DUE, "True up due", name, key,
                                     detail=f"{when} · over {TRUE_UP_STALE_DAYS} days", button=("trueup", "True up"),
                                     sort=(3,)))
    return ordered(out)
