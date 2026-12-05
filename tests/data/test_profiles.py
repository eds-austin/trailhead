import json
from decimal import Decimal

import pytest

from trailhead.core.models import Portfolio
from trailhead.data.db import connect
from trailhead.data.profiles import (
    DEFAULT_ID,
    DEFAULT_NAME,
    Profile,
    ProfileError,
    ProfileStore,
    create_profile_db,
    final_backup,
    reset_demo,
)
from trailhead.data.repo import Repos


@pytest.fixture(autouse=True)
def _backups(tmp_path, monkeypatch):
    monkeypatch.setattr("trailhead.data.backup.default_backup_dir", lambda: tmp_path / "Trailhead Backups")


def test_without_a_list_there_is_one_profile_on_the_existing_database(tmp_path):
    s = ProfileStore(tmp_path)
    [p] = s.list()
    assert (p.id, p.name) == (DEFAULT_ID, DEFAULT_NAME)
    assert s.db_path(p) == tmp_path / "portfolio.db"  # an existing install keeps its data where it is
    assert not s.is_multi()
    s.set_last(DEFAULT_ID)
    assert not s.path.exists()  # a single-profile install never needs the list


def test_add_rename_and_reload(tmp_path):
    s = ProfileStore(tmp_path)
    mom = s.add("  Mom  ")
    assert (mom.name, mom.db) == ("Mom", "profiles/mom.db")
    s.rename(DEFAULT_ID, "Eric")
    s.set_last(mom.id)
    again = ProfileStore(tmp_path)
    assert [p.name for p in again.list()] == ["Eric", "Mom"]
    assert again.last.id == mom.id
    assert again.find("mom") == mom and again.find("eric").id == DEFAULT_ID


def test_names_are_required_and_unique(tmp_path):
    s = ProfileStore(tmp_path)
    s.add("Mom")
    for bad in ("", "   ", "mom", "x" * 41):
        with pytest.raises(ProfileError):
            s.add(bad)
    with pytest.raises(ProfileError):
        s.rename(DEFAULT_ID, "MOM")
    s.rename(DEFAULT_ID, "Me")  # its own name is fine


def test_ids_never_reuse_a_file(tmp_path):
    s = ProfileStore(tmp_path)
    (tmp_path / "profiles").mkdir()
    (tmp_path / "profiles" / "ann.db").write_text("left over")
    assert s.add("Ann").db == "profiles/ann-2.db"
    assert s.add("Default").id == "default-2"
    assert s.add("Ünïcode!!").id == "unicode"


def test_unreadable_list_is_an_error_not_a_silent_reset(tmp_path):
    (tmp_path / "profiles.json").write_text("{ not json")
    with pytest.raises(ProfileError):
        ProfileStore(tmp_path)


def test_profiles_are_separate_databases_with_their_own_backup_folder(tmp_path):
    s = ProfileStore(tmp_path)
    mom = s.add("Mom")
    me_db, mom_db = create_profile_db(s, s.get(DEFAULT_ID)), create_profile_db(s, mom)
    assert me_db != mom_db
    me = Repos.open(connect(me_db))
    me.portfolios.create(Portfolio(None, "Swing", max_amount=Decimal(100000)))
    me.conn.close()
    other = Repos.open(connect(mom_db))
    assert other.portfolios.list() == []
    assert other.settings.get("backup.dir") == str(tmp_path / "Trailhead Backups" / "Mom")
    other.conn.close()
    me = Repos.open(connect(me_db))
    assert me.settings.get("backup.dir") is None  # the first profile keeps the default folder
    me.conn.close()


def test_remove_backs_up_then_deletes(tmp_path):
    s = ProfileStore(tmp_path)
    mom = s.add("Mom")
    db = create_profile_db(s, mom)
    with pytest.raises(ProfileError):
        s.remove(mom.id, current_id=mom.id)
    saved = final_backup(s, mom)
    assert saved is not None and saved.parent == tmp_path / "Trailhead Backups" / "Mom" / "removed"
    s.set_last(mom.id)
    assert db in s.remove(mom.id, current_id=DEFAULT_ID)
    assert not db.exists() and saved.exists()
    assert [p.id for p in ProfileStore(tmp_path).list()] == [DEFAULT_ID]
    assert s.last.id == DEFAULT_ID
    with pytest.raises(ProfileError):
        s.remove(DEFAULT_ID)  # the only profile


