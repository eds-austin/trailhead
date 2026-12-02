"""Load a portfolio in one call: its snapshot and everything about it that needs doing (no widgets, no SQL).

The tab, the Dashboard and the alerts all start from `load_portfolio()`, so they see the same numbers and the same
Attention items, and the Price basis is built once per load.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from ..core.attention import AttentionItem, AttentionSettings
from ..core.models import Portfolio
from ..data.repo import Repos


@dataclass(frozen=True)
class LoadedPortfolio:
    """A portfolio as every view sees it on `today`."""

    portfolio: Portfolio
    snapshot: Any  # PortfolioSnapshot (Stock Trading), HoldingsSnapshot (Long-term) or CashSnapshot (Cash)
    attention: list[AttentionItem]  # most urgent first
    today: date
    # Proposals matched to the position (table row key) that held the shares then; empty for Cash.
    pending_divs: Mapping[str, Sequence] = field(default_factory=dict)
    pending_splits: Mapping[str, Sequence] = field(default_factory=dict)


def load_portfolio(repos: Repos, portfolio: Portfolio, today: date,
                   settings: AttentionSettings | None = None) -> LoadedPortfolio:
    """The portfolio's snapshot and attention items, whatever its type. `settings`: the attention thresholds
    (read from the stored settings when not given)."""
    from . import registry

    if settings is None:
        settings = AttentionSettings.from_settings(repos.settings.get)
    return registry.get(portfolio.type).load(repos, portfolio, today, settings)


def load_positions(repos: Repos, portfolio: Portfolio, today: date, settings: AttentionSettings, snapshot,
                   attention: Callable[..., list[AttentionItem]]) -> LoadedPortfolio:
    """Stock Trading and Long-term: pending dividends and unanswered splits matched to positions, then the type's
    `attention(snapshot, settings, divs, splits)`."""
    from .attention import pending_by_position

    divs, splits = pending_by_position(repos, portfolio, snapshot, today)
    return LoadedPortfolio(portfolio, snapshot, attention(snapshot, settings, divs, splits), today, divs, splits)
