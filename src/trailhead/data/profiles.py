"""Profiles: one person's portfolios, each kept in a database file of its own.

Nothing is shared between profiles: portfolios, prices, settings, alerts and the Discord webhook all live in the
profile's database. The list of profiles is a small JSON file next to the databases:

    <data dir>/portfolio.db          the first profile (the database Trailhead has always used)
    <data dir>/profiles/<id>.db      each profile added later
    <data dir>/profiles.json         names, files, which profile was used last, and which one is the demo

Without profiles.json there is one profile, "Me", on portfolio.db, so an existing install needs no migration.
"""

from __future__ import annotations

import json
import logging
import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)

REGISTRY_FILE = "profiles.json"
PROFILES_DIR = "profiles"
DEFAULT_ID = "default"
DEFAULT_NAME = "Me"
DEFAULT_DB = "portfolio.db"
DEMO_NAME = "Demo"
MAX_NAME = 40


class ProfileError(Exception):
    pass


@dataclass(frozen=True)
class Profile:
    id: str
    name: str
    db: str  # path relative to the data dir
    demo: bool = False  # the made-up demo data (trailhead.demo): rebuilt on reset, never backed up or checked

    def db_path(self, data_dir: Path) -> Path:
        return data_dir / self.db


def _slug(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:24] or "profile"


def clean_name(name: str) -> str:
    return " ".join(name.split())


class ProfileStore:
    """Reads and writes profiles.json. Every change is written straight away (atomically)."""

    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self._profiles: list[Profile] = [Profile(DEFAULT_ID, DEFAULT_NAME, DEFAULT_DB)]
        self._last = DEFAULT_ID
        self._load()

    # ------------------------------------------------------------ read
    @property
    def path(self) -> Path:
        return self.data_dir / REGISTRY_FILE

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            profiles = [Profile(str(p["id"]), str(p["name"]), str(p["db"]), p.get("demo") is True)
                        for p in raw.get("profiles", [])]
        except (OSError, ValueError, KeyError, TypeError) as e:
            # Never guess here: falling back to one profile would hide everyone else's portfolios.
            raise ProfileError(f"Could not read the profile list {self.path}: {e}") from e
        if profiles:
            self._profiles = profiles
        last = raw.get("last")
        self._last = last if any(p.id == last for p in self._profiles) else self._profiles[0].id

    def list(self) -> list[Profile]:
        return list(self._profiles)

    def get(self, profile_id: str) -> Profile | None:
        return next((p for p in self._profiles if p.id == profile_id), None)

    def find(self, name_or_id: str) -> Profile | None:
        """By id, or by name ignoring case."""
        key = name_or_id.strip().casefold()
        return self.get(name_or_id) or next((p for p in self._profiles if p.name.casefold() == key), None)

    @property
    def last(self) -> Profile:
        return self.get(self._last) or self._profiles[0]

    def db_path(self, profile: Profile) -> Path:
        return profile.db_path(self.data_dir)

    @property
    def demo(self) -> Profile | None:
        return next((p for p in self._profiles if p.demo), None)

    def is_multi(self) -> bool:
        return len(self._profiles) > 1

    # ------------------------------------------------------------ write
    def _save(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        data = {"version": 1, "last": self._last,
                "profiles": [{"id": p.id, "name": p.name, "db": p.db, **({"demo": True} if p.demo else {})}
                             for p in self._profiles]}
        tmp = self.path.with_suffix(".json.part")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, self.path)

    def _check_name(self, name: str, ignore_id: str | None = None) -> str:
        name = clean_name(name)
        if not name:
            raise ProfileError("Enter a name")
        if len(name) > MAX_NAME:
            raise ProfileError(f"Keep the name to {MAX_NAME} characters")
        if any(p.name.casefold() == name.casefold() and p.id != ignore_id for p in self._profiles):
            raise ProfileError(f"There's already a profile called {name}")
        return name

    def add(self, name: str, *, demo: bool = False) -> Profile:
        """Register a new profile. Its database is created when it's first opened."""
        name = self._check_name(name)
        base = _slug(name)
        taken = {p.id for p in self._profiles}
        pid, n = base, 2
        while pid in taken or pid == DEFAULT_ID or (self.data_dir / PROFILES_DIR / f"{pid}.db").exists():
            pid, n = f"{base}-{n}", n + 1
        profile = Profile(pid, name, f"{PROFILES_DIR}/{pid}.db", demo)
        self._profiles.append(profile)
        self._save()
        return profile

    def add_demo(self) -> Profile:
        """The demo profile, registered now if there isn't one. Called "Demo" unless someone already is."""
        if self.demo is not None:
            return self.demo
        taken = {p.name.casefold() for p in self._profiles}
        name = next(n for n in (DEMO_NAME, *(f"{DEMO_NAME} {i}" for i in range(2, 100)))
                    if n.casefold() not in taken)
        return self.add(name, demo=True)

    def rename(self, profile_id: str, name: str) -> Profile:
        old = self.get(profile_id)
        if old is None:
            raise ProfileError("No such profile")
        name = self._check_name(name, ignore_id=profile_id)
        new = Profile(old.id, name, old.db, old.demo)
        self._profiles = [new if p.id == profile_id else p for p in self._profiles]
        self._save()
        return new

    def set_last(self, profile_id: str) -> None:
        if self.get(profile_id) is None or profile_id == self._last:
            return
        self._last = profile_id
        self._save()

    def remove(self, profile_id: str, *, current_id: str | None = None) -> list[Path]:
        """Unregister a profile and delete its database files. Back the database up first.

        The open profile and the only profile can't be removed. Returns the files deleted."""
        p = self.get(profile_id)
        if p is None:
            raise ProfileError("No such profile")
        if len(self._profiles) == 1:
            raise ProfileError("The only profile can't be removed")
        if profile_id == current_id:
            raise ProfileError("Switch to another profile before removing this one")
        self._profiles = [q for q in self._profiles if q.id != profile_id]
        if self._last == profile_id:
            self._last = self._profiles[0].id
        self._save()
        deleted = []
        db = self.db_path(p)
        for f in (db, Path(str(db) + "-wal"), Path(str(db) + "-shm")):
            try:
                if f.exists():
                    f.unlink()
                    deleted.append(f)
            except OSError:
                log.exception("Could not delete %s", f)
        return deleted


