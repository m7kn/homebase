"""Overlay modal dialogs: Context Action Menu, Help & Diagnostics, and Systemd Unit Viewer."""

from collections.abc import Callable

import urwid

from homebase.strings import Strings
from homebase.ui.theme import build_focus_map
from homebase.ui.widgets import SelectableRow, VimListBox, normalize_shortcut


class _ModalActionItem(urwid.WidgetWrap):
    """Selectable entry inside the F10 Action Menu."""

    def __init__(self, label: str, shortcut: str, callback: Callable[[], None]) -> None:
        self.callback = callback
        cols = urwid.Columns(
            [
                ("weight", 1, urwid.Text(f" {label}", wrap="clip")),
                ("fixed", 10, urwid.Text(("modal_key", f"[{shortcut}] ") if shortcut else "", align="right")),
            ],
            dividechars=1,
        )
        super().__init__(urwid.AttrMap(cols, "modal_item", build_focus_map("modal_focus")))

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
        width: int,
        desired_rows: int,
        on_close: Callable[[], None],
        close_keys: tuple[str, ...] = ("esc",),
        activate_keys: tuple[str, ...] = ("enter",),
        on_activate: Callable[[urwid.Widget | None], None] | None = None,
        on_category: Callable[[int], None] | None = None,
    ) -> None:
        self._on_close = on_close
        self._close_keys = frozenset(close_keys)
        self._activate_keys = frozenset(
            normalize_shortcut(key) for key in activate_keys
        )
        self._on_activate = on_activate
        self._on_category = on_category
        self._body = body
        self.width = width
        self.desired_rows = desired_rows

        footer = urwid.Text(("modal_muted", f" {close_hint}"), align="right")
        pile = urwid.Pile(
            [
                ("weight", 1, body),
                ("pack", urwid.Divider("─")),
                ("pack", footer),
            ]
        )
        padded = urwid.Padding(pile, left=1, right=1)
        box = urwid.LineBox(
            urwid.AttrMap(padded, "modal_bg"),
            title=f" {title} ",
            title_align="left",
            title_attr="modal_header",
        )
        super().__init__(urwid.AttrMap(urwid.AttrMap(box, "modal_border"), "body"))

    def keypress(self, size: tuple[int, int], key: str) -> str | None:
        if key == "window resize":
            return key
        if key in self._close_keys or normalize_shortcut(key) in self._close_keys:
            self._on_close()
            return None
        if self._on_category is not None:
            category_key = "10" if key == "0" else key
            if category_key in {str(i) for i in range(1, 11)}:
                self._on_close()
                self._on_category(int(category_key))
                return None
        if (
            normalize_shortcut(key) in self._activate_keys
            and self._on_activate is not None
        ):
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
    allow_power_off: bool = True,
    on_select_category: Callable[[int], None],
    on_toggle_hidden: Callable[[], None],
    on_refresh: Callable[[], None],
    on_open_help: Callable[[], None],
    on_export: Callable[[], None],
    on_quit: Callable[[], None],
    on_close: Callable[[], None],
    on_theme: Callable[[], None] | None = None,
) -> ModalDialog:
    """Build the context-sensitive Action Menu modal (F10 / Space / :)."""
    items: list[urwid.Widget] = []

    if context_actions:
        for label, shortcut, cb in context_actions:
            if not allow_power_off and shortcut == "P":
                continue
            items.append(_ModalActionItem(label, shortcut, cb))
        items.append(urwid.Divider("─"))

    sb = strings.sidebar
    cat_entries = [
        (1, sb.overview),
        (2, sb.compute),
        (3, sb.storage),
        (4, sb.network),
        (5, sb.devices),
        (6, sb.services),
        (7, sb.environment),
        (8, sb.places),
        (9, sb.config),
        (10, sb.settings),
    ]
    for cid, label in cat_entries:
        items.append(
            _ModalActionItem(label, str(cid), lambda c=cid: on_select_category(c))
        )

    items.append(urwid.Divider("─"))
    items.append(_ModalActionItem(strings.modals.act_toggle_hidden, ".", on_toggle_hidden))
    items.append(_ModalActionItem(strings.modals.act_refresh, "r", on_refresh))
    if on_theme is not None:
        items.append(_ModalActionItem(strings.modals.act_theme, "t", on_theme))
    items.append(_ModalActionItem(strings.modals.act_export_report, "e", on_export))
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
        width=56,
        desired_rows=len(items) + 6,
        on_close=on_close,
        close_keys=("esc", "f10", " ", ":"),
        on_activate=_activate,
        on_category=on_select_category,
    )


