"""Persistent left category sidebar with responsive compact mode (< 90 cols)."""

from collections.abc import Callable

import urwid

from homebase.strings import Strings
from homebase.ui.theme import build_focus_map
from homebase.ui.widgets import VimListBox

SIDEBAR_FULL_WIDTH = 22
SIDEBAR_COMPACT_WIDTH = 7
COMPACT_THRESHOLD_COLS = 90


class _SidebarItem(urwid.WidgetWrap):
    """Selectable category entry in the sidebar."""

    def __init__(self, category_id: int, full_label: str, short_label: str) -> None:
        self.category_id = category_id
        self.full_label = full_label
        self.short_label = short_label
        self._compact = False
        self._text = urwid.Text(f" {full_label}", wrap="clip")
        self._attr = urwid.AttrMap(
            self._text,
            "sidebar_item",
            build_focus_map("sidebar_focus"),
        )
        super().__init__(self._attr)

    def selectable(self) -> bool:
        return True

    def keypress(self, size: tuple[int, ...] | tuple[()], key: str) -> str | None:
        return key

    def set_compact(self, compact: bool) -> None:
        self._compact = compact
        if compact:
            self._text.set_text(self.short_label)
        else:
            self._text.set_text(f" {self.full_label}")

    def set_active(self, is_active: bool) -> None:
        attr = "sidebar_active" if is_active else "sidebar_item"
        self._attr.set_attr_map({None: attr})


class Sidebar(urwid.WidgetWrap):
    """Left-hand navigation sidebar with 10 numbered categories."""

    def __init__(
        self,
        strings: Strings,
        *,
        initial_category: int = 1,
        on_select: Callable[[int], None] | None = None,
        full_width: int = SIDEBAR_FULL_WIDTH,
    ) -> None:
        self._strings = strings
        self._on_select = on_select
        self._full_width = max(SIDEBAR_COMPACT_WIDTH, int(full_width))
        self._compact = False
        self._suppress_signal = False
        self._active_category = max(1, min(10, initial_category))

        sb = strings.sidebar
        entries = [
            (1, sb.overview, sb.overview_short),
            (2, sb.compute, sb.compute_short),
            (3, sb.storage, sb.storage_short),
            (4, sb.network, sb.network_short),
            (5, sb.devices, sb.devices_short),
            (6, sb.services, sb.services_short),
            (7, sb.environment, sb.environment_short),
            (8, sb.places, sb.places_short),
            (9, sb.config, sb.config_short),
            (10, sb.settings, sb.settings_short),
        ]
        self._items = [_SidebarItem(cid, full, short) for cid, full, short in entries]
        self._walker = urwid.SimpleFocusListWalker(self._items)
        self._listbox = VimListBox(self._walker)
        self._title_text = urwid.Text(("sidebar_title", f" {strings.app_title}"), wrap="clip")

        inner = urwid.Pile(
            [
                ("pack", self._title_text),
                ("pack", urwid.AttrMap(urwid.Divider("─"), "card_border")),
                ("weight", 1, self._listbox),
            ]
        )
        separator = urwid.AttrMap(urwid.SolidFill("│"), "card_border")
        layout = urwid.Columns(
            [
                ("weight", 1, urwid.AttrMap(inner, "sidebar")),
                ("fixed", 1, separator),
            ]
        )
        super().__init__(layout)

        urwid.connect_signal(self._walker, "modified", self._on_focus_modified)
        self.select_category(self._active_category, notify=False)

    @property
    def active_category(self) -> int:
        return self._active_category

    @property
    def is_compact(self) -> bool:
        return self._compact

    @property
    def preferred_width(self) -> int:
        return SIDEBAR_COMPACT_WIDTH if self._compact else self._full_width

    def set_compact(self, compact: bool) -> bool:
        """Toggle compact layout; returns True if mode changed."""
        if compact == self._compact:
            return False
        self._compact = compact
        for item in self._items:
            item.set_compact(compact)
        if compact:
            self._title_text.set_text(("sidebar_title", self._strings.app_title[:5]))
        else:
            self._title_text.set_text(("sidebar_title", f" {self._strings.app_title}"))
        return True

    def select_category(self, category_id: int, *, notify: bool = True) -> None:
        """Select category 1..10 and optionally invoke callback."""
        target = max(1, min(10, category_id))
        self._active_category = target
        self._refresh_active_styles()

        self._suppress_signal = True
        try:
            self._walker.set_focus(target - 1)
        finally:
            self._suppress_signal = False

        if notify and self._on_select is not None:
            self._on_select(target)

    def _refresh_active_styles(self) -> None:
        for item in self._items:
            item.set_active(item.category_id == self._active_category)

    def _on_focus_modified(self) -> None:
        if self._suppress_signal:
            return
        focus_pos = self._walker.focus
        if focus_pos is None or not (0 <= focus_pos < len(self._items)):
            return
        cat_id = self._items[focus_pos].category_id
        if cat_id != self._active_category:
            self._active_category = cat_id
            self._refresh_active_styles()
            if self._on_select is not None:
                self._on_select(cat_id)
