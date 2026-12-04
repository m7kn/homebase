"""Reusable urwid widgets and formatting helpers for homebase."""

from typing import Any

import urwid

from homebase.ui.theme import (
    BAR_COMPLETE_ATTR,
    BAR_CRIT_ATTR,
    BAR_EMPTY_ATTR,
    BAR_WARN_ATTR,
    build_focus_map,
)


def normalize_shortcut(key: str) -> str:
    """Return lowercase for single-letter shortcuts, leaving special keys untouched."""
    if len(key) == 1 and key.isalpha():
        return key.lower()
    return key


def _flatten_markup(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)):
        parts: list[str] = []
        for item in value:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, (list, tuple)) and len(item) >= 2:
                parts.append(str(item[1]))
        return "".join(parts)
    return ""


def widget_search_text(widget: urwid.Widget | None) -> str:
    """Collect plain text from a widget tree for incremental filtering."""
    if widget is None:
        return ""
    parts: list[str] = []
    seen: set[int] = set()

    def walk(node: Any) -> None:
        if node is None:
            return
        identity = id(node)
        if identity in seen:
            return
        seen.add(identity)
        text = getattr(node, "text", None)
        if text is not None:
            parts.append(_flatten_markup(text))
        if isinstance(node, urwid.Text):
            return
        for attr in ("original_widget", "_w"):
            child = getattr(node, attr, None)
            if child is not None and child is not node:
                walk(child)
        if isinstance(node, urwid.Columns):
            for child, _ in node.contents:
                walk(child)
        pile = getattr(node, "pile", None)
        if isinstance(pile, urwid.Pile):
            for child, _ in pile.contents:
                walk(child)

    walk(widget)
    return " ".join(part for part in parts if part)


class FilterBar(urwid.WidgetWrap):
    """Incremental list filter bar triggered by the ``/`` key."""

    def __init__(
        self,
        *,
        on_change: Any,
        on_submit: Any,
        on_cancel: Any,
    ) -> None:
        self._on_change = on_change
        self._on_submit = on_submit
        self._on_cancel = on_cancel
        self._edit = urwid.Edit(("key", "/ "), "")
        urwid.connect_signal(self._edit, "change", self._handle_change)
        super().__init__(urwid.AttrMap(self._edit, "body"))

    def _handle_change(self, _edit: urwid.Edit, text: str) -> None:
        self._on_change(text)

    def keypress(self, size: tuple[int, int], key: str) -> str | None:
        if key == "esc":
            self._on_cancel()
            return None
        if key == "enter":
            self._on_submit(self._edit.edit_text)
            return None
        return super().keypress(size, key)

    def activate(self, text: str = "") -> None:
        self._edit.set_edit_text(text)
        self._edit.set_edit_pos(len(text))

    def deactivate(self) -> None:
        self._edit.set_edit_text("")


def format_bytes(num_bytes: int | None, *, unit_system: str = "binary") -> str:
    """Format byte counts into binary (IEC) or decimal (SI) units."""
    if num_bytes is None:
        return "N/A"
    value = float(max(0, num_bytes))
    decimal = unit_system == "decimal"
    step = 1000.0 if decimal else 1024.0
    units = (
        ("B", "KB", "MB", "GB", "TB", "PB")
        if decimal
        else ("B", "KiB", "MiB", "GiB", "TiB", "PiB")
    )
    for unit in units:
        if value < step or unit == units[-1]:
            if unit == "B":
                return f"{int(value)} B"
            return f"{value:.1f} {unit}"
        value /= step
    return f"{num_bytes} B"


def format_temp(celsius: float | None, *, temp_unit: str = "celsius") -> str:
    """Format a Celsius reading using the configured temperature unit."""
    if celsius is None:
        return "N/A"
    if temp_unit == "fahrenheit":
        return f"{celsius * 9.0 / 5.0 + 32.0:.0f}°F"
    return f"{celsius:.0f}°C"