def test_check_alerts_runs_for_each_profile(tmp_path, monkeypatch, capsys):
    from trailhead.__main__ import main

    monkeypatch.setattr("trailhead.data.db.default_data_dir", lambda: tmp_path)
    s = ProfileStore(tmp_path)
    create_profile_db(s, s.get(DEFAULT_ID))
    s.add("Mom")  # never opened: no database yet
    assert main(["--check-alerts", "--no-refresh"]) == 0
    out = capsys.readouterr().out
    assert "[Me] Alerts: 0 new" in out and "[Mom] No portfolios yet" in out
    assert main(["--check-alerts", "--no-refresh", "--profile", "nobody"]) == 2


# ---------------------------------------------------------------- the demo
def test_the_demo_is_one_profile_remembered_across_restarts(tmp_path):
    s = ProfileStore(tmp_path)
    demo = s.add_demo()
    assert (demo.name, demo.demo) == ("Demo", True)
    assert s.add_demo() == demo  # never a second one
    s.rename(demo.id, "Try it out")
    again = ProfileStore(tmp_path)
    assert again.demo == Profile(demo.id, "Try it out", demo.db, True)
    assert not again.get(DEFAULT_ID).demo
    assert "demo" not in json.loads(s.path.read_text())["profiles"][0]  # the key is only written when true


def test_the_demo_takes_another_name_if_someone_is_called_demo(tmp_path):
    s = ProfileStore(tmp_path)
    s.add("Demo")
    assert s.add_demo().name == "Demo 2"


def test_the_demo_database_is_made_up_data_kept_offline(tmp_path):
    s = ProfileStore(tmp_path)
    path = create_profile_db(s, s.add_demo())
    r = Repos.open(connect(path))
    try:
        assert len(r.portfolios.list()) == 3
        get = r.settings.get
        assert get("demo") is True
        assert get("market.provider") == "manual"  # real quotes never mix with the made-up ones
        assert (get("refresh.on_startup"), get("alerts.desktop"), get("backup.auto")) == (False, False, False)
        assert get("alerts.discord.webhook") == ""
        assert get("backup.dir") is None  # no backup folder of its own
        assert get("market.status")["source"] == "Demo data (made-up prices)"
    finally:
        r.conn.close()
    assert not (tmp_path / "Trailhead Backups").exists()


def test_reset_rebuilds_the_demo_and_drops_what_was_added(tmp_path):
    s = ProfileStore(tmp_path)
    demo = s.add_demo()
    path = create_profile_db(s, demo)
    r = Repos.open(connect(path))
    r.portfolios.create(Portfolio(None, "Tried this", Decimal(1000)))
    assert reset_demo(s, demo) == path  # while the demo is still open, as it is in the app
    try:
        assert "Tried this" not in [p.name for p in r.portfolios.list()]
        assert len(r.portfolios.list()) == 3
        assert r.settings.get("demo") is True
    finally:
        r.conn.close()
    assert sorted(f.name for f in path.parent.iterdir()) == ["demo.db"]  # nothing left over
    with pytest.raises(ProfileError):
        reset_demo(s, s.get(DEFAULT_ID))  # never anyone's real data


def test_removing_the_demo_needs_no_backup(tmp_path):
    s = ProfileStore(tmp_path)
    demo = s.add_demo()
    create_profile_db(s, demo)
    assert final_backup(s, demo) is None
    assert s.remove(demo.id, current_id=DEFAULT_ID)
    assert s.demo is None


def test_check_alerts_skips_the_demo(tmp_path, monkeypatch, capsys):
    from trailhead.__main__ import main

    monkeypatch.setattr("trailhead.data.db.default_data_dir", lambda: tmp_path)
    s = ProfileStore(tmp_path)
    create_profile_db(s, s.get(DEFAULT_ID))
    create_profile_db(s, s.add_demo())
    assert main(["--check-alerts", "--no-refresh"]) == 0
    out = capsys.readouterr().out
    assert "[Me]" in out and "[Demo]" not in out
