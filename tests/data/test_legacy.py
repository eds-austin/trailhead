import shutil

import pytest

from trailhead.data.legacy import LEGACY_FLATPAK_ID, copy_legacy_flatpak_data, migrate_legacy_dirs


def test_moves_old_folder_when_new_missing(tmp_path):
    old, new = tmp_path / "PortfolioTracker", tmp_path / "Trailhead"
    old.mkdir()
    (old / "portfolio.db").write_text("db")
    assert migrate_legacy_dirs([(old, new)]) == [new]
    assert not old.exists()
    assert (new / "portfolio.db").read_text() == "db"


def test_never_overwrites_existing_new_folder(tmp_path):
    old, new = tmp_path / "PortfolioTracker", tmp_path / "Trailhead"
    old.mkdir()
    (old / "portfolio.db").write_text("old")
    new.mkdir()
    (new / "portfolio.db").write_text("new")
    assert migrate_legacy_dirs([(old, new)]) == []
    assert (new / "portfolio.db").read_text() == "new"
    assert (old / "portfolio.db").read_text() == "old"


def test_noop_without_old_folder(tmp_path):
    assert migrate_legacy_dirs([(tmp_path / "missing", tmp_path / "Trailhead")]) == []
    assert not (tmp_path / "Trailhead").exists()


@pytest.fixture
def flatpak(tmp_path, monkeypatch):
    """(old, new) data folders, with portfolio data in the old one."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("FLATPAK_ID", "com.ericstager.Trailhead")
    old = tmp_path / ".var/app" / LEGACY_FLATPAK_ID / "data/Trailhead"
    (old / "profiles").mkdir(parents=True)
    (old / "portfolio.db").write_text("db")
    (old / "profiles" / "two.db").write_text("two")
    new = tmp_path / ".var/app/com.ericstager.Trailhead/data/Trailhead"
    new.parent.mkdir(parents=True)
    return old, new


def test_flatpak_data_is_copied_once_and_the_old_kept(flatpak):
    old, new = flatpak
    assert copy_legacy_flatpak_data(new) == new
    assert (new / "profiles" / "two.db").read_text() == "two"
    assert (old / "portfolio.db").read_text() == "db"
    (new / "portfolio.db").write_text("newer")
    assert copy_legacy_flatpak_data(new) is None
    assert (new / "portfolio.db").read_text() == "newer"


def test_flatpak_copy_that_fails_is_reported_and_retried(flatpak, monkeypatch):
    _old, new = flatpak

    def fail(src, dst):
        dst.mkdir()
        raise OSError("disk full")

    with monkeypatch.context() as m:
        m.setattr(shutil, "copytree", fail)
        with pytest.raises(OSError, match="disk full"):
            copy_legacy_flatpak_data(new)
    assert not new.exists()
    assert copy_legacy_flatpak_data(new) == new
    assert (new / "portfolio.db").read_text() == "db"


@pytest.mark.parametrize("app_id", [None, LEGACY_FLATPAK_ID])
def test_nothing_is_copied_outside_the_new_flatpak(flatpak, monkeypatch, app_id):
    _old, new = flatpak
    monkeypatch.delenv("FLATPAK_ID") if app_id is None else monkeypatch.setenv("FLATPAK_ID", app_id)
    assert copy_legacy_flatpak_data(new) is None
    assert not new.exists()


def test_a_scheduled_alert_check_brings_the_data_over_too(flatpak, monkeypatch):
    from trailhead.__main__ import main
    from trailhead.alerts import headless

    _old, new = flatpak
    monkeypatch.setenv("XDG_DATA_HOME", str(new.parent))
    checked = []
    monkeypatch.setattr(headless, "check_alerts", lambda db, **kwargs: checked.append(db) or 0)
    assert main(["--check-alerts", "--no-refresh"]) == 0
    assert checked == [new / "portfolio.db"]
