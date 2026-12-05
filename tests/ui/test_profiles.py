import sqlite3
from decimal import Decimal

import pytest
from PySide6.QtCore import QThreadPool, QTimer
from PySide6.QtWidgets import QApplication

from trailhead.app import Session, create_app
from trailhead.core.models import Portfolio
from trailhead.data.db import connect
from trailhead.data.profiles import DEFAULT_ID, ProfileStore, create_profile_db
from trailhead.data.repo import Repos


def _closed(conn) -> bool:
    try:
        conn.execute("SELECT 1")
    except sqlite3.ProgrammingError:
        return True
    return False


def _quiet(store, profile, tmp_path):
    repos = Repos.open(connect(create_profile_db(store, profile)))
    repos.settings.set("market.provider", "manual")  # never touch the network in tests
    repos.settings.set("alerts.desktop", False)
    repos.settings.set("backup.dir", str(tmp_path / "backups" / profile.id))
    repos.conn.close()


@pytest.fixture
def store(tmp_path, monkeypatch, qtbot):
    monkeypatch.setattr("trailhead.data.backup.default_backup_dir", lambda: tmp_path / "Trailhead Backups")
    create_app()
    before = set(QApplication.topLevelWidgets())
    s = ProfileStore(tmp_path / "data")
    _quiet(s, s.get(DEFAULT_ID), tmp_path)
    yield s
    for w in [w for w in QApplication.topLevelWidgets() if w not in before]:
        for t in w.findChildren(QTimer):
            t.stop()
        w.close()
    QThreadPool.globalInstance().waitForDone(5000)
    QApplication.processEvents()


def test_single_profile_shows_its_chip_with_add(store):
    session = Session(store)
    session.open(store.last)
    h = session.win.header
    assert h.profile_btn.isVisible() and h.profile_btn.text() == "Me"
    texts = [a.text() for a in h.profile_btn.menu().actions()]
    assert "Add profile…" in texts
    assert not next(a for a in h.profile_btn.menu().actions() if a.text() == "Remove a profile…").isEnabled()
    assert session.win.windowTitle() == "Trailhead"
    session.close()


def test_switching_keeps_portfolios_apart(store, tmp_path, qtbot):
    mom = store.add("Mom")
    _quiet(store, mom, tmp_path)
    session = Session(store)
    session.open(store.get(DEFAULT_ID))
    me_ctx, me_win = session.ctx, session.win
    me_ctx.repos.portfolios.create(Portfolio(None, "Swing", max_amount=Decimal(100000)))
    me_ctx.events.portfolios_changed.emit()
    assert session.win.windowTitle() == "Trailhead — Me"

    me_win.switch_profile(mom.id)
    assert session.win is not me_win and session.ctx.profile == mom
    assert session.ctx.repos.portfolios.list() == []
    assert session.win.header.profile_btn.text() == "Mom"
    assert session.win.windowTitle() == "Trailhead — Mom"
    assert ProfileStore(store.data_dir).last.id == mom.id  # reopens where you left off
    qtbot.waitUntil(lambda: _closed(me_ctx.repos.conn))  # once the old window is gone

    session.win.switch_profile(DEFAULT_ID)
    assert [p.name for p in session.ctx.repos.portfolios.list()] == ["Swing"]
    session.close()


def test_first_add_names_both_profiles(store, qtbot):
    from trailhead.ui.dialogs.profile_dialog import AddProfileDialog

    d = AddProfileDialog(store, store.get(DEFAULT_ID))
    qtbot.addWidget(d)
    assert d.current_name is not None
    d.name.setText("Eric")
    d.current_name.setText("eric")
    assert not d.submit()  # the two need different names
    d.current_name.setText("Eric")
    d.name.setText("Mom")
    assert d.submit()
    assert [p.name for p in store.list()] == ["Eric", "Mom"]
    again = AddProfileDialog(store, store.get(DEFAULT_ID))
    qtbot.addWidget(again)
    assert again.current_name is None  # only asked while the first profile is still "Me"


# ---------------------------------------------------------------- the demo
def _menu(win) -> list[str]:
    return [a.text() for a in win.header.profile_btn.menu().actions() if a.text()]


def test_try_the_demo_from_an_empty_dashboard(store, qtbot):
    session = Session(store)
    session.open(store.get(DEFAULT_ID))
    me_win = session.win
    assert "Try the demo" in _menu(me_win)
    assert not me_win.header.demo_badge.isVisible()
    empty = me_win.dashboard.empty
    assert empty.secondary_button.text() == "Try the demo"

    empty.secondary_button.click()
    win = session.win
    assert win is not me_win and session.ctx.profile.demo
    assert len(session.ctx.repos.portfolios.list()) == 3
    assert win.header.demo_badge.isVisible() and win.header.profile_btn.text() == "Demo"
    assert not win.header.refresh_btn.isEnabled() and not win.actions["refresh"].isEnabled()
    assert win.header.chip._text.text() == "Made-up prices"
    assert "Reset demo…" in _menu(win) and "Try the demo" not in _menu(win)

    win.switch_profile(DEFAULT_ID)
    assert "Try the demo" not in _menu(session.win)  # it's in the list of profiles now
    assert "Demo" in _menu(session.win)
    assert session.win.header.refresh_btn.isEnabled()
    session.close()


def test_reset_demo_rebuilds_it_and_reopens(store, qtbot, monkeypatch):
    monkeypatch.setattr("trailhead.ui.main_window.confirm", lambda *a, **k: True)
    demo = store.add_demo()
    session = Session(store)
    session.open(demo)
    old = session.win
    session.ctx.repos.portfolios.create(Portfolio(None, "Tried this", max_amount=Decimal(1000)))
    old.reset_demo()
    assert session.win is not old and session.ctx.profile == demo
    assert "Tried this" not in [p.name for p in session.ctx.repos.portfolios.list()]
    assert len(session.ctx.repos.portfolios.list()) == 3
    session.close()


def test_without_profiles_the_dashboard_offers_no_demo(window):
    assert window.dashboard.empty.secondary_button is None
    assert window.dashboard.empty.button.text() == "New portfolio"
