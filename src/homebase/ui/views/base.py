"""Shared base view and block-device action helpers for homebase views."""

from collections.abc import Callable
from typing import Protocol

import urwid

from homebase.core import storage
from homebase.models import BlockDevice
from homebase.strings import Strings
from homebase.ui.widgets import Card, SelectableRow, VimListBox


class ViewCallbacks(Protocol):
    """Callbacks provided by the main App controller to views."""

    def show_status(self, message: str, *, is_error: bool = False) -> None: ...
    def copy_text(self, value: str) -> None: ...
    def open_path(self, path: str) -> None: ...
    def open_shell(self, path: str) -> None: ...
    def refresh_active(self, *, force_static: bool = False) -> None: ...
    def open_unit_modal(self, unit_name: str) -> None: ...
    def on_view_focus_changed(self) -> None: ...


class BaseView(urwid.WidgetWrap):
    """Scrollable ListBox-based view with focus preservation and hint reporting."""

    def __init__(self, strings: Strings, callbacks: ViewCallbacks) -> None:
        self._strings = strings
        self._callbacks = callbacks
        self._walker = urwid.SimpleFocusListWalker([])
        self._listbox = VimListBox(self._walker)
        self._suppress_focus_signal = False
        urwid.connect_signal(self._walker, "modified", self._on_walker_modified)
        super().__init__(urwid.Padding(self._listbox, left=1, right=1))

    def _on_walker_modified(self) -> None:
        if not self._suppress_focus_signal:
            self._callbacks.on_view_focus_changed()

    def _replace_items(self, items: list[urwid.Widget]) -> None:
        """Replace list contents while preserving outer and inner card focus position."""
        prev_focus = self._walker.focus
        prev_widget, _ = self._walker.get_focus()
        prev_inner_focus = prev_widget.pile.focus_position if isinstance(prev_widget, Card) else None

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
        finally:
            self._suppress_focus_signal = False
        self._callbacks.on_view_focus_changed()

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


def handle_block_device_key(
    dev: BlockDevice,
    key: str,
    callbacks: ViewCallbacks,
    strings: Strings,
) -> bool:
    """Execute standard mount/unmount/power-off/open/shell/copy actions on a BlockDevice."""
    if key == "m":
        if dev.mountpoint is not None:
            return False
        res = storage.mount_device(dev.kname)
        if res.success:
            callbacks.show_status(strings.status.mount_success.format(target=res.message))
        else:
            callbacks.show_status(
                strings.status.action_failed.format(action=strings.modals.act_mount, reason=res.message),
                is_error=True,
            )
        callbacks.refresh_active(force_static=False)
        return True

    if key == "u":
        if dev.mountpoint is None:
            return False
        res = storage.unmount_device(dev.kname)
        if res.success:
            callbacks.show_status(strings.status.unmount_success.format(target=dev.mountpoint))
        else:
            callbacks.show_status(
                strings.status.action_failed.format(action=strings.modals.act_unmount, reason=res.message),
                is_error=True,
            )
        callbacks.refresh_active(force_static=False)
        return True

    if key == "P":
        disk = dev.pkname or dev.kname
        res = storage.power_off_device(disk)
        if res.success:
            callbacks.show_status(strings.status.power_off_success.format(device=f"/dev/{disk}"))
        else:
            callbacks.show_status(
                strings.status.action_failed.format(action=strings.modals.act_power_off, reason=res.message),
                is_error=True,
            )
        callbacks.refresh_active(force_static=False)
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
            res = storage.mount_device(dev.kname)
            if res.success:
                callbacks.show_status(strings.status.mount_success.format(target=res.message))
                callbacks.open_path(res.message)
            else:
                callbacks.show_status(
                    strings.status.action_failed.format(action=strings.modals.act_mount, reason=res.message),
                    is_error=True,
                )
            callbacks.refresh_active(force_static=False)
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
