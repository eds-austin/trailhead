"""`trailhead --check-alerts`: refresh prices, find new alerts and post them to Discord, with no window.

Meant for a timer (systemd, cron) so stop hits and targets reach Discord while the app is closed. It shares the
alert log with the app: whichever finds an alert first announces it, the other stays quiet, and the alert still
waits in the app's bell.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import UTC, date, datetime, time
from pathlib import Path

from ..data.repo import Repos

log = logging.getLogger(__name__)

# a run at 4:20 PM New York still sees the day's close (targets count on a close, stop hits on the live price)
WINDOW = (time(9, 25), time(16, 30))


def in_alert_window(now_utc: datetime) -> bool:
    """Weekdays 9:25 AM – 4:30 PM New York time."""
    from zoneinfo import ZoneInfo

    ny = now_utc.astimezone(ZoneInfo("America/New_York"))
    return ny.weekday() < 5 and WINDOW[0] <= ny.time() <= WINDOW[1]


def refresh_prices(repos: Repos, today: date, out: Callable[[str], None]) -> bool:
    """Same refresh as the app's F5 (quotes, new bars; profiles, dividends and splits once a day)."""
    from ..market.manual_provider import create_provider
    from ..market.service import refresh_targets, run_refresh

    name = repos.settings.get("market.provider") or "yfinance"
    if name == "manual":
        out("Prices: manual mode, not refreshed")
        return True
    res = run_refresh(repos, create_provider(name), refresh_targets(repos, None, today), today)
    out(f"Prices: {res.quotes} quotes for {len(res.symbols)} symbols"
        + (f"; {len(res.errors)} problems: {'; '.join(res.errors[:3])}" if res.errors else ""))
    return res.ok


def send_discord(repos: Repos, alerts: list, now: datetime, out: Callable[[str], None], poster=None) -> bool:
    """Send everything waiting in the outbox: this run's `alerts` and any that couldn't be sent before."""
    from .discord import claim, describe_error, post, selected, valid_webhook

    url = repos.settings.get("alerts.discord.webhook") or ""
    if not valid_webhook(url):
        if selected(alerts, repos.settings.get("alerts.discord.categories") or []):
            out("Discord: no webhook set in Settings, nothing sent")
        return True
    messages, sent = claim(repos, now), 0
    for n, (ids, body) in enumerate(messages):
        try:
            (poster or post)(url, body)
        except Exception as e:  # network, HTTP: report and fail the run so the timer's log shows it
            repos.discord_outbox.release(i for waiting, _ in messages[n:] for i in waiting)
            out(f"Discord: not sent ({describe_error(e)}); the next check tries again")
            return False
        repos.discord_outbox.sent(ids)
        sent += len(ids)
    if sent:
        out(f"Discord: sent {sent}")
    return True


def check_alerts(db_path: Path, *, refresh: bool = True, market_hours: bool = False,
                 now: datetime | None = None, today: date | None = None,
                 out: Callable[[str], None] = print, poster=None) -> int:
    """Exit code: 0 done (or outside the window), 1 when prices or Discord failed."""
    from ..data.db import connect
    from .service import collect_new_alerts

    now = now or datetime.now(UTC)
    if market_hours and not in_alert_window(now):
        out("Outside market hours (weekdays 9:25 AM – 4:30 PM New York): nothing to do")
        return 0
    if not db_path.exists():
        out(f"No database at {db_path}")
        return 1
    today = today or date.today()
    repos = Repos.open(connect(db_path))
    try:
        ok = refresh_prices(repos, today, out) if refresh else True
        fresh = collect_new_alerts(repos, today, now)
        out(f"Alerts: {len(fresh)} new" + "".join(f"\n  {a.title}: {a.message}" for a in fresh))
        if not send_discord(repos, fresh, now, out, poster):
            ok = False
        return 0 if ok else 1
    finally:
        repos.conn.close()
