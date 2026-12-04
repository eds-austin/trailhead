"""Profile dialogs: add, rename and remove a profile (one person's separate set of portfolios)."""

from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QLineEdit, QWidget

from ...data.profiles import DEFAULT_NAME, MAX_NAME, Profile, ProfileError, ProfileStore
from ..widgets.common import label
from .base import AppDialog, FieldGrid


class AddProfileDialog(AppDialog):
    """Name the new profile. The first time, also name the current one if it's still called "Me"."""

    def __init__(self, store: ProfileStore, current: Profile, parent: QWidget | None = None):
        super().__init__("Add profile", parent, width=440, primary_text="Add profile")
        self.store = store
        self.current = current
        self.result: Profile | None = None
        g = FieldGrid()
        self.grid = g
        self.name = QLineEdit()
        self.name.setMaxLength(MAX_NAME)
        self.name.setPlaceholderText("e.g. Mom")
        g.add("name", "Name", self.name)
        self.current_name: QLineEdit | None = None
        if not store.is_multi() and current.name == DEFAULT_NAME:
            g.next_row()
            self.current_name = QLineEdit(current.name)
            self.current_name.setMaxLength(MAX_NAME)
            self.current_name.setPlaceholderText("e.g. your name")
            g.add("current", "Your profile", self.current_name)
        self.body.addLayout(g)
        hint = label("A profile has its own portfolios, prices, settings, alerts and backups. Nothing is shared "
                     "between profiles. Switch between them from the name at the top right.", role="muted")
        hint.setWordWrap(True)
        self.body.addWidget(hint)
        self.name.setFocus()

    def submit(self) -> bool:
        self.grid.clear_errors()
        if self.current_name is not None:
            new = " ".join(self.current_name.text().split())
            if new.casefold() == " ".join(self.name.text().split()).casefold():
                self.grid.set_error("name", "Use a different name from your profile")
                return False
            if new != self.current.name:
                try:
                    self.current = self.store.rename(self.current.id, new)
                except ProfileError as e:
                    self.grid.set_error("current", str(e))
                    return False
        try:
            self.result = self.store.add(self.name.text())
        except ProfileError as e:
            self.grid.set_error("name", str(e))
            return False
        return True


class RenameProfileDialog(AppDialog):
    def __init__(self, store: ProfileStore, profile: Profile, parent: QWidget | None = None):
        super().__init__("Rename profile", parent, width=400, primary_text="Rename")
        self.store = store
        self.profile = profile
        self.result: Profile | None = None
        g = FieldGrid()
        self.grid = g
        self.name = QLineEdit(profile.name)
        self.name.setMaxLength(MAX_NAME)
        g.add("name", "Name", self.name)
        self.body.addLayout(g)
        self.name.selectAll()
        self.name.setFocus()

    def submit(self) -> bool:
        self.grid.clear_errors()
        try:
            self.result = self.store.rename(self.profile.id, self.name.text())
        except ProfileError as e:
            self.grid.set_error("name", str(e))
            return False
        return True


class RemoveProfileDialog(AppDialog):
    """Pick a profile other than the open one. The caller backs it up and removes it."""

    def __init__(self, store: ProfileStore, current: Profile, parent: QWidget | None = None):
        super().__init__("Remove a profile", parent, width=460, primary_text="Remove profile")
        self.primary_btn.setProperty("variant", "danger-solid")
        self.choice: Profile | None = None
        g = FieldGrid()
        self.pick = QComboBox()
        for p in store.list():
            if p.id != current.id:
                self.pick.addItem(p.name, p.id)
        g.add("profile", "Profile", self.pick)
        self.body.addLayout(g)
        self.store = store
        warn = label("Its portfolios, settings and alerts are removed from Trailhead. A final backup is saved "
                     "first, in a \"removed\" folder inside that profile's backup folder; Restore… brings it back "
                     f"into a profile. The open profile ({current.name}) can't be removed.", role="muted")
        warn.setWordWrap(True)
        self.body.addWidget(warn)

    def submit(self) -> bool:
        self.choice = self.store.get(self.pick.currentData())
        return self.choice is not None
