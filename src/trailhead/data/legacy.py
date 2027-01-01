"""One-time moves of user data: from the app's old name (Portfolio Tracker), and from the Flatpak's old app ID.

Both run at startup before the database is opened. They act only when the old folder exists and the new one does
not, so they never overwrite data and do nothing after the first run.
"""

from __future__ import annotations

import logging
import os
import shutil
from pathlib import Path

import platformdirs

log = logging.getLogger(__name__)

LEGACY_APP_DIR_NAME = "PortfolioTracker"
LEGACY_BACKUP_DIR_NAME = "PortfolioTracker Backups"
LEGACY_FLATPAK_ID = "io.github.eds_austin.Trailhead"


def legacy_moves() -> list[tuple[Path, Path]]:
    """(old, new) pairs for the data, cache and default backup folders."""
    from .backup import default_backup_dir
    from .db import default_cache_dir, default_data_dir

    data = Path(platformdirs.user_data_dir(LEGACY_APP_DIR_NAME, appauthor=False))
    cache = Path(platformdirs.user_cache_dir(LEGACY_APP_DIR_NAME))
    backups = Path(platformdirs.user_documents_dir()) / LEGACY_BACKUP_DIR_NAME
    return [
        (data, default_data_dir()),
        (cache, default_cache_dir()),
        (backups, default_backup_dir()),
    ]


def migrate_legacy_dirs(moves: list[tuple[Path, Path]] | None = None) -> list[Path]:
    """Move each old folder to its new name if only the old one exists. Returns the new paths created."""
    moved = []
    for old, new in moves if moves is not None else legacy_moves():
        if old.is_dir() and not new.exists():
            try:
                new.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(old), str(new))
            except OSError:
                log.exception("Could not move %s to %s", old, new)
                continue
            log.info("Moved %s to %s", old, new)
            moved.append(new)
    return moved


def copy_legacy_flatpak_data(new: Path | None = None) -> Path | None:
    """In the Flatpak, bring over the data of the app's old ID. Returns the new folder if it was created.

    Flatpak keeps each app's data under its ID, so a new ID starts empty. The old folder is left as it was. The copy
    gets its final name only when complete; an OSError is for the caller to show, since starting without the data
    would look like losing it.
    """
    from .db import default_data_dir

    if os.environ.get("FLATPAK_ID", LEGACY_FLATPAK_ID) == LEGACY_FLATPAK_ID:
        return None
    new = new or default_data_dir()
    old = Path.home() / ".var" / "app" / LEGACY_FLATPAK_ID / "data" / new.name
    if new.exists() or not old.is_dir():
        return None
    partial = new.with_name(new.name + ".part")
    if partial.exists():
        shutil.rmtree(partial)
    shutil.copytree(old, partial)
    partial.rename(new)
    log.info("Copied %s to %s", old, new)
    return new
