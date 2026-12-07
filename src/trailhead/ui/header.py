"""Top header bar: portfolio switcher, price status, refresh, profile, bell, Cash, New Trade."""

from __future__ import annotations

from PySide6.QtCore import QSize, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QMenu, QPushButton

from ..keys import refresh_text, shortcut_text
from . import theme
from .theme import tokens
from .widgets.badge import Badge
from .widgets.common import button, icon_button
from .widgets.status_chip import BellButton, PriceStatusChip


class Header(QFrame):
    refresh_clicked = Signal()
    bell_clicked = Signal()
    cash_clicked = Signal()
    new_trade_clicked = Signal()
    switch_requested = Signal(str)  # page key
    profile_requested = Signal(str)  # profile id
    add_profile_clicked = Signal()
    rename_profile_clicked = Signal()
    remove_profile_clicked = Signal()
    demo_clicked = Signal()
    reset_demo_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("header")
        h = QHBoxLayout(self)
        h.setContentsMargins(tokens.WINDOW_PAD, 0, tokens.WINDOW_PAD, 0)
        h.setSpacing(tokens.SPACE[2])
        self.title = QPushButton("Dashboard")
        self.title.setProperty("variant", "ghost")
        self.title.setFont(theme.font("title"))
        self.title.setStyleSheet(f"color: {theme.palette().text}; text-align: left;")
        self.title.setIcon(theme.icon("chevron-down", theme.palette().text_muted, 16))
        self.title.setIconSize(QSize(16, 16))
        self.title.setLayoutDirection(self.title.layoutDirection().RightToLeft)
        self._menu = QMenu(self)
        self.title.setMenu(self._menu)
        h.addWidget(self.title)
        h.addSpacing(tokens.SPACE[3])
        self.chip = PriceStatusChip()
        h.addWidget(self.chip)
        self.refresh_btn = icon_button("refresh-cw", f"Refresh prices ({refresh_text()})")
        self.refresh_btn.clicked.connect(self.refresh_clicked.emit)
        h.addWidget(self.refresh_btn)
        h.addStretch(1)
        self.demo_badge = Badge("Demo", "info")
        self.demo_badge.setToolTip("Made-up demo data: the prices never refresh and nothing is backed up")
        self.demo_badge.hide()
        h.addWidget(self.demo_badge)
        self.profile_btn = QPushButton()
        self.profile_btn.setObjectName("profileChip")
        self.profile_btn.setProperty("variant", "ghost")
        self.profile_btn.setIcon(theme.icon("user", theme.palette().text_muted, 16))
        self.profile_btn.setIconSize(QSize(16, 16))
        self.profile_btn.setToolTip("Profile: whose portfolios these are")
        self._profile_menu = QMenu(self)
        self.profile_btn.setMenu(self._profile_menu)
        self.profile_btn.hide()
        h.addWidget(self.profile_btn)
        self.bell = BellButton()
        self.bell.clicked.connect(self.bell_clicked.emit)
        h.addWidget(self.bell)
        self.cash_btn = button("Cash", icon="wallet", tooltip=f"Deposit / withdraw ({shortcut_text('Ctrl+D')})")
        self.cash_btn.clicked.connect(self.cash_clicked.emit)
        h.addWidget(self.cash_btn)
        self.new_trade_btn = button("New Trade", "primary", icon="plus",
                                    tooltip=f"New trade ({shortcut_text('Ctrl+N')})")
        self.new_trade_btn.clicked.connect(self.new_trade_clicked.emit)
        h.addWidget(self.new_trade_btn)

    def set_title(self, text: str) -> None:
        self.title.setText(text + "  ")

    def set_switch_targets(self, items: list[tuple[str, str]]) -> None:
        self._menu.clear()
        for key, text in items:
            self._menu.addAction(text, lambda k=key: self.switch_requested.emit(k))

    def set_profiles(self, items: list[tuple[str, str]], current: str | None, demo: str | None = None) -> None:
        """items: (id, name); demo: the demo profile's id, if there is one. Hidden when there are no profiles
        (started with --db)."""
        self.profile_btn.setVisible(bool(items))
        self.demo_badge.setVisible(bool(items) and demo is not None and demo == current)
        m = self._profile_menu
        m.clear()
        if not items:
            return
        self.profile_btn.setText(next((n for i, n in items if i == current), ""))
        for pid, name in items:
            a = m.addAction(name, lambda k=pid: self.profile_requested.emit(k))
            a.setCheckable(True)
            a.setChecked(pid == current)
        m.addSeparator()
        muted = theme.palette().text_muted
        if demo is None:
            m.addAction(theme.icon("flask-conical", muted, 16), "Try the demo", self.demo_clicked.emit)
        elif demo == current:
            m.addAction(theme.icon("rotate-ccw", muted, 16), "Reset demo…", self.reset_demo_clicked.emit)
        m.addAction(theme.icon("user-plus", theme.palette().text_muted, 16), "Add profile…",
                    self.add_profile_clicked.emit)
        m.addAction(theme.icon("pencil", theme.palette().text_muted, 16), "Rename profile…",
                    self.rename_profile_clicked.emit)
        rm = m.addAction(theme.icon("trash-2", theme.palette().text_muted, 16), "Remove a profile…",
                         self.remove_profile_clicked.emit)
        rm.setEnabled(len(items) > 1)

    def set_refresh_enabled(self, enabled: bool, tooltip: str | None = None) -> None:
        self.refresh_btn.setEnabled(enabled)
        self.refresh_btn.setToolTip(tooltip or f"Refresh prices ({refresh_text()})")

    def set_type_labels(self, entry_label: str, cash_label: str) -> None:
        """The primary and Cash buttons are named for the current portfolio type (New Trade / New Account …)."""
        self.new_trade_btn.setText(entry_label)
        self.new_trade_btn.setToolTip(f"{entry_label} ({shortcut_text('Ctrl+N')})")
        self.cash_btn.setText(cash_label)
        cash_icon = "arrow-left-right" if cash_label != "Cash" else "wallet"
        self.cash_btn.setIcon(theme.icon(cash_icon, theme.palette().text_muted, size=16))
        self.cash_btn.setToolTip(f"{'Deposit, withdraw or transfer' if cash_label != 'Cash' else 'Deposit / withdraw'}"
                                 f" ({shortcut_text('Ctrl+D')})")

    def set_portfolio_actions_enabled(self, enabled: bool) -> None:
        self.cash_btn.setEnabled(enabled)
        self.new_trade_btn.setEnabled(enabled)