def build_theme_picker_modal(
    strings: Strings,
    presets: tuple[str, ...] | list[str],
    current: str,
    *,
    on_preview: Callable[[str], None],
    on_commit: Callable[[str], None],
) -> ModalDialog:
    """Build the live-preview theme picker modal from ``presets``."""
    labels = dict(strings.modals.theme_presets)
    items: list[urwid.Widget] = [
        SelectableRow(
            urwid.Text(f" {labels.get(preset, preset.capitalize())}"),
            payload=preset,
            normal_attr="modal_item",
            focus_attr="modal_focus",
        )
        for preset in presets
    ]
    walker = urwid.SimpleFocusListWalker(items)

    for index, item in enumerate(items):
        if getattr(item, "payload", None) == current:
            walker.set_focus(index)
            break

    def focused_preset() -> str:
        focused, _ = walker.get_focus()
        preset = getattr(focused, "payload", None)
        return preset if isinstance(preset, str) else current

    def preview() -> None:
        on_preview(focused_preset())

    def commit() -> None:
        on_commit(focused_preset())

    urwid.connect_signal(walker, "modified", preview)
    listbox = VimListBox(walker)
    return ModalDialog(
        strings.modals.theme_title,
        listbox,
        strings.modals.theme_hint,
        width=52,
        desired_rows=len(items) + 6,
        on_close=commit,
        close_keys=("esc", "enter", "q"),
    )


def build_help_modal(
    strings: Strings,
    diagnostics: dict[str, str],
    *,
    on_close: Callable[[], None],
    on_category: Callable[[int], None] | None = None,
) -> ModalDialog:
    """Build the scrollable Keyboard Shortcuts & Diagnostics Help modal (? / F1)."""
    rows: list[urwid.Widget] = [
        urwid.Text(("modal_header", strings.common.help_shortcuts_title)),
        urwid.Divider(" "),
    ]

    for key_label, desc in strings.common.help_shortcuts:
        row = urwid.Columns(
            [
                ("fixed", 20, urwid.Text(("modal_key", key_label))),
                ("weight", 1, urwid.Text(("modal_desc", desc))),
            ],
            dividechars=1,
        )
        rows.append(
            SelectableRow(row, normal_attr="modal_item", focus_attr="modal_focus")
        )

    rows.extend(
        [
            urwid.Divider(" "),
            urwid.Text(("modal_header", strings.common.help_diagnostics_title)),
            urwid.Divider(" "),
        ]
    )

    for tool_name, status in diagnostics.items():
        attr = "modal_ok" if status not in ("missing", "none") else "modal_warn"
        row = urwid.Columns(
            [
                ("fixed", 20, urwid.Text(("modal_key", tool_name))),
                ("weight", 1, urwid.Text((attr, status))),
            ],
            dividechars=1,
        )
        rows.append(
            SelectableRow(row, normal_attr="modal_item", focus_attr="modal_focus")
        )

    listbox = VimListBox(urwid.SimpleFocusListWalker(rows))
    return ModalDialog(
        strings.modals.help_title,
        listbox,
        strings.modals.close_hint,
        width=74,
        desired_rows=len(rows) + 4,
        on_close=on_close,
        close_keys=("esc", "?", "f1", "q"),
        on_category=on_category,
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
        SelectableRow(
            urwid.Text(line),
            normal_attr="modal_item",
            focus_attr="modal_focus",
        )
        for line in lines
    ]
    listbox = VimListBox(urwid.SimpleFocusListWalker(rows))
    return ModalDialog(
        strings.modals.unit_status_title.format(unit=unit_name),
        listbox,
        strings.modals.close_hint,
        width=74,
        desired_rows=len(rows) + 4,
        on_close=on_close,
        close_keys=("esc", "enter", "q"),
    )


