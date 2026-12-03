"""Overlay modal dialogs: Context Action Menu, Help & Diagnostics, and Systemd Unit Viewer."""

from collections.abc import Callable

import urwid

from homebase.strings import Strings
from homebase.ui.widgets import SelectableRow, VimListBox


class _ModalActionItem(urwid.WidgetWrap):
    """Selectable entry inside the F10 Action Menu."""

    def __init__(self, label: str, shortcut: str, callback: Callable[[], None]) -> None:
        self.callback = callback
        cols = urwid.Columns(
            [
                ("weight", 1, urwid.Text(f" {label}", wrap="clip")),
                ("fixed", 10, urwid.Text(("footer_key", f"[{shortcut}] ") if shortcut else "", align="right")),
            ],
            dividechars=1,
        )
        super().__init__(urwid.AttrMap(cols, "modal_item", "modal_focus"))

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


class ModalDialog(urwid.WidgetWrap):
    """Modal container wrapping a LineBox inside an urwid.Overlay."""

    def __init__(
        self,
        title: str,
        body: urwid.Widget,
        close_hint: str,
        *,
        on_close: Callable[[], None],
        close_keys: tuple[str, ...] = ("esc",),
        on_activate: Callable[[urwid.Widget | None], None] | None = None,
    ) -> None:
        self._on_close = on_close
        self._close_keys = frozenset(close_keys)
        self._on_activate = on_activate
        self._body = body

        footer = urwid.Text(("muted", f" {close_hint}"), align="right")
        pile = urwid.Pile(
            [
                ("weight", 1, body),
                ("pack", urwid.Divider("─")),
                ("pack", footer),
            ]
        )
        box = urwid.LineBox(
            urwid.Padding(pile, left=1, right=1),
            title=f" {title} ",
            title_align="left",
            title_attr="card_title",
        )
        super().__init__(urwid.AttrMap(box, "modal_bg"))

    def keypress(self, size: tuple[int, int], key: str) -> str | None:
        if key == "window resize":
            return key
        if key in self._close_keys:
            self._on_close()
            return None
        if key == "enter" and self._on_activate is not None:
            focused = None
            if isinstance(self._body, urwid.ListBox):
                focused, _ = self._body.body.get_focus()
            self._on_activate(focused)
            return None

        super().keypress(size, key)
        # Swallow remaining keys so background views do not react while modal is open
        return None


def build_action_menu_modal(
    strings: Strings,
    *,
    context_actions: list[tuple[str, str, Callable[[], None]]],
    on_select_category: Callable[[int], None],
    on_toggle_hidden: Callable[[], None],
    on_refresh: Callable[[], None],
    on_open_help: Callable[[], None],
    on_quit: Callable[[], None],
    on_close: Callable[[], None],
) -> ModalDialog:
    """Build the context-sensitive Action Menu modal (F10 / Space / :)."""
    items: list[urwid.Widget] = []

    if context_actions:
        for label, shortcut, cb in context_actions:
            items.append(_ModalActionItem(label, shortcut, cb))
        items.append(urwid.Divider("─"))

    sb = strings.sidebar
    cat_entries = [
        (1, sb.overview),
        (2, sb.storage),
        (3, sb.hardware),
        (4, sb.network),
        (5, sb.system),
        (6, sb.places),
    ]
    for cid, label in cat_entries:
        items.append(
            _ModalActionItem(label, str(cid), lambda c=cid: on_select_category(c))
        )

    items.append(urwid.Divider("─"))
    items.append(_ModalActionItem(strings.modals.act_toggle_hidden, ".", on_toggle_hidden))
    items.append(_ModalActionItem(strings.modals.act_refresh, "r", on_refresh))
    items.append(_ModalActionItem(strings.modals.help_title, "?", on_open_help))
    items.append(_ModalActionItem(strings.modals.act_quit, "q", on_quit))

    walker = urwid.SimpleFocusListWalker(items)
    listbox = VimListBox(walker)

    def _activate(focused: urwid.Widget | None) -> None:
        if isinstance(focused, _ModalActionItem):
            on_close()
            focused.callback()

    return ModalDialog(
        strings.modals.action_menu_title,
        listbox,
        strings.modals.close_hint,
        on_close=on_close,
        close_keys=("esc", "f10", " ", ":"),
        on_activate=_activate,
    )


def build_help_modal(
    strings: Strings,
    diagnostics: dict[str, str],
    *,
    on_close: Callable[[], None],
) -> ModalDialog:
    """Build the scrollable Keyboard Shortcuts & Diagnostics Help modal (? / F1)."""
    rows: list[urwid.Widget] = [
        urwid.Text(("header", strings.common.help_shortcuts_title)),
        urwid.Divider(" "),
    ]

    for key_label, desc in strings.common.help_shortcuts:
        row = urwid.Columns(
            [
                ("fixed", 20, urwid.Text(("footer_key", key_label))),
                ("weight", 1, urwid.Text(("modal_item", desc))),
            ],
            dividechars=1,
        )
        rows.append(SelectableRow(row))

    rows.extend(
        [
            urwid.Divider(" "),
            urwid.Text(("header", strings.common.help_diagnostics_title)),
            urwid.Divider(" "),
        ]
    )

    for tool_name, status in diagnostics.items():
        attr = "ok" if status not in ("missing", "none") else "warn"
        row = urwid.Columns(
            [
                ("fixed", 20, urwid.Text(("key", tool_name))),
                ("weight", 1, urwid.Text((attr, status))),
            ],
            dividechars=1,
        )
        rows.append(SelectableRow(row))

    listbox = VimListBox(urwid.SimpleFocusListWalker(rows))
    return ModalDialog(
        strings.modals.help_title,
        listbox,
        strings.modals.close_hint,
        on_close=on_close,
        close_keys=("esc", "?", "f1", "q"),
    )


def build_unit_status_modal(
    strings: Strings,
    unit_name: str,
    status_output: str,
    *,
    on_close: Callable[[], None],
) -> ModalDialog:
    """Build the systemd unit status and journal output modal."""
    lines = status_output.splitlines() or [strings.common.no_data]
    rows: list[urwid.Widget] = [
        SelectableRow(urwid.Text(("modal_item", line))) for line in lines
    ]
    listbox = VimListBox(urwid.SimpleFocusListWalker(rows))
    return ModalDialog(
        strings.modals.unit_status_title.format(unit=unit_name),
        listbox,
        strings.modals.close_hint,
        on_close=on_close,
        close_keys=("esc", "enter", "q"),
    )


def wrap_modal_overlay(dialog: ModalDialog, background: urwid.Widget) -> urwid.Overlay:
    """Center a ModalDialog as an urwid.Overlay over the main screen."""
    return urwid.Overlay(
        dialog,
        background,
        align="center",
        width=("relative", 72),
        valign="middle",
        height=("relative", 78),
        min_width=52,
        min_height=16,
    )
