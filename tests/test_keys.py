import pytest

from trailhead import keys


@pytest.mark.parametrize(
    ("portable", "mac"),
    [("Ctrl+N", "⌘N"), ("Ctrl+\\", "⌘\\"), ("Ctrl+Backspace", "⌘⌫"), ("F5", "F5"), ("Shift+Ctrl+Alt+K", "⌥⇧⌘K")],
)
def test_a_mac_writes_shortcuts_with_its_symbols(portable: str, mac: str) -> None:
    assert keys.shortcut_text(portable, mac=True) == mac
    assert keys.shortcut_text(portable, mac=False) == portable


def test_the_first_key_is_the_one_shown() -> None:
    assert keys.refresh_text() == keys.shortcut_text(keys.REFRESH[0])
    assert "F5" in keys.REFRESH and "Del" in keys.DELETE  # the old keys keep working everywhere
