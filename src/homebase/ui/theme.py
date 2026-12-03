"""Urwid color palettes for homebase (dark, solarized, light) with overrides."""

PaletteEntry = tuple[str, str, str]

BAR_EMPTY_ATTR = "bar_normal"
BAR_EMPTY_FOCUS_ATTR = "bar_normal_focus"
BAR_COMPLETE_ATTR = "bar_complete"
BAR_WARN_ATTR = "bar_warn"
BAR_CRIT_ATTR = "bar_crit"
BAR_FILLED_ATTRS = (BAR_COMPLETE_ATTR, BAR_WARN_ATTR, BAR_CRIT_ATTR)

PALETTES: dict[str, list[PaletteEntry]] = {
    "dark": [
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
    "light": [
        ("body", "black", "default"),
        ("sidebar", "black", "default"),
        ("sidebar_title", "dark blue,bold", "default"),
        ("sidebar_item", "black", "default"),
        ("sidebar_focus", "white,bold", "dark blue"),
        ("sidebar_active", "dark blue,bold", "default"),
        ("card_border", "dark blue", "default"),
        ("card_title", "dark blue,bold", "default"),
        ("key", "dark blue", "default"),
        ("value", "black", "default"),
        ("muted", "dark gray", "default"),
        ("header", "dark red,bold", "default"),
        ("row_normal", "black", "default"),
        ("row_focus", "white,bold", "dark blue"),
        ("selected", "white,bold", "dark blue"),
        ("bar_normal", "black", "light gray"),
        ("bar_normal_focus", "white", "dark gray"),
        ("bar_complete", "white,bold", "dark green"),
        ("bar_warn", "black,bold", "yellow"),
        ("bar_crit", "white,bold", "dark red"),
        ("ok", "dark green,bold", "default"),
        ("warn", "brown,bold", "default"),
        ("error", "dark red,bold", "default"),
        ("footer", "black", "light gray"),
        ("footer_key", "dark blue,bold", "light gray"),
        ("footer_ok", "dark green,bold", "light gray"),
        ("footer_error", "dark red,bold", "light gray"),
        ("modal_bg", "black", "light gray"),
        ("modal_border", "dark blue", "light gray"),
        ("modal_header", "dark blue,bold", "light gray"),
        ("modal_item", "black", "light gray"),
        ("modal_focus", "white,bold", "dark blue"),
        ("modal_key", "dark red,bold", "light gray"),
        ("modal_desc", "black", "light gray"),
        ("modal_muted", "dark gray", "light gray"),
        ("modal_ok", "dark green,bold", "light gray"),
        ("modal_warn", "brown,bold", "light gray"),
    ],
    # Legacy alias kept for older configs that used the "monochrome" name.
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


def _apply_theme_overrides(
    palette: list[PaletteEntry],
    overrides: dict[str, str | None],
) -> list[PaletteEntry]:
    """Apply [theme] color overrides to a palette by display-attribute name."""

    def with_weights(base: str, color: str) -> str:
        weights = [
            part.strip()
            for part in base.split(",")
            if part.strip() in ("bold", "underline", "standout", "blink", "italics")
        ]
        return ",".join([color, *weights]) if weights else color

    attr_map = {
        "border": ("card_border", "modal_border"),
        "accent": (
            "sidebar_title",
            "sidebar_focus",
            "card_title",
            "key",
            "modal_header",
            "modal_focus",
        ),
        "ok": ("ok", "footer_ok", "modal_ok"),
        "warn": ("warn", "modal_warn", "bar_warn"),
        "err": ("error", "footer_error", "bar_crit"),
        "muted": ("muted", "modal_muted", "modal_desc"),
    }
    selected_attrs = ("sidebar_focus", "row_focus", "selected", "modal_focus")

    by_attr = {attr: (fg, bg) for attr, fg, bg in palette}

    for override_name, attr_names in attr_map.items():
        color = overrides.get(override_name)
        if not color:
            continue
        for attr in attr_names:
            base_fg, base_bg = by_attr.get(attr, (color, "default"))
            by_attr[attr] = (with_weights(base_fg, color), base_bg)

    selected_fg = overrides.get("selected_fg")
    selected_bg = overrides.get("selected_bg")
    if selected_fg or selected_bg:
        for attr in selected_attrs:
            base_fg, base_bg = by_attr.get(attr, ("white", "black"))
            if selected_fg:
                base_fg = with_weights(base_fg, selected_fg)
            if selected_bg:
                base_bg = selected_bg
            by_attr[attr] = (base_fg, base_bg)

    return [(attr, fg, bg) for attr, (fg, bg) in by_attr.items()]


def build_focus_map(focus_attr: str = "selected") -> dict[str | None, str]:
    """Build a focus map that keeps progress bars readable on the selected row.

    Text and container attributes collapse onto *focus_attr* so the focused row
    renders on one uniform inverse background. Progress-bar segments are the
    exception: filled segments keep their normal colour coding, while the empty
    track switches to the contrasting ``bar_normal_focus`` style so the filled
    and empty portions stay clearly separated inside the selection bar.
    """
    names = _palette_attr_names()
    names.add(focus_attr)
    focus_map: dict[str | None, str] = {None: focus_attr, **{name: focus_attr for name in names}}

    for attr in BAR_FILLED_ATTRS:
        focus_map[attr] = attr
    focus_map[BAR_EMPTY_ATTR] = BAR_EMPTY_FOCUS_ATTR
    focus_map[BAR_EMPTY_FOCUS_ATTR] = BAR_EMPTY_FOCUS_ATTR
    return focus_map


def get_palette(
    theme_name: str = "dark",
    *,
    overrides: dict[str, str | None] | None = None,
) -> list[PaletteEntry]:
    """Return the urwid palette for a preset, with optional color overrides."""
    palette = PALETTES.get(str(theme_name).lower(), PALETTES["dark"])
    if not overrides:
        return palette
    return _apply_theme_overrides(palette, overrides)


def theme_overrides(theme_config: object) -> dict[str, str | None]:
    """Extract the override mapping from a ThemeConfig instance."""
    return {
        key: getattr(theme_config, key, None)
        for key in ("border", "accent", "ok", "warn", "err", "muted", "selected_bg", "selected_fg")
    }
