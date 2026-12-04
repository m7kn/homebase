"""Shared base view and block-device action helpers for homebase views."""

from collections.abc import Callable
from typing import Any, Protocol

import urwid

from homebase.config import AppConfig
from homebase.core import storage
from homebase.models import ActionResult, BlockDevice
from homebase.strings import Strings
from homebase.ui.widgets import (
    Card,
    FilterBar,
    SelectableRow,
    VimListBox,
    normalize_shortcut,
    widget_search_text,
)


class ViewCallbacks(Protocol):
    """Callbacks provided by the main App controller to views."""

    def show_status(self, message: str, *, is_error: bool = False) -> None: ...
    def redraw(self) -> None: ...
    def copy_text(self, value: str) -> None: ...
    def open_path(self, path: str) -> None: ...
    def open_shell(self, path: str) -> None: ...
    def refresh_active(self, *, force_static: bool = False) -> None: ...
    def open_unit_modal(self, unit_name: str, scope: str = "system") -> None: ...
    def open_text_modal(self, title: str, text: str) -> None: ...
    def run_background(self, work: Callable[[], Any], on_complete: Callable[[Any], None], *, message: str) -> None: ...
    def on_view_focus_changed(self) -> None: ...
    def perform_storage_action(self, action: str, kname: str) -> ActionResult: ...
    def is_unmount_protected(self, mountpoint: str | None) -> bool: ...
    def request_confirmation(self, question: str, on_confirm: Callable[[], None], *, always: bool = False) -> None: ...
    def edit_file(self, path: str) -> None: ...
    def empty_trash(self) -> None: ...
    def apply_setting(
        self,
        section: str,
        key: str,
        value: Any,
        *,
        display: str | None = None,
    ) -> bool: ...
    def open_config_editor(self) -> None: ...
    def reload_config(self) -> None: ...
    def reset_config_defaults(self) -> None: ...


