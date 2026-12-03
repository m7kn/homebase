"""Urwid color palettes for homebase (default, solarized, monochrome)."""

PaletteEntry = tuple[str, str, str]

BAR_EMPTY_ATTR = "bar_normal"
BAR_EMPTY_FOCUS_ATTR = "bar_normal_focus"
BAR_COMPLETE_ATTR = "bar_complete"
BAR_WARN_ATTR = "bar_warn"
BAR_CRIT_ATTR = "bar_crit"
BAR_FILLED_ATTRS = (BAR_COMPLETE_ATTR, BAR_WARN_ATTR, BAR_CRIT_ATTR)

PALETTES: dict[str, list[PaletteEntry]] = {
    "default": [
        ("body", "light gray", "default"),
        ("sidebar", "light gray", "default"),
        ("sidebar_title", "light cyan,bold", "default"),
        ("sidebar_item", "light gray", "default"),
        ("sidebar_focus", "black,bold", "light cyan"),
        ("sidebar_active", "light cyan,bold", "default"),
        ("card_border", "dark cyan", "default"),
        ("card_title", "light cyan,bold", "default"),
        ("key", "dark cyan", "default"),
        ("value", "white", "default"),
        ("muted", "dark gray", "default"),
        ("header", "yellow,bold", "default"),
        ("row_normal", "light gray", "default"),
        ("row_focus", "black,bold", "light gray"),
        ("selected", "black,bold", "light gray"),
        ("bar_normal", "white", "dark gray"),
        ("bar_normal_focus", "light gray", "black"),
        ("bar_complete", "black,bold", "dark cyan"),
        ("bar_warn", "black,bold", "brown"),
        ("bar_crit", "white,bold", "dark red"),
        ("ok", "light green,bold", "default"),
        ("warn", "yellow,bold", "default"),
        ("error", "light red,bold", "default"),
        ("footer", "white", "black"),
        ("footer_key", "yellow,bold", "black"),
        ("footer_ok", "light green,bold", "black"),
        ("footer_error", "light red,bold", "black"),
        ("modal_bg", "white", "black"),
        ("modal_border", "light cyan", "black"),
        ("modal_header", "light cyan,bold", "black"),
        ("modal_item", "white", "black"),
        ("modal_focus", "black,bold", "light cyan"),
        ("modal_key", "yellow,bold", "black"),
        ("modal_desc", "light gray", "black"),
        ("modal_muted", "light gray", "black"),
        ("modal_ok", "light green,bold", "black"),
        ("modal_warn", "yellow,bold", "black"),
    ],
    "solarized": [
        ("body", "light gray", "default"),
        ("sidebar", "light gray", "default"),
        ("sidebar_title", "yellow,bold", "default"),
        ("sidebar_item", "light gray", "default"),
        ("sidebar_focus", "black,bold", "yellow"),
        ("sidebar_active", "yellow,bold", "default"),
        ("card_border", "dark blue", "default"),
        ("card_title", "light blue,bold", "default"),
        ("key", "dark cyan", "default"),
        ("value", "white", "default"),
        ("muted", "dark gray", "default"),
        ("header", "yellow,bold", "default"),
        ("row_normal", "light gray", "default"),
        ("row_focus", "black,bold", "dark cyan"),
        ("selected", "black,bold", "dark cyan"),
        ("bar_normal", "white", "dark gray"),
        ("bar_normal_focus", "light gray", "black"),
        ("bar_complete", "black,bold", "dark green"),
        ("bar_warn", "black,bold", "brown"),
        ("bar_crit", "white,bold", "dark red"),
        ("ok", "light green,bold", "default"),
        ("warn", "yellow,bold", "default"),
        ("error", "light red,bold", "default"),
        ("footer", "white", "black"),
        ("footer_key", "yellow,bold", "black"),
        ("footer_ok", "light green,bold", "black"),
        ("footer_error", "light red,bold", "black"),
        ("modal_bg", "white", "black"),
        ("modal_border", "light cyan", "black"),
        ("modal_header", "light cyan,bold", "black"),
        ("modal_item", "white", "black"),
        ("modal_focus", "black,bold", "light cyan"),
        ("modal_key", "yellow,bold", "black"),
        ("modal_desc", "light gray", "black"),
        ("modal_muted", "light gray", "black"),
        ("modal_ok", "light green,bold", "black"),
        ("modal_warn", "yellow,bold", "black"),
    ],
    "monochrome": [
        ("body", "default", "default"),
        ("sidebar", "default", "default"),
        ("sidebar_title", "bold", "default"),
        ("sidebar_item", "default", "default"),
        ("sidebar_focus", "standout,bold", "default"),
        ("sidebar_active", "bold,underline", "default"),
        ("card_border", "default", "default"),
        ("card_title", "bold", "default"),
        ("key", "bold", "default"),
        ("value", "default", "default"),
        ("muted", "default", "default"),
        ("header", "bold,underline", "default"),
        ("row_normal", "default", "default"),
        ("row_focus", "standout", "default"),
        ("selected", "standout", "default"),
        ("bar_normal", "default", "default"),
        ("bar_normal_focus", "white", "black"),
        ("bar_complete", "standout", "default"),
        ("bar_warn", "standout", "default"),
        ("bar_crit", "standout,bold", "default"),
        ("ok", "bold", "default"),
        ("warn", "bold", "default"),
        ("error", "standout,bold", "default"),
        ("footer", "standout", "default"),
        ("footer_key", "standout,bold", "default"),
        ("footer_ok", "standout,bold", "default"),
        ("footer_error", "standout,bold", "default"),
        ("modal_bg", "default", "default"),
        ("modal_border", "bold", "default"),
        ("modal_header", "bold,underline", "default"),
        ("modal_item", "default", "default"),
        ("modal_focus", "standout,bold", "default"),
        ("modal_key", "bold", "default"),
        ("modal_desc", "default", "default"),
        ("modal_muted", "default", "default"),
        ("modal_ok", "bold", "default"),
        ("modal_warn", "bold", "default"),
    ],
}


def _palette_attr_names() -> set[str]:
    """Return every display attribute name defined across all themes."""
    return {attr for entries in PALETTES.values() for attr, _, _ in entries}


def build_focus_map(focus_attr: str = "selected") -> dict[str | None, str]:
    """Build a focus map that keeps progress bars readable on the selected row.

    Text and container attributes collapse onto *focus_attr* so the focused row
    renders on one uniform inverse background. Progress-bar segments are the
    exception: filled segments keep their normal colour coding, while the empty
    track switches to the dark ``bar_normal_focus`` style so the filled and
    empty portions stay clearly separated inside the selection bar.
    """
    names = _palette_attr_names()
    names.add(focus_attr)
    focus_map: dict[str | None, str] = {None: focus_attr, **{name: focus_attr for name in names}}

    for attr in BAR_FILLED_ATTRS:
        focus_map[attr] = attr
    focus_map[BAR_EMPTY_ATTR] = BAR_EMPTY_FOCUS_ATTR
    focus_map[BAR_EMPTY_FOCUS_ATTR] = BAR_EMPTY_FOCUS_ATTR
    return focus_map


def get_palette(theme_name: str = "default") -> list[PaletteEntry]:
    """Return the urwid palette list for the configured theme."""
    return PALETTES.get(theme_name.lower(), PALETTES["default"])
