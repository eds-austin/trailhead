"""`trailhead --check-alerts`: new alerts go to Discord once, with no window."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal as D

from trailhead.alerts.headless import check_alerts, in_alert_window
from trailhead.core.models import Portfolio, Quote, Side, Trade
from trailhead.data.db import connect
from trailhead.data.repo import Repos

HOOK = "https://discord.com/api/webhooks/123/abc"


def _db(tmp_path, webhook=HOOK):
    path = tmp_path / "p.db"
    repos = Repos.open(connect(path))
    p = repos.portfolios.create(Portfolio(None, "Swing", D(100000), D("0.01")))
    repos.trades.add(Trade(None, p.id, "ABC", Side.BUY, date(2026, 11, 2), D(8), D(100), initial_stop=D(90)))
    repos.market.upsert_quote(Quote("ABC", D(89), D(92), datetime(2026, 12, 1, 15), "yfinance"))  # below the stop
    repos.settings.set("alerts.discord.webhook", webhook)
    repos.settings.set("alerts.discord.categories", ["STOP_HIT"])
    repos.conn.close()
    return path


def test_posts_new_alerts_once(tmp_path):
    path, sent, lines = _db(tmp_path), [], []
    code = check_alerts(path, refresh=False, today=date(2026, 12, 1), out=lines.append,
                        poster=lambda url, body: sent.append((url, body)))
    assert code == 0
    assert len(sent) == 1 and sent[0][0] == HOOK
    assert "ABC" in sent[0][1]["embeds"][0]["title"]
    assert any(x.startswith("Alerts: ") and "new" in x for x in lines) and "Discord: sent 1" in lines
    # the next run (or the app) finds it logged: nothing is sent again
    assert check_alerts(path, refresh=False, today=date(2026, 12, 1), out=lines.append,
                        poster=lambda url, body: sent.append(body)) == 0
    assert len(sent) == 1
    repos = Repos.open(connect(path))
    assert repos.alerts.count_unacked() >= 1  # still waits in the app's bell


def test_discord_failure_fails_the_run(tmp_path):
    def boom(url, body):
        raise OSError("down")

    lines: list[str] = []
    assert check_alerts(_db(tmp_path), refresh=False, today=date(2026, 12, 1), out=lines.append, poster=boom) == 1
    assert any(x.startswith("Discord: not sent") for x in lines)


def _check(path, poster, now=None):
    lines: list[str] = []
    code = check_alerts(path, refresh=False, today=date(2026, 12, 1), out=lines.append, poster=poster, now=now)
    return code, lines


def _down(url, body):
    raise OSError("down")


def test_alert_discord_missed_is_sent_by_the_next_run(tmp_path):
    path, sent = _db(tmp_path), []
    assert _check(path, _down)[0] == 1
    code, lines = _check(path, lambda url, body: sent.append(body))
    assert code == 0 and "Discord: sent 1" in lines
    assert [e["title"].split(" — ")[0] for b in sent for e in b["embeds"]] == ["ABC"]
    assert sent[0]["embeds"][0]["footer"]["text"] == "Swing"
    _check(path, lambda url, body: sent.append(body))
    assert len(sent) == 1  # and only once


def test_alert_being_sent_is_not_sent_by_another_run(tmp_path):
    """The app and the timer can check at the same moment."""
    path, sent = _db(tmp_path), []

    def poster(url, body):
        sent.append(body)
        if len(sent) == 1:
            _check(path, poster)

    assert _check(path, poster)[0] == 0
    assert len(sent) == 1


def test_missed_alert_is_dropped_after_a_week(tmp_path):
    path, sent = _db(tmp_path), []
    start = datetime(2026, 12, 1, 20, 0, tzinfo=UTC)
    assert _check(path, _down, now=start)[0] == 1
    assert _check(path, lambda url, body: sent.append(body), now=start + timedelta(days=8))[0] == 0
    assert sent == []


def test_no_webhook_is_not_an_error(tmp_path):
    lines: list[str] = []
    assert check_alerts(_db(tmp_path, webhook=""), refresh=False, today=date(2026, 12, 1), out=lines.append) == 0
    assert "Discord: no webhook set in Settings, nothing sent" in lines


def test_market_hours_window(tmp_path):
    # 2026-12-01 is a Tuesday; New York is UTC−5 in December
    assert in_alert_window(datetime(2026, 12, 1, 14, 30, tzinfo=UTC))  # 9:30 AM
    assert in_alert_window(datetime(2026, 12, 1, 21, 25, tzinfo=UTC))  # 4:25 PM: the close counts
    assert not in_alert_window(datetime(2026, 12, 1, 22, 0, tzinfo=UTC))  # 5 PM
    assert not in_alert_window(datetime(2026, 12, 5, 15, 0, tzinfo=UTC))  # Saturday
    lines: list[str] = []
    assert check_alerts(tmp_path / "missing.db", market_hours=True, now=datetime(2026, 12, 5, 15, 0, tzinfo=UTC),
                        out=lines.append) == 0
    assert lines[0].startswith("Outside market hours")
