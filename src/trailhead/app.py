"""QApplication bootstrap: fonts + QSS, open DB, show MainWindow."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from .ui import theme

APP_NAME = "Trailhead"
APP_ID = "com.ericstager.Trailhead"
log = logging.getLogger(__name__)


def create_app(qt_args: list[str] | None = None) -> QApplication:
    if sys.platform == "win32":
        # The taskbar groups windows and pins by this ID; the installer's Start menu shortcut carries the same one.
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    app = QApplication.instance() or QApplication(qt_args or ["trailhead"])
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName("Trailhead")
    app.setOrganizationName(APP_NAME)
    app.setDesktopFileName(APP_ID)  # matches the .desktop file
    if sys.platform == "darwin":
        from PySide6.QtCore import Qt

        # The title bar and menus are drawn by macOS: keep them dark like the app when the Mac is in light mode.
        app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    theme.apply_theme(app)
    from PySide6.QtGui import QIcon

    app.setWindowIcon(QIcon(str(theme.THEME_DIR / "app-icon.svg")))
    return app


def create_context(db_path: Path | str):
    from .context import AppContext
    from .data.db import connect
    from .data.repo import Repos
    from .market.manual_provider import create_provider
    from .market.service import MarketService

    conn = connect(db_path)
    ctx = AppContext(Repos.open(conn), Path(db_path))
    ctx.market = MarketService(Path(db_path), lambda: create_provider(ctx.setting("market.provider") or "yfinance"),
                               today_fn=lambda: ctx.today())
    from .alerts.service import AlertService

    ctx.alerts = AlertService(ctx.repos, lambda: ctx.today())
    return ctx


def build_window(ctx):
    from .ui.main_window import MainWindow

    return MainWindow(ctx)


class Session:
    """The open profile: its context and window. Switching opens the other profile in a new window, in the same
    place on screen, then closes this one (which saves its state and daily backup) and its database."""

    def __init__(self, store):
        self.store = store
        self.ctx = None
        self.win = None

    def open(self, profile, geometry=None) -> None:
        from PySide6.QtCore import QTimer

        from .data.profiles import create_profile_db

        path = create_profile_db(self.store, profile)
        log.info("Profile %s: %s", profile.name, path)
        ctx = create_context(path)
        ctx.profile, ctx.profiles = profile, self.store
        try:
            win = build_window(ctx)
        except Exception:
            ctx.repos.conn.close()
            raise
        if geometry is not None:
            win.restoreGeometry(geometry)
        win.profile_switch_requested.connect(self.switch)
        win.demo_reset_requested.connect(self.reset_demo)
        win.show()
        QTimer.singleShot(300, win, win.startup)  # dropped if the window is gone by then
        self.store.set_last(profile.id)
        self.ctx, self.win = ctx, win

    def switch(self, profile_id: str) -> None:
        from PySide6.QtCore import Qt, QThreadPool
        from PySide6.QtGui import QGuiApplication

        profile = self.store.get(profile_id)
        if profile is None or self.win is None:
            return
        old_ctx, old_win = self.ctx, self.win
        QGuiApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            # A price refresh or lookup still running would report to the old window and database.
            QThreadPool.globalInstance().waitForDone(20_000)
            QApplication.processEvents()
            try:
                self.open(profile, old_win.saveGeometry())
            except Exception as e:
                log.exception("Could not open profile %s", profile.name)
                from .ui.dialogs.base import info

                info(old_win, "Profile not opened", f"Could not open {profile.name}.\n\n{e}")
                return
            # Its widgets may still save state (column layouts are saved after a short delay), so the old
            # database stays open until the window is gone.
            conn = old_ctx.repos.conn
            old_win.destroyed.connect(lambda *_: conn.close())
            old_win.close()
            old_win.deleteLater()
        finally:
            QGuiApplication.restoreOverrideCursor()

    def reset_demo(self, profile_id: str) -> None:
        """Rebuild the demo (it stays open while its data is replaced), then reopen it to show the new data."""
        from PySide6.QtCore import QThreadPool

        from .data.profiles import reset_demo

        profile = self.store.get(profile_id)
        if profile is None or self.win is None:
            return
        QThreadPool.globalInstance().waitForDone(20_000)  # nothing still writing to the old data
        try:
            reset_demo(self.store, profile)
        except Exception as e:
            log.exception("Could not reset the demo")
            from .ui.dialogs.base import info

            info(self.win, "Demo not reset", f"The demo is as it was.\n\n{e}")
            return
        self.switch(profile_id)
        if self.ctx is not None:
            self.ctx.toast("Demo reset", "The made-up trades are dated to today again", "success")

    def close(self) -> None:
        if self.win is not None and self.win.isVisible():
            self.win.close()
        if self.ctx is not None:
            self.ctx.repos.conn.close()


def _quit_after(app: QApplication, args: argparse.Namespace) -> None:
    """--quit-after: the packaging smoke test starts the built app and expects it to exit 0 by itself."""
    if seconds := getattr(args, "quit_after", None):
        from PySide6.QtCore import QTimer

        QTimer.singleShot(int(seconds * 1000), app.quit)


def run(args: argparse.Namespace, qt_args: list[str]) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    app = create_app(qt_args)
    if args.gallery:
        from .ui.gallery import GalleryWindow

        win = GalleryWindow()
        win.show()
        return app.exec()

    if args.db:
        db_path = Path(args.db)
        log.info("Database: %s", db_path)
        ctx = create_context(db_path)
        win = build_window(ctx)
        win.show()
        from PySide6.QtCore import QTimer

        QTimer.singleShot(300, win.startup)
        _quit_after(app, args)
        code = app.exec()
        ctx.repos.conn.close()
        return code

    from .data.db import default_data_dir
    from .data.legacy import copy_legacy_flatpak_data, migrate_legacy_dirs
    from .data.profiles import ProfileError, ProfileStore

    migrate_legacy_dirs()
    try:
        copy_legacy_flatpak_data()
        store = ProfileStore(default_data_dir())
    except (ProfileError, OSError) as e:
        from .ui.dialogs.base import info

        info(None, "Trailhead can't start", str(e))
        return 1
    profile = store.last
    if getattr(args, "profile", None):
        profile = store.find(args.profile)
        if profile is None:
            names = ", ".join(p.name for p in store.list())
            log.error("No profile called %r (profiles: %s)", args.profile, names)
            return 2
    session = Session(store)
    session.open(profile)
    _quit_after(app, args)
    code = app.exec()
    session.close()
    return code