def build_text_modal(
    strings: Strings,
    title: str,
    text: str,
    *,
    on_close: Callable[[], None],
) -> ModalDialog:
    """Build a generic scrollable text viewer modal."""
    lines = text.splitlines() or [strings.common.no_data]
    rows: list[urwid.Widget] = [
        SelectableRow(
            urwid.Text(line),
            normal_attr="modal_item",
            focus_attr="modal_focus",
        )
        for line in lines
    ]
    listbox = VimListBox(urwid.SimpleFocusListWalker(rows))
    return ModalDialog(
        title,
        listbox,
        strings.modals.close_hint,
        width=84,
        desired_rows=min(len(rows) + 4, 30),
        on_close=on_close,
        close_keys=("esc", "enter", "q"),
    )


class _ConfirmItem(urwid.WidgetWrap):
    """Selectable Yes/No entry inside the confirmation modal."""

    def __init__(self, label: str, callback: Callable[[], None]) -> None:
        self.callback = callback
        super().__init__(
            urwid.AttrMap(
                urwid.Text(f" {label}"),
                "modal_item",
                build_focus_map("modal_focus"),
            )
        )

    def selectable(self) -> bool:
        return True

    def keypress(self, size: tuple[int, ...] | tuple[()], key: str) -> str | None:
        return key


def build_confirm_modal(
    strings: Strings,
    question: str,
    *,
    on_confirm: Callable[[], None],
    on_close: Callable[[], None],
) -> ModalDialog:
    """Build a Yes/No confirmation modal for destructive storage actions."""
    items: list[urwid.Widget] = [
        urwid.AttrMap(urwid.Text(("modal_desc", question), wrap="clip"), "modal_bg"),
        urwid.Divider(" "),
        _ConfirmItem(strings.modals.confirm_yes, on_confirm),
        _ConfirmItem(strings.modals.confirm_no, on_close),
    ]
    walker = urwid.SimpleFocusListWalker(items)
    walker.set_focus(2)
    listbox = VimListBox(walker)

    def _activate(focused: urwid.Widget | None) -> None:
        if isinstance(focused, _ConfirmItem):
            focused.callback()

    return ModalDialog(
        strings.modals.confirm_title,
        listbox,
        strings.modals.close_hint,
        width=54,
        desired_rows=len(items) + 6,
        on_close=on_close,
        close_keys=("esc", "n", "q"),
        on_activate=_activate,
    )


class _ContentSizedOverlay(urwid.Overlay):
    """Center a modal and clamp its size to the available terminal space."""

    def __init__(self, dialog: ModalDialog, background: urwid.Widget) -> None:
        self._dialog = dialog
        super().__init__(
            dialog,
            background,
            align="center",
            width=dialog.width,
            valign="middle",
            height=dialog.desired_rows,
        )

    def render(self, size: tuple[int, int], focus: bool = False) -> urwid.Canvas:
        if len(size) == 2:
            term_cols, term_rows = size
            width = max(1, min(self._dialog.width, term_cols - 4))
            height = max(1, min(self._dialog.desired_rows, term_rows - 4))
            if (width, height) != (self.width_amount, self.height_amount):
                self.set_overlay_parameters("center", width, "middle", height)
        return super().render(size, focus)


def wrap_modal_overlay(dialog: ModalDialog, background: urwid.Widget) -> urwid.Overlay:
    """Center a ModalDialog as an urwid.Overlay over the main screen."""
    return _ContentSizedOverlay(dialog, background)