def format_uptime(seconds: int) -> str:
    """Format uptime seconds into compact human-readable duration."""
    secs = max(0, int(seconds))
    days, rem = divmod(secs, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    parts: list[str] = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0 or days > 0:
        parts.append(f"{hours}h")
    parts.append(f"{minutes}m")
    if days == 0 and hours == 0:
        parts.append(f"{secs}s")
    return " ".join(parts)


class Card(urwid.WidgetWrap):
    """Framed section container using urwid.LineBox with themed title and border."""

    def __init__(self, title: str, widgets: list[urwid.Widget]) -> None:
        self.title = title
        self.widgets = list(widgets)
        self.pile = urwid.Pile(self.widgets if self.widgets else [urwid.Text("")])
        padded = urwid.Padding(self.pile, left=1, right=1)
        box = urwid.LineBox(
            urwid.AttrMap(padded, "body"),
            title=f" {title} ",
            title_align="left",
            title_attr="card_title",
        )
        super().__init__(urwid.AttrMap(box, "card_border"))

    def filtered(self, query: str) -> "Card | None":
        """Return a card containing only rows matching *query*, or None."""
        if not query:
            return Card(self.title, self.widgets)
        needle = query.lower()
        kept: list[urwid.Widget] = []
        matched = False
        for widget in self.widgets:
            if isinstance(widget, SelectableRow):
                if needle in widget_search_text(widget).lower():
                    kept.append(widget)
                    matched = True
                continue
            if isinstance(widget, (urwid.Columns, urwid.Divider)):
                kept.append(widget)
                continue
            if needle in widget_search_text(widget).lower():
                kept.append(widget)
                matched = True
        if not matched:
            return None
        return Card(self.title, kept)


class KeyValueRow(urwid.WidgetWrap):
    """Aligned key-value display row."""

    def __init__(
        self,
        label: str,
        value: str,
        *,
        label_width: int = 16,
        value_attr: str = "value",
    ) -> None:
        cols = urwid.Columns(
            [
                ("fixed", label_width, urwid.Text(("key", label))),
                ("weight", 1, urwid.Text((value_attr, value))),
            ],
            dividechars=1,
        )
        super().__init__(cols)


class UsageBar(urwid.WidgetWrap):
    """Color-coded urwid.ProgressBar wrapper for disk, CPU, memory, and VRAM."""

    def __init__(
        self,
        percent: float | None,
        *,
        width: int | None = None,
        warn: float = 75.0,
        crit: float = 90.0,
    ) -> None:
        pct = max(0.0, min(100.0, float(percent))) if percent is not None else 0.0
        if pct >= crit:
            complete_attr = BAR_CRIT_ATTR
        elif pct >= warn:
            complete_attr = BAR_WARN_ATTR
        else:
            complete_attr = BAR_COMPLETE_ATTR

        bar = urwid.ProgressBar(
            normal=BAR_EMPTY_ATTR,
            complete=complete_attr,
            current=int(round(pct)),
            done=100,
        )
        widget: urwid.Widget = bar
        if width is not None:
            widget = urwid.Padding(widget, width=width)
        super().__init__(widget)


class SelectableRow(urwid.WidgetWrap):
    """Focusable row widget carrying typed item payload and contextual footer hint key."""

    def __init__(
        self,
        inner: urwid.Widget,
        *,
        payload: Any = None,
        hint_kind: str = "none",
        normal_attr: str = "row_normal",
        focus_attr: str = "row_focus",
    ) -> None:
        self.payload = payload
        self.hint_kind = hint_kind
        super().__init__(urwid.AttrMap(inner, normal_attr, build_focus_map(focus_attr)))

    def selectable(self) -> bool:
        return True

    def get_cursor_coords(self, size: tuple[int, ...] | tuple[()]) -> tuple[int, int]:
        return (0, 0)

    def render(self, size: tuple[int, ...] | tuple[()], focus: bool = False) -> urwid.Canvas:
        canvas = super().render(size, focus=focus)
        if focus:
            canvas = urwid.CompositeCanvas(canvas)
            canvas.cursor = (0, 0)
        return canvas

    def keypress(self, size: tuple[int, ...] | tuple[()], key: str) -> str | None:
        return key


class VimListBox(urwid.ListBox):
    """ListBox supporting j/k movement plus page scrolling inside tall cards."""

    def keypress(self, size: tuple[int, int], key: str) -> str | None:
        if key == "g":
            if len(self.body):
                self.set_focus(0)
            return None
        if key == "G":
            if len(self.body):
                self.set_focus(len(self.body) - 1)
            return None

        key = normalize_shortcut(key)

        if key == "j":
            key = "down"
        elif key == "k":
            key = "up"

        if key in ("page down", "page up"):
            step_key = "down" if key == "page down" else "up"
            rows = size[1] if len(size) > 1 else 10
            for _ in range(max(1, rows - 2)):
                if super().keypress(size, step_key) == step_key:
                    break
            return None

        return super().keypress(size, key)
