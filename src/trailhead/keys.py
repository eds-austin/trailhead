"""Keyboard shortcuts as each platform expects and writes them.

Shortcuts are given in Qt's portable form ("Ctrl+N"); on a Mac Qt binds Ctrl to Command. Mac keyboards send media
keys from F5 and their delete key is Backspace, so the Mac gets its own keys for those, ahead of the others.
"""

from __future__ import annotations

import sys

MAC = sys.platform == "darwin"

REFRESH = ("Ctrl+R", "F5") if MAC else ("F5",)
DELETE = ("Ctrl+Backspace", "Del") if MAC else ("Del",)

# How a Mac writes them, in its modifier order (Control, Option, Shift, Command).
_MAC_MODIFIERS = {"Meta": "⌃", "Alt": "⌥", "Shift": "⇧", "Ctrl": "⌘"}
_MAC_KEYS = {"Backspace": "⌫", "Del": "⌦", "Return": "↩", "Esc": "⎋"}


def shortcut_text(keys: str, mac: bool = MAC) -> str:
    """A shortcut as menus show it: "Ctrl+N" on Linux and Windows, "⌘N" on a Mac."""
    if not mac:
        return keys
    *mods, key = keys.split("+")
    order = list(_MAC_MODIFIERS)
    return "".join(_MAC_MODIFIERS[m] for m in sorted(mods, key=order.index)) + _MAC_KEYS.get(key, key)


def refresh_text() -> str:
    return shortcut_text(REFRESH[0])