class BaseView(urwid.WidgetWrap):
    """Scrollable ListBox-based view with focus preservation and hint reporting."""

    def __init__(
        self,
        strings: Strings,
        callbacks: ViewCallbacks,
        config: AppConfig | None = None,
    ) -> None:
        self._strings = strings
        self._callbacks = callbacks
        self._config = config if config is not None else AppConfig()
        self._walker = urwid.SimpleFocusListWalker([])
        self._listbox = VimListBox(self._walker)
        self._suppress_focus_signal = False
        self._filter_query = ""
        self._raw_items: list[urwid.Widget] = []
        self._filter_bar = FilterBar(
            on_change=self._on_filter_change,
            on_submit=self._on_filter_submit,
            on_cancel=self._on_filter_cancel,
        )
        self._filter_placeholder = urwid.WidgetPlaceholder(urwid.Text(""))
        self._body = urwid.Pile(
            [
                ("pack", self._filter_placeholder),
                ("weight", 1, self._listbox),
            ]
        )
        urwid.connect_signal(self._walker, "modified", self._on_walker_modified)
        super().__init__(urwid.Padding(self._body, left=1, right=1))

    def _on_walker_modified(self) -> None:
        if not self._suppress_focus_signal:
            self._callbacks.on_view_focus_changed()

    def set_config(self, config: AppConfig) -> None:
        """Replace the in-memory configuration after a live reload."""
        self._config = config

    def _filtered_items(self) -> list[urwid.Widget]:
        if not self._filter_query:
            return list(self._raw_items)
        needle = self._filter_query.lower()
        result: list[urwid.Widget] = []
        for widget in self._raw_items:
            if isinstance(widget, Card):
                filtered = widget.filtered(self._filter_query)
                if filtered is not None:
                    result.append(filtered)
            elif needle in widget_search_text(widget).lower():
                result.append(widget)
        if not result and self._raw_items:
            result.append(urwid.Text(("muted", self._strings.common.no_data)))
        return result

    def _render_items(self) -> None:
        items = self._filtered_items()
        prev_focus = self._walker.focus
        prev_widget, _ = self._walker.get_focus()
        prev_inner_focus = prev_widget.pile.focus_position if isinstance(prev_widget, Card) else None
        prev_offset_rows = getattr(self._listbox, "offset_rows", 0)
        prev_inset_fraction = getattr(self._listbox, "inset_fraction", (0, 1))

        self._suppress_focus_signal = True
        try:
            self._walker[:] = items
            if items:
                if isinstance(prev_focus, int) and 0 <= prev_focus < len(items):
                    target = prev_focus
                else:
                    target = 0
                    for idx, w in enumerate(items):
                        if w.selectable():
                            target = idx
                            break
                self._walker.set_focus(target)
                new_widget = items[target]
                if isinstance(new_widget, Card) and prev_inner_focus is not None:
                    pile_len = len(new_widget.pile.contents)
                    if 0 <= prev_inner_focus < pile_len and new_widget.pile.contents[prev_inner_focus][0].selectable():
                        new_widget.pile.focus_position = prev_inner_focus
                try:
                    self._listbox.offset_rows = prev_offset_rows
                    self._listbox.inset_fraction = prev_inset_fraction
                except (AttributeError, TypeError, ValueError):
                    pass
        finally:
            self._suppress_focus_signal = False
        self._callbacks.on_view_focus_changed()

    def _replace_items(self, items: list[urwid.Widget]) -> None:
        """Replace list contents while preserving outer and inner card focus position."""
        self._raw_items = list(items)
        self._render_items()

    def _on_filter_change(self, text: str) -> None:
        self._filter_query = text
        self._render_items()

    def _on_filter_submit(self, text: str) -> None:
        self._filter_query = text
        self._render_items()
        self._filter_placeholder.original_widget = urwid.Text("")
        self._body.focus_position = 1
        self._callbacks.on_view_focus_changed()

    def _on_filter_cancel(self) -> None:
        self.deactivate_filter(clear=True)

    def activate_filter(self) -> None:
        """Show the incremental filter bar and focus its edit widget."""
        self._filter_placeholder.original_widget = self._filter_bar
        self._filter_bar.activate(self._filter_query)
        self._body.focus_position = 0
        self._callbacks.on_view_focus_changed()

    def deactivate_filter(self, *, clear: bool = True) -> None:
        """Hide the filter bar and optionally clear the active filter."""
        if clear:
            self._filter_query = ""
        self._filter_bar.deactivate()
        self._filter_placeholder.original_widget = urwid.Text("")
        self._body.focus_position = 1
        self._render_items()
        self._callbacks.on_view_focus_changed()

    @property
    def filter_query(self) -> str:
        return self._filter_query

    @property
    def filter_bar_active(self) -> bool:
        """Whether the incremental filter bar currently owns focus."""
        return self._body.focus_position == 0

    def get_focused_row(self) -> SelectableRow | None:
        """Return currently focused SelectableRow (including inside Cards), or None."""
        cur, _ = self._walker.get_focus()
        while cur is not None:
            if isinstance(cur, SelectableRow):
                return cur
            if isinstance(cur, Card):
                cur = cur.pile.focus
            elif hasattr(cur, "focus") and getattr(cur, "focus") is not None and not isinstance(cur, urwid.ListBox):
                cur = cur.focus
            elif hasattr(cur, "original_widget"):
                cur = cur.original_widget
            elif hasattr(cur, "_w"):
                cur = cur._w
            else:
                break
        return cur if isinstance(cur, SelectableRow) else None

    def keypress(self, size: tuple[int, ...] | tuple[()], key: str) -> str | None:
        unhandled = super().keypress(size, key)
        self._callbacks.on_view_focus_changed()
        return unhandled

    def get_focused_hint_kind(self) -> str:
        """Return contextual footer hint key for the currently focused row."""
        row = self.get_focused_row()
        return row.hint_kind if row is not None else "none"

    def refresh(self, *, force_static: bool = False, show_system_mounts: bool = False) -> None:
        """Reload data from core and rebuild view widgets."""

    def handle_key(self, key: str) -> bool:
        """Handle item-level action key; return True if consumed."""
        return False

    def get_context_actions(self) -> list[tuple[str, str, Callable[[], None]]]:
        """Return context menu actions as (label, shortcut, callback) tuples."""
        return []


