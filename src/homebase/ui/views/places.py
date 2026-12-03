"""Places view (category 6): Quick access XDG directories, system paths, and bookmarks."""

from collections.abc import Callable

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

    def _fmt(self, value: int | None) -> str:
        return format_bytes(value, unit_system=self._config.compute.unit_system)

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

                row = urwid.Columns(
                    [
                        ("weight", 1, urwid.Text(("key", item.name), wrap="clip")),
                        ("weight", 2, urwid.Text((path_attr, item.path), wrap="clip")),
                        ("fixed", 16, urwid.Text((free_attr, free_str), align="right", wrap="clip")),
                    ],
                    dividechars=1,
                )
                widgets.append(SelectableRow(row, payload=item, hint_kind="place"))

        self._replace_items([Card(s.places.places_card_title, widgets)])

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
        return False

    def get_context_actions(self) -> list[tuple[str, str, Callable[[], None]]]:
        row = self.get_focused_row()
        if row is None or not isinstance(row.payload, PlaceItem):
            return []
        item = row.payload
        s = self._strings
        return [
            (s.modals.act_open_fm, "Enter/o", lambda: self._callbacks.open_path(item.path)),
            (s.modals.act_open_shell, "s", lambda: self._callbacks.open_shell(item.path)),
            (s.modals.act_copy_path, "c", lambda: self._callbacks.copy_text(item.path)),
        ]