# ---------------------------------------------------------------- databases
def _folder_name(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]+', "", name).strip(" .") or "Profile"


def create_profile_db(store: ProfileStore, profile: Profile) -> Path:
    """Create the profile's database with its backups in a folder of their own: Trailhead Backups/<name>.

    Without that, two profiles would share the default folder and each one's rotation would delete the other's
    backups. The folder is a setting of the profile, so it doesn't move when the profile is renamed."""
    from .backup import default_backup_dir
    from .db import connect
    from .repo import Repos

    path = store.db_path(profile)
    if profile.demo:
        if not path.exists():
            from ..demo import build_demo_profile

            path.parent.mkdir(parents=True, exist_ok=True)
            build_demo_profile(path)
        return path
    fresh = not path.exists()
    repos = Repos.open(connect(path))
    try:
        if fresh and profile.id != DEFAULT_ID:
            repos.settings.set("backup.dir", str(default_backup_dir() / _folder_name(profile.name)))
    finally:
        repos.conn.close()
    return path


def reset_demo(store: ProfileStore, profile: Profile) -> Path:
    """Replace the demo's data with a fresh copy dated today. Works while the demo is open: the new data is built in a
    file of its own and copied into the database in one step (SQLite's backup), so a window still holding the
    database never sees half of it. Reopen the window afterwards to show the new data."""
    import sqlite3

    from ..demo import build_demo_profile

    if not profile.demo:
        raise ProfileError(f"{profile.name} isn't the demo")
    path = store.db_path(profile)
    if not path.exists():
        return create_profile_db(store, profile)
    tmp = path.with_name(path.name + ".new")
    parts = (tmp, Path(f"{tmp}-wal"), Path(f"{tmp}-shm"))
    for f in parts:
        f.unlink(missing_ok=True)
    try:
        build_demo_profile(tmp)
        src, dst = sqlite3.connect(tmp), sqlite3.connect(path, timeout=10)
        try:
            src.backup(dst)
        finally:
            src.close()
            dst.close()
    finally:
        for f in parts:
            f.unlink(missing_ok=True)
    return path


def final_backup(store: ProfileStore, profile: Profile) -> Path | None:
    """Back up a profile's database into <its backup folder>/removed before it is deleted. None if it has none, and
    for the demo, which can be built again."""
    from .backup import backup_dir, backup_now
    from .db import connect
    from .repo import Repos

    path = store.db_path(profile)
    if profile.demo or not path.exists():
        return None
    repos = Repos.open(connect(path, migrate_db=False))
    try:
        return backup_now(repos.conn, backup_dir(repos) / "removed", keep=10_000)
    finally:
        repos.conn.close()