def _run_power_off(disk: str, dev: BlockDevice, callbacks: ViewCallbacks, strings: Strings) -> None:
    res = storage.power_off_device(
        disk,
        hotplug=dev.hotplug,
        removable=dev.removable,
    )
    if res.success:
        callbacks.show_status(strings.status.power_off_success.format(device=f"/dev/{disk}"))
    else:
        callbacks.show_status(
            strings.status.action_failed.format(action=strings.modals.act_power_off, reason=res.message),
            is_error=True,
        )
    callbacks.refresh_active(force_static=False)


def handle_block_device_key(
    dev: BlockDevice,
    key: str,
    callbacks: ViewCallbacks,
    strings: Strings,
) -> bool:
    """Execute standard mount/unmount/power-off/open/shell/copy actions on a BlockDevice."""
    key = normalize_shortcut(key)

    if key == "m":
        if dev.mountpoint is not None:
            return False
        callbacks.perform_storage_action("mount", dev.kname)
        return True

    if key == "u":
        if dev.mountpoint is None:
            return False
        if callbacks.is_unmount_protected(dev.mountpoint):
            callbacks.show_status(
                strings.status.unmount_protected.format(target=dev.mountpoint),
                is_error=True,
            )
            return True
        callbacks.request_confirmation(
            strings.modals.confirm_unmount.format(target=dev.mountpoint),
            lambda: callbacks.perform_storage_action("unmount", dev.kname),
        )
        return True

    if key == "p":
        if not storage.can_power_off(dev):
            return True
        disk = dev.pkname or dev.kname
        callbacks.request_confirmation(
            strings.modals.confirm_power_off.format(target=f"/dev/{disk}"),
            lambda: _run_power_off(disk, dev, callbacks, strings),
        )
        return True

    if key == "c":
        target = dev.uuid or f"/dev/{dev.kname}"
        callbacks.copy_text(target)
        return True

    if key in ("o", "enter"):
        if dev.mountpoint:
            callbacks.open_path(dev.mountpoint)
            return True
        if dev.dev_type in ("part", "crypt", "lvm"):
            res = callbacks.perform_storage_action("mount", dev.kname)
            if res.success:
                callbacks.open_path(res.message)
            return True
        return False

    if key == "s":
        if dev.mountpoint:
            callbacks.open_shell(dev.mountpoint)
            return True
        return False

    return False


def get_block_device_actions(
    dev: BlockDevice,
    callbacks: ViewCallbacks,
    strings: Strings,
) -> list[tuple[str, str, Callable[[], None]]]:
    """Build F10 context menu action entries for a focused BlockDevice."""
    actions_list: list[tuple[str, str, Callable[[], None]]] = []
    if dev.mountpoint is None and dev.dev_type in ("part", "crypt", "lvm"):
        actions_list.append(
            (strings.modals.act_mount, "m", lambda: handle_block_device_key(dev, "m", callbacks, strings))
        )
    if dev.mountpoint is not None:
        if not callbacks.is_unmount_protected(dev.mountpoint):
            actions_list.append(
                (strings.modals.act_unmount, "u", lambda: handle_block_device_key(dev, "u", callbacks, strings))
            )
        actions_list.append(
            (strings.modals.act_open_fm, "o", lambda: handle_block_device_key(dev, "o", callbacks, strings))
        )
        actions_list.append(
            (strings.modals.act_open_shell, "s", lambda: handle_block_device_key(dev, "s", callbacks, strings))
        )
    elif dev.dev_type in ("part", "crypt", "lvm"):
        actions_list.append(
            (strings.modals.act_open_fm, "o", lambda: handle_block_device_key(dev, "o", callbacks, strings))
        )
    actions_list.append(
        (strings.modals.act_power_off, "P", lambda: handle_block_device_key(dev, "P", callbacks, strings))
    )
    actions_list.append(
        (strings.modals.act_copy_uuid, "c", lambda: handle_block_device_key(dev, "c", callbacks, strings))
    )
    return actions_list
