"""AlertService: evaluate alerts for all portfolios, dedup into alerts_log, announce new ones."""

from __future__ import annotations

from datetime import UTC, date, datetime

from PySide6.QtCore import QObject, Signal

from ..core.attention import AttentionSettings
from ..core.models import AlertRecord
from ..data.repo import Repos
from ..portfolio_types.loaded import load_portfolio
from .discord import queue
from .engine import Alert, from_items


def alert_settings(repos: Repos) -> AttentionSettings:
    return AttentionSettings.from_settings(repos.settings.get)


def collect_new_alerts(repos: Repos, today: date, now_utc: datetime | None = None) -> list[Alert]:
    """Evaluate every portfolio and keep the alerts not logged before (they are logged now). Shared by the app and
    the headless `trailhead --check-alerts`, so an alert is announced once whichever finds it first. The ones
    meant for Discord also go in its outbox, where they wait until they have been sent."""
    fresh: list[Alert] = []
    cfg = alert_settings(repos)
    now = datetime.now().replace(microsecond=0)
    for p in repos.portfolios.list():
        assert p.id is not None
        for a in from_items(p.id, load_portfolio(repos, p, today, cfg).attention):
            rec = AlertRecord(None, a.portfolio_id, a.symbol, a.lot_id, a.kind.value, a.level, a.message, now)
            if repos.alerts.insert_if_new(rec) is not None:
                fresh.append(a)
    queue(repos, fresh, now_utc or datetime.now(UTC))
    return fresh


class AlertService(QObject):
    new_alerts = Signal(list)  # list[Alert]
    changed = Signal()

    def __init__(self, repos: Repos, today_fn, parent: QObject | None = None):
        super().__init__(parent)
        self.repos = repos
        self.today_fn = today_fn

    def settings(self) -> AttentionSettings:
        return alert_settings(self.repos)

    def run(self) -> list[Alert]:
        fresh = collect_new_alerts(self.repos, self.today_fn())
        if fresh:
            self.new_alerts.emit(fresh)
            self.changed.emit()
        return fresh

    def unacked_count(self) -> int:
        return self.repos.alerts.count_unacked()

    def acknowledge(self, alert_id: int) -> None:
        self.repos.alerts.acknowledge(alert_id)
        self.changed.emit()

    def acknowledge_all(self) -> None:
        self.repos.alerts.acknowledge_all()
        self.changed.emit()
