"""Urwid color palettes for homebase's built-in themes with optional overrides."""

PaletteEntry = tuple[str, str, str] | tuple[str, str, str, str | None, str, str]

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
        ("body", "light gray", "black", None, "#839496", "#002b36"),
        ("sidebar", "light gray", "dark cyan", None, "#839496", "#073642"),
        ("sidebar_title", "light gray,bold", "dark cyan", None, "#93a1a1", "#073642"),
        ("sidebar_item", "light gray", "dark cyan", None, "#839496", "#073642"),
        ("sidebar_focus", "white,bold", "dark blue", None, "#fdf6e3", "#268bd2"),
        ("sidebar_active", "light cyan,bold", "dark cyan", None, "#2aa198", "#073642"),
        ("card_border", "dark blue", "black", None, "#268bd2", "#002b36"),
        ("card_title", "light cyan,bold", "black", None, "#2aa198", "#002b36"),
        ("key", "dark cyan", "black", None, "#2aa198", "#002b36"),
        ("value", "light gray", "black", None, "#839496", "#002b36"),
        ("muted", "dark gray", "black", None, "#586e75", "#002b36"),
        ("header", "light gray,bold", "black", None, "#93a1a1", "#002b36"),
        ("row_normal", "light gray", "black", None, "#839496", "#002b36"),
        ("row_focus", "white,bold", "dark blue", None, "#fdf6e3", "#268bd2"),
        ("selected", "white,bold", "dark blue", None, "#fdf6e3", "#268bd2"),
        ("bar_normal", "dark gray", "dark cyan", None, "#586e75", "#073642"),
        ("bar_normal_focus", "white", "dark gray", None, "#fdf6e3", "#586e75"),
        ("bar_complete", "black,bold", "dark green", None, "#002b36", "#859900"),
        ("bar_warn", "black,bold", "brown", None, "#002b36", "#b58900"),
        ("bar_crit", "white,bold", "dark red", None, "#fdf6e3", "#dc322f"),
        ("ok", "light green,bold", "black", None, "#859900", "#002b36"),
        ("warn", "yellow,bold", "black", None, "#b58900", "#002b36"),
        ("error", "light red,bold", "black", None, "#dc322f", "#002b36"),
        ("footer", "light gray", "dark cyan", None, "#839496", "#073642"),
        ("footer_key", "light cyan,bold", "dark cyan", None, "#2aa198", "#073642"),
        ("footer_ok", "light green,bold", "dark cyan", None, "#859900", "#073642"),
        ("footer_error", "light red,bold", "dark cyan", None, "#dc322f", "#073642"),
        ("modal_bg", "light gray", "black", None, "#839496", "#002b36"),
        ("modal_border", "dark blue", "black", None, "#268bd2", "#002b36"),
        ("modal_header", "light gray,bold", "black", None, "#93a1a1", "#002b36"),
        ("modal_item", "light gray", "black", None, "#839496", "#002b36"),
        ("modal_focus", "white,bold", "dark blue", None, "#fdf6e3", "#268bd2"),
        ("modal_key", "light cyan,bold", "black", None, "#2aa198", "#002b36"),
        ("modal_desc", "light gray", "black", None, "#839496", "#002b36"),
        ("modal_muted", "dark gray", "black", None, "#586e75", "#002b36"),
        ("modal_ok", "light green,bold", "black", None, "#859900", "#002b36"),
        ("modal_warn", "yellow,bold", "black", None, "#b58900", "#002b36"),
    ],
    "light": [
        ("body", "black", "light gray", None, "#1f2328", "#f6f8fa"),
        ("sidebar", "black", "light gray", None, "#1f2328", "#f6f8fa"),
        ("sidebar_title", "dark blue,bold", "light gray", None, "#0969da", "#f6f8fa"),
        ("sidebar_item", "black", "light gray", None, "#1f2328", "#f6f8fa"),
        ("sidebar_focus", "white,bold", "dark blue", None, "#ffffff", "#0969da"),
        ("sidebar_active", "dark blue,bold", "light gray", None, "#0969da", "#f6f8fa"),
        ("card_border", "dark blue", "light gray", None, "#0969da", "#f6f8fa"),
        ("card_title", "dark blue,bold", "light gray", None, "#0969da", "#f6f8fa"),
        ("key", "dark blue", "light gray", None, "#0969da", "#f6f8fa"),
        ("value", "black", "light gray", None, "#1f2328", "#f6f8fa"),
        ("muted", "dark gray", "light gray", None, "#57606a", "#f6f8fa"),
        ("header", "dark blue,bold", "light gray", None, "#0969da", "#f6f8fa"),
        ("row_normal", "black", "light gray", None, "#1f2328", "#f6f8fa"),
        ("row_focus", "white,bold", "dark blue", None, "#ffffff", "#0969da"),
        ("selected", "white,bold", "dark blue", None, "#ffffff", "#0969da"),
        ("bar_normal", "dark gray", "white", None, "#57606a", "#ffffff"),
        ("bar_normal_focus", "white", "dark gray", None, "#ffffff", "#57606a"),
        ("bar_complete", "white,bold", "dark green", None, "#ffffff", "#1a7f37"),
        ("bar_warn", "white,bold", "brown", None, "#ffffff", "#9a6700"),
        ("bar_crit", "white,bold", "dark red", None, "#ffffff", "#cf222e"),
        ("ok", "dark green,bold", "light gray", None, "#1a7f37", "#f6f8fa"),
        ("warn", "brown,bold", "light gray", None, "#9a6700", "#f6f8fa"),
        ("error", "dark red,bold", "light gray", None, "#cf222e", "#f6f8fa"),
        ("footer", "black", "white", None, "#1f2328", "#ffffff"),
        ("footer_key", "dark blue,bold", "white", None, "#0969da", "#ffffff"),
        ("footer_ok", "dark green,bold", "white", None, "#1a7f37", "#ffffff"),
        ("footer_error", "dark red,bold", "white", None, "#cf222e", "#ffffff"),
        ("modal_bg", "black", "white", None, "#1f2328", "#ffffff"),
        ("modal_border", "dark blue", "white", None, "#0969da", "#ffffff"),
        ("modal_header", "dark blue,bold", "white", None, "#0969da", "#ffffff"),
        ("modal_item", "black", "white", None, "#1f2328", "#ffffff"),
        ("modal_focus", "white,bold", "dark blue", None, "#ffffff", "#0969da"),
        ("modal_key", "dark blue,bold", "white", None, "#0969da", "#ffffff"),
        ("modal_desc", "dark gray", "white", None, "#57606a", "#ffffff"),
        ("modal_muted", "dark gray", "white", None, "#57606a", "#ffffff"),
        ("modal_ok", "dark green,bold", "white", None, "#1a7f37", "#ffffff"),
        ("modal_warn", "brown,bold", "white", None, "#9a6700", "#ffffff"),
    ],
    "catppuccin": [
        ("body", "light gray", "black", None, "#cdd6f4", "#1e1e2e"),
        ("sidebar", "light gray", "black", None, "#cdd6f4", "#181825"),
        ("sidebar_title", "light magenta,bold", "black", None, "#cba6f7,bold", "#181825"),
        ("sidebar_item", "light gray", "black", None, "#cdd6f4", "#181825"),
        ("sidebar_focus", "black,bold", "light blue", None, "#11111b,bold", "#89b4fa"),
        ("sidebar_active", "light blue,bold", "black", None, "#89b4fa,bold", "#181825"),
        ("card_border", "light blue", "black", None, "#89b4fa", "#1e1e2e"),
        ("card_title", "light blue,bold", "black", None, "#89b4fa,bold", "#1e1e2e"),
        ("key", "light blue", "black", None, "#89b4fa", "#1e1e2e"),
        ("value", "light gray", "black", None, "#cdd6f4", "#1e1e2e"),
        ("muted", "dark gray", "black", None, "#6c7086", "#1e1e2e"),
        ("header", "light magenta,bold", "black", None, "#cba6f7,bold", "#1e1e2e"),
        ("row_normal", "light gray", "black", None, "#cdd6f4", "#1e1e2e"),
        ("row_focus", "black,bold", "light blue", None, "#11111b,bold", "#89b4fa"),
        ("selected", "black,bold", "light blue", None, "#11111b,bold", "#89b4fa"),
        ("bar_normal", "light gray", "dark gray", None, "#6c7086", "#313244"),
        ("bar_normal_focus", "light blue", "black", None, "#89b4fa", "#11111b"),
        ("bar_complete", "black,bold", "light green", None, "#11111b,bold", "#a6e3a1"),
        ("bar_warn", "black,bold", "yellow", None, "#11111b,bold", "#f9e2af"),
        ("bar_crit", "black,bold", "light red", None, "#11111b,bold", "#f38ba8"),
        ("ok", "light green,bold", "black", None, "#a6e3a1,bold", "#1e1e2e"),
        ("warn", "yellow,bold", "black", None, "#f9e2af,bold", "#1e1e2e"),
        ("error", "light red,bold", "black", None, "#f38ba8,bold", "#1e1e2e"),
        ("footer", "light gray", "black", None, "#cdd6f4", "#181825"),
        ("footer_key", "light blue,bold", "black", None, "#89b4fa,bold", "#181825"),
        ("footer_ok", "light green,bold", "black", None, "#a6e3a1,bold", "#181825"),
        ("footer_error", "light red,bold", "black", None, "#f38ba8,bold", "#181825"),
        ("modal_bg", "light gray", "black", None, "#cdd6f4", "#181825"),
        ("modal_border", "light blue", "black", None, "#89b4fa", "#181825"),
        ("modal_header", "light blue,bold", "black", None, "#89b4fa,bold", "#181825"),
        ("modal_item", "light gray", "black", None, "#cdd6f4", "#181825"),
        ("modal_focus", "black,bold", "light blue", None, "#11111b,bold", "#89b4fa"),
        ("modal_key", "light magenta,bold", "black", None, "#cba6f7,bold", "#181825"),
        ("modal_desc", "dark gray", "black", None, "#6c7086", "#181825"),
        ("modal_muted", "dark gray", "black", None, "#6c7086", "#181825"),
        ("modal_ok", "light green,bold", "black", None, "#a6e3a1,bold", "#181825"),
        ("modal_warn", "yellow,bold", "black", None, "#f9e2af,bold", "#181825"),
    ],
    "tokyo-night": [
        ("body", "light gray", "black", None, "#c0caf5", "#1a1b26"),
        ("sidebar", "light gray", "black", None, "#c0caf5", "#16161e"),
        ("sidebar_title", "light cyan,bold", "black", None, "#7dcfff,bold", "#16161e"),
        ("sidebar_item", "light gray", "black", None, "#c0caf5", "#16161e"),
        ("sidebar_focus", "black,bold", "light blue", None, "#15161e,bold", "#7aa2f7"),
        ("sidebar_active", "light blue,bold", "black", None, "#7aa2f7,bold", "#16161e"),
        ("card_border", "light blue", "black", None, "#7aa2f7", "#1a1b26"),
        ("card_title", "light blue,bold", "black", None, "#7aa2f7,bold", "#1a1b26"),
        ("key", "light cyan", "black", None, "#7dcfff", "#1a1b26"),
        ("value", "light gray", "black", None, "#c0caf5", "#1a1b26"),
        ("muted", "dark gray", "black", None, "#565f89", "#1a1b26"),
        ("header", "light cyan,bold", "black", None, "#7dcfff,bold", "#1a1b26"),
        ("row_normal", "light gray", "black", None, "#c0caf5", "#1a1b26"),
        ("row_focus", "black,bold", "light blue", None, "#15161e,bold", "#7aa2f7"),
        ("selected", "black,bold", "light blue", None, "#15161e,bold", "#7aa2f7"),
        ("bar_normal", "light gray", "dark gray", None, "#565f89", "#292e42"),
        ("bar_normal_focus", "light blue", "black", None, "#7aa2f7", "#15161e"),
        ("bar_complete", "black,bold", "light green", None, "#15161e,bold", "#9ece6a"),
        ("bar_warn", "black,bold", "yellow", None, "#15161e,bold", "#e0af68"),
        ("bar_crit", "black,bold", "light red", None, "#15161e,bold", "#f7768e"),
        ("ok", "light green,bold", "black", None, "#9ece6a,bold", "#1a1b26"),
        ("warn", "yellow,bold", "black", None, "#e0af68,bold", "#1a1b26"),
        ("error", "light red,bold", "black", None, "#f7768e,bold", "#1a1b26"),
        ("footer", "light gray", "black", None, "#c0caf5", "#16161e"),
        ("footer_key", "light blue,bold", "black", None, "#7aa2f7,bold", "#16161e"),
        ("footer_ok", "light green,bold", "black", None, "#9ece6a,bold", "#16161e"),
        ("footer_error", "light red,bold", "black", None, "#f7768e,bold", "#16161e"),
        ("modal_bg", "light gray", "black", None, "#c0caf5", "#16161e"),
        ("modal_border", "light blue", "black", None, "#7aa2f7", "#16161e"),
        ("modal_header", "light blue,bold", "black", None, "#7aa2f7,bold", "#16161e"),
        ("modal_item", "light gray", "black", None, "#c0caf5", "#16161e"),
        ("modal_focus", "black,bold", "light blue", None, "#15161e,bold", "#7aa2f7"),
        ("modal_key", "light cyan,bold", "black", None, "#7dcfff,bold", "#16161e"),
        ("modal_desc", "dark gray", "black", None, "#565f89", "#16161e"),
        ("modal_muted", "dark gray", "black", None, "#565f89", "#16161e"),
        ("modal_ok", "light green,bold", "black", None, "#9ece6a,bold", "#16161e"),
        ("modal_warn", "yellow,bold", "black", None, "#e0af68,bold", "#16161e"),
    ],
    "nord": [
        ("body", "light gray", "black", None, "#eceff4", "#2e3440"),
        ("sidebar", "light gray", "black", None, "#eceff4", "#3b4252"),
        ("sidebar_title", "light blue,bold", "black", None, "#81a1c1,bold", "#3b4252"),
        ("sidebar_item", "light gray", "black", None, "#eceff4", "#3b4252"),
        ("sidebar_focus", "black,bold", "light cyan", None, "#2e3440,bold", "#88c0d0"),
        ("sidebar_active", "light cyan,bold", "black", None, "#88c0d0,bold", "#3b4252"),
        ("card_border", "light cyan", "black", None, "#88c0d0", "#2e3440"),
        ("card_title", "light cyan,bold", "black", None, "#88c0d0,bold", "#2e3440"),
        ("key", "light blue", "black", None, "#81a1c1", "#2e3440"),
        ("value", "light gray", "black", None, "#eceff4", "#2e3440"),
        ("muted", "dark gray", "black", None, "#616e88", "#2e3440"),
        ("header", "light blue,bold", "black", None, "#81a1c1,bold", "#2e3440"),
        ("row_normal", "light gray", "black", None, "#eceff4", "#2e3440"),
        ("row_focus", "black,bold", "light cyan", None, "#2e3440,bold", "#88c0d0"),
        ("selected", "black,bold", "light cyan", None, "#2e3440,bold", "#88c0d0"),
        ("bar_normal", "light gray", "dark gray", None, "#616e88", "#434c5e"),
        ("bar_normal_focus", "light cyan", "black", None, "#88c0d0", "#2e3440"),
        ("bar_complete", "black,bold", "light green", None, "#2e3440,bold", "#a3be8c"),
        ("bar_warn", "black,bold", "yellow", None, "#2e3440,bold", "#ebcb8b"),
        ("bar_crit", "black,bold", "light red", None, "#2e3440,bold", "#bf616a"),
        ("ok", "light green,bold", "black", None, "#a3be8c,bold", "#2e3440"),
        ("warn", "yellow,bold", "black", None, "#ebcb8b,bold", "#2e3440"),
        ("error", "light red,bold", "black", None, "#bf616a,bold", "#2e3440"),
        ("footer", "light gray", "black", None, "#eceff4", "#3b4252"),
        ("footer_key", "light cyan,bold", "black", None, "#88c0d0,bold", "#3b4252"),
        ("footer_ok", "light green,bold", "black", None, "#a3be8c,bold", "#3b4252"),
        ("footer_error", "light red,bold", "black", None, "#bf616a,bold", "#3b4252"),
        ("modal_bg", "light gray", "black", None, "#eceff4", "#3b4252"),
        ("modal_border", "light cyan", "black", None, "#88c0d0", "#3b4252"),
        ("modal_header", "light cyan,bold", "black", None, "#88c0d0,bold", "#3b4252"),
        ("modal_item", "light gray", "black", None, "#eceff4", "#3b4252"),
        ("modal_focus", "black,bold", "light cyan", None, "#2e3440,bold", "#88c0d0"),
        ("modal_key", "light blue,bold", "black", None, "#81a1c1,bold", "#3b4252"),
        ("modal_desc", "dark gray", "black", None, "#616e88", "#3b4252"),
        ("modal_muted", "dark gray", "black", None, "#616e88", "#3b4252"),
        ("modal_ok", "light green,bold", "black", None, "#a3be8c,bold", "#3b4252"),
        ("modal_warn", "yellow,bold", "black", None, "#ebcb8b,bold", "#3b4252"),
    ],
    "gruvbox": [
        ("body", "light gray", "black", None, "#ebdbb2", "#282828"),
        ("sidebar", "light gray", "black", None, "#ebdbb2", "#3c3836"),
        ("sidebar_title", "yellow,bold", "black", None, "#fe8019,bold", "#3c3836"),
        ("sidebar_item", "light gray", "black", None, "#ebdbb2", "#3c3836"),
        ("sidebar_focus", "black,bold", "yellow", None, "#282828,bold", "#fe8019"),
        ("sidebar_active", "light cyan,bold", "black", None, "#83a598,bold", "#3c3836"),
        ("card_border", "light cyan", "black", None, "#83a598", "#282828"),
        ("card_title", "light cyan,bold", "black", None, "#83a598,bold", "#282828"),
        ("key", "light cyan", "black", None, "#83a598", "#282828"),
        ("value", "light gray", "black", None, "#ebdbb2", "#282828"),
        ("muted", "dark gray", "black", None, "#928374", "#282828"),
        ("header", "yellow,bold", "black", None, "#fe8019,bold", "#282828"),
        ("row_normal", "light gray", "black", None, "#ebdbb2", "#282828"),
        ("row_focus", "black,bold", "yellow", None, "#282828,bold", "#fe8019"),
        ("selected", "black,bold", "yellow", None, "#282828,bold", "#fe8019"),
        ("bar_normal", "light gray", "dark gray", None, "#928374", "#504945"),
        ("bar_normal_focus", "yellow", "black", None, "#fe8019", "#282828"),
        ("bar_complete", "black,bold", "light green", None, "#282828,bold", "#b8bb26"),
        ("bar_warn", "black,bold", "yellow", None, "#282828,bold", "#fabd2f"),
        ("bar_crit", "black,bold", "light red", None, "#282828,bold", "#fb4934"),
        ("ok", "light green,bold", "black", None, "#b8bb26,bold", "#282828"),
        ("warn", "yellow,bold", "black", None, "#fabd2f,bold", "#282828"),
        ("error", "light red,bold", "black", None, "#fb4934,bold", "#282828"),
        ("footer", "light gray", "black", None, "#ebdbb2", "#3c3836"),
        ("footer_key", "light cyan,bold", "black", None, "#83a598,bold", "#3c3836"),
        ("footer_ok", "light green,bold", "black", None, "#b8bb26,bold", "#3c3836"),
        ("footer_error", "light red,bold", "black", None, "#fb4934,bold", "#3c3836"),
        ("modal_bg", "light gray", "black", None, "#ebdbb2", "#3c3836"),
        ("modal_border", "light cyan", "black", None, "#83a598", "#3c3836"),
        ("modal_header", "light cyan,bold", "black", None, "#83a598,bold", "#3c3836"),
        ("modal_item", "light gray", "black", None, "#ebdbb2", "#3c3836"),
        ("modal_focus", "black,bold", "yellow", None, "#282828,bold", "#fe8019"),
        ("modal_key", "yellow,bold", "black", None, "#fe8019,bold", "#3c3836"),
        ("modal_desc", "dark gray", "black", None, "#928374", "#3c3836"),
        ("modal_muted", "dark gray", "black", None, "#928374", "#3c3836"),
        ("modal_ok", "light green,bold", "black", None, "#b8bb26,bold", "#3c3836"),
        ("modal_warn", "yellow,bold", "black", None, "#fabd2f,bold", "#3c3836"),
    ],
    "dracula": [
        ("body", "light gray", "black", None, "#f8f8f2", "#282a36"),
        ("sidebar", "light gray", "black", None, "#f8f8f2", "#21222c"),
        ("sidebar_title", "light cyan,bold", "black", None, "#8be9fd,bold", "#21222c"),
        ("sidebar_item", "light gray", "black", None, "#f8f8f2", "#21222c"),
        ("sidebar_focus", "black,bold", "light magenta", None, "#282a36,bold", "#bd93f9"),
        ("sidebar_active", "light magenta,bold", "black", None, "#bd93f9,bold", "#21222c"),
        ("card_border", "light magenta", "black", None, "#bd93f9", "#282a36"),
        ("card_title", "light magenta,bold", "black", None, "#bd93f9,bold", "#282a36"),
        ("key", "light cyan", "black", None, "#8be9fd", "#282a36"),
        ("value", "light gray", "black", None, "#f8f8f2", "#282a36"),
        ("muted", "dark gray", "black", None, "#6272a4", "#282a36"),
        ("header", "light cyan,bold", "black", None, "#8be9fd,bold", "#282a36"),
        ("row_normal", "light gray", "black", None, "#f8f8f2", "#282a36"),
        ("row_focus", "black,bold", "light magenta", None, "#282a36,bold", "#bd93f9"),
        ("selected", "black,bold", "light magenta", None, "#282a36,bold", "#bd93f9"),
        ("bar_normal", "light gray", "dark gray", None, "#6272a4", "#44475a"),
        ("bar_normal_focus", "light magenta", "black", None, "#bd93f9", "#282a36"),
        ("bar_complete", "black,bold", "light green", None, "#282a36,bold", "#50fa7b"),
        ("bar_warn", "black,bold", "yellow", None, "#282a36,bold", "#f1fa8c"),
        ("bar_crit", "black,bold", "light red", None, "#282a36,bold", "#ff5555"),
        ("ok", "light green,bold", "black", None, "#50fa7b,bold", "#282a36"),
        ("warn", "yellow,bold", "black", None, "#f1fa8c,bold", "#282a36"),
        ("error", "light red,bold", "black", None, "#ff5555,bold", "#282a36"),
        ("footer", "light gray", "black", None, "#f8f8f2", "#21222c"),
        ("footer_key", "light magenta,bold", "black", None, "#bd93f9,bold", "#21222c"),
        ("footer_ok", "light green,bold", "black", None, "#50fa7b,bold", "#21222c"),
        ("footer_error", "light red,bold", "black", None, "#ff5555,bold", "#21222c"),
        ("modal_bg", "light gray", "black", None, "#f8f8f2", "#21222c"),
        ("modal_border", "light magenta", "black", None, "#bd93f9", "#21222c"),
        ("modal_header", "light magenta,bold", "black", None, "#bd93f9,bold", "#21222c"),
        ("modal_item", "light gray", "black", None, "#f8f8f2", "#21222c"),
        ("modal_focus", "black,bold", "light magenta", None, "#282a36,bold", "#bd93f9"),
        ("modal_key", "light cyan,bold", "black", None, "#8be9fd,bold", "#21222c"),
        ("modal_desc", "dark gray", "black", None, "#6272a4", "#21222c"),
        ("modal_muted", "dark gray", "black", None, "#6272a4", "#21222c"),
        ("modal_ok", "light green,bold", "black", None, "#50fa7b,bold", "#21222c"),
        ("modal_warn", "yellow,bold", "black", None, "#f1fa8c,bold", "#21222c"),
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
    return {entry[0] for entries in PALETTES.values() for entry in entries}


def _entry_parts(
    entry: PaletteEntry,
) -> tuple[str, str, str, str | None, str, str]:
    """Return the six palette fields, filling omitted high-color values."""
    attr, fg, bg = entry[0], entry[1], entry[2]
    mono = entry[3] if len(entry) > 3 else None
    fg_high = entry[4] if len(entry) > 4 else fg
    bg_high = entry[5] if len(entry) > 5 else bg
    return attr, fg, bg, mono, fg_high, bg_high


def _is_high_color(value: str) -> bool:
    """Return True for urwid high-color specifications such as #rrggbb or h255."""
    name = value.split(",", 1)[0].strip().lower()
    return name.startswith(("#", "g", "h"))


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

    by_attr = {entry[0]: _entry_parts(entry) for entry in palette}

    for override_name, attr_names in attr_map.items():
        color = overrides.get(override_name)
        if not color:
            continue
        high_color = _is_high_color(color)
        for attr in attr_names:
            _, fg, bg, mono, fg_high, bg_high = by_attr.get(
                attr, (attr, "default", "default", None, "default", "default")
            )
            if high_color:
                fg_high = with_weights(fg, color)
            else:
                fg = with_weights(fg, color)
                fg_high = fg
            by_attr[attr] = (attr, fg, bg, mono, fg_high, bg_high)

    selected_fg = overrides.get("selected_fg")
    selected_bg = overrides.get("selected_bg")
    if selected_fg or selected_bg:
        for attr in selected_attrs:
            _, fg, bg, mono, fg_high, bg_high = by_attr.get(
                attr, (attr, "white", "black", None, "white", "black")
            )
            if selected_fg:
                if _is_high_color(selected_fg):
                    fg_high = with_weights(fg, selected_fg)
                else:
                    fg = with_weights(fg, selected_fg)
                    fg_high = fg
            if selected_bg:
                if _is_high_color(selected_bg):
                    bg_high = selected_bg
                else:
                    bg = selected_bg
                    bg_high = selected_bg
            by_attr[attr] = (attr, fg, bg, mono, fg_high, bg_high)

    return [
        (attr, fg, bg, mono, fg_high, bg_high)
        for attr, (_, fg, bg, mono, fg_high, bg_high) in by_attr.items()
    ]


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
