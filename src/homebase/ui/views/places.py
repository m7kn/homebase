"""Places view (category 8): Quick access XDG directories, system paths, and bookmarks."""

from collections.abc import Callable
from pathlib import Path

import urwid

from homebase.config import AppConfig, PlacesConfig
from homebase.core import places
from homebase.models import PlaceItem
from homebase.strings import Strings
from homebase.ui.views.base import BaseView, ViewCallbacks
from homebase.ui.widgets import Card, SelectableRow, format_bytes, normalize_shortcut


class PlacesView(BaseView):
    """Quick-access directories and custom bookmark launcher."""

    def __init__(
        self,
        strings: Strings,
        callbacks: ViewCallbacks,
        config: AppConfig | None = None,
        places_config: PlacesConfig | None = None,
    ) -> None:
        super().__init__(strings, callbacks, config)
        self._places_config = places_config if places_config is not None else self._config.places
        self._items: tuple[PlaceItem, ...] = ()
        self._dir_sizes: dict[str, int] = {}

    def _fmt(self, value: int | None) -> str:
        return format_bytes(value, unit_system=self._config.compute.unit_system)

    def set_config(self, config: AppConfig) -> None:
        super().set_config(config)
        self._places_config = config.places

    def refresh(self, *, force_static: bool = False, show_system_mounts: bool = False) -> None:
        self._items = places.get_places(self._places_config)
        self._rebuild()

    def _rebuild(self) -> None:
        s = self._strings
        widgets: list[urwid.Widget] = [
            urwid.Columns(
                [
                    ("weight", 1, urwid.Text(("header", s.places.col_name), wrap="clip")),
                    ("weight", 2, urwid.Text(("header", s.places.col_path), wrap="clip")),
                    ("fixed", 14, urwid.Text(("header", s.places.col_size), align="right", wrap="clip")),
                    ("fixed", 16, urwid.Text(("header", s.places.col_free), align="right", wrap="clip")),
                ],
                dividechars=1,
            )
        ]

        if not self._items:
            widgets.append(urwid.Text(("muted", s.common.no_data)))
        else:
            for item in self._items:
                if item.exists:
                    free_str = (
                        f"{self._fmt(item.avail_bytes)} {s.common.free_label}"
                        if item.avail_bytes is not None
                        else "—"
                    )
                    free_attr = "ok"
                    path_attr = "value"
                else:
                    free_str = s.places.missing_dir
                    free_attr = "muted"
                    path_attr = "muted"

                size_bytes = (
                    item.trash_bytes
                    if item.is_trash and item.exists and item.trash_bytes is not None
                    else self._dir_sizes.get(item.path)
                )
                size_str = (
                    self._fmt(size_bytes)
                    if size_bytes is not None
                    else s.places.size_not_calculated
                )
                if item.is_trash and item.exists and item.trash_items is not None:
                    free_str = s.places.trash_items.format(count=item.trash_items)
                    free_attr = "ok" if item.trash_items else "muted"
                row = urwid.Columns(
                    [
                        ("weight", 1, urwid.Text(("key", item.name), wrap="clip")),
                        ("weight", 2, urwid.Text((path_attr, item.path), wrap="clip")),
                        ("fixed", 14, urwid.Text((path_attr, size_str), align="right", wrap="clip")),
                        ("fixed", 16, urwid.Text((free_attr, free_str), align="right", wrap="clip")),
                    ],
                    dividechars=1,
                )
                widgets.append(
                    SelectableRow(
                        row,
                        payload=item,
                        hint_kind="trash" if item.is_trash else "place",
                    )
                )

        self._replace_items([Card(s.places.places_card_title, widgets)])

    def _calculate_size(self, item: PlaceItem) -> None:
        s = self._strings
        if not item.exists:
            self._callbacks.show_status(
                s.status.action_failed.format(
                    action=s.places.col_size,
                    reason=s.status.missing_directory.format(target=item.path),
                ),
                is_error=True,
            )
            return

        def on_complete(size: int) -> None:
            self._dir_sizes[item.path] = size
            self._callbacks.show_status(
                s.status.dir_size_result.format(
                    target=item.name,
                    size=self._fmt(size),
                )
            )
            self._callbacks.refresh_active(force_static=False)

        self._callbacks.run_background(
            lambda: places.calculate_dir_size(Path(item.path)),
            on_complete,
            message=s.status.dir_size_running.format(target=item.name),
        )

    def _mount_iso(self, item: PlaceItem) -> None:
        s = self._strings
        self._callbacks.show_status(
            s.status.working_target.format(
                action=s.modals.act_mount_iso,
                target=item.path,
            )
        )
        self._callbacks.redraw()
        res = places.mount_iso(Path(item.path))
        if res.success:
            self._callbacks.show_status(
                s.status.iso_mounted.format(target=res.message)
            )
        else:
            self._callbacks.show_status(
                s.status.action_failed.format(
                    action=s.modals.act_mount_iso,
                    reason=res.message,
                ),
                is_error=True,
            )
        self._callbacks.refresh_active(force_static=False)
        self._callbacks.redraw()

    def _empty_trash(self) -> None:
        s = self._strings
        self._callbacks.show_status(
            s.status.working_target.format(
                action=s.places.trash_empty,
                target=s.places.trash_name,
            )
        )
        self._callbacks.redraw()
        res = places.empty_trash()
        if not res.success:
            self._callbacks.show_status(
                s.status.action_failed.format(
                    action=s.places.trash_empty,
                    reason=res.message,
                ),
                is_error=True,
            )
            return
        try:
            count = int(res.message)
        except ValueError:
            count = 0
        message = (
            s.status.trash_emptied.format(count=count)
            if count
            else s.status.trash_empty_already
        )
        self._callbacks.show_status(message)
        self._callbacks.refresh_active(force_static=False)
        self._callbacks.redraw()

    def _request_empty_trash(self) -> None:
        self._callbacks.request_confirmation(
            self._strings.modals.confirm_empty_trash,
            self._empty_trash,
            always=True,
        )

    def handle_key(self, key: str) -> bool:
        key = normalize_shortcut(key)
        row = self.get_focused_row()
        if row is None or not isinstance(row.payload, PlaceItem):
            return False
        item = row.payload
        if key in ("enter", "o"):
            self._callbacks.open_path(item.path)
            return True
        if key == "s":
            self._callbacks.open_shell(item.path)
            return True
        if key == "c":
            self._callbacks.copy_text(item.path)
            return True
        if key == "d":
            self._calculate_size(item)
            return True
        return False

    def get_context_actions(self) -> list[tuple[str, str, Callable[[], None]]]:
        row = self.get_focused_row()
        if row is None or not isinstance(row.payload, PlaceItem):
            return []
        item = row.payload
        s = self._strings
        actions_list: list[tuple[str, str, Callable[[], None]]] = [
            (s.modals.act_open_fm, "Enter/o", lambda: self._callbacks.open_path(item.path)),
            (s.modals.act_open_shell, "s", lambda: self._callbacks.open_shell(item.path)),
            (s.modals.act_copy_path, "c", lambda: self._callbacks.copy_text(item.path)),
            (s.places.col_size, "d", lambda: self._calculate_size(item)),
        ]
        if item.path.lower().endswith(".iso"):
            actions_list.append(
                (s.modals.act_mount_iso, "", lambda: self._mount_iso(item))
            )
        if item.is_trash:
            actions_list.append(
                (s.places.trash_empty, "", lambda: self._request_empty_trash())
            )
        return actions_list
