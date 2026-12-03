"""Services view (category 6): Systemd state, failed units, and running services."""

from collections.abc import Callable

import urwid

from homebase.config import AppConfig
from homebase.core import services
from homebase.models import ServicesInfo, SystemdUnit
from homebase.strings import Strings
from homebase.ui.views.base import BaseView, ViewCallbacks
from homebase.ui.widgets import Card, KeyValueRow, SelectableRow, normalize_shortcut


class ServicesView(BaseView):
    """Systemd system state and unit health inspector."""

    def __init__(
        self,
        strings: Strings,
        callbacks: ViewCallbacks,
        config: AppConfig | None = None,
    ) -> None:
        super().__init__(strings, callbacks, config)
        self._data: ServicesInfo | None = None

    def refresh(self, *, force_static: bool = False, show_system_mounts: bool = False) -> None:
        self._data = services.get_services_data(self._config.services)
        self._rebuild()

    def _build_systemd_card(self, data: ServicesInfo) -> Card:
        s = self._strings
        state = data.system_state
        if state == "running":
            attr = "ok"
        elif state in ("degraded", "starting", "stopping"):
            attr = "warn"
        elif state in ("offline", "unavailable"):
            attr = "muted"
        else:
            attr = "error"

        running_count = len(data.running_services)
        failed_count = len(data.failed_units)
        widgets: list[urwid.Widget] = [
            KeyValueRow(s.common.systemd_state_label, state, value_attr=attr),
            KeyValueRow(
                s.services.running_label,
                str(running_count),
                value_attr="ok" if running_count else "muted",
            ),
            KeyValueRow(
                s.services.failed_label,
                str(failed_count),
                value_attr="error" if failed_count else "ok",
            ),
        ]
        return Card(s.services.systemd_card_title, widgets)

    def _build_unit_table(
        self,
        units: tuple[SystemdUnit, ...],
        *,
        status_attr: str,
        name_attr: str | None = None,
    ) -> list[urwid.Widget]:
        s = self._strings
        widgets: list[urwid.Widget] = [
            urwid.Columns(
                [
                    ("weight", 2, urwid.Text(("header", s.common.col_unit), wrap="clip")),
                    ("fixed", 18, urwid.Text(("header", s.common.col_status), wrap="clip")),
                    ("weight", 3, urwid.Text(("header", s.common.col_source), wrap="clip")),
                ],
                dividechars=1,
            )
        ]
        for unit in units:
            state_str = f"{unit.active_state}/{unit.sub_state}"
            name_widget: urwid.Widget = (
                urwid.Text((name_attr, unit.name), wrap="clip")
                if name_attr is not None
                else urwid.Text(unit.name, wrap="clip")
            )
            row = urwid.Columns(
                [
                    ("weight", 2, name_widget),
                    ("fixed", 18, urwid.Text((status_attr, state_str), wrap="clip")),
                    ("weight", 3, urwid.Text(unit.description, wrap="clip")),
                ],
                dividechars=1,
            )
            widgets.append(SelectableRow(row, payload=unit, hint_kind="service"))
        return widgets

    def _build_failed_units_card(self, data: ServicesInfo) -> Card:
        s = self._strings
        if not data.failed_units:
            widgets: list[urwid.Widget] = [urwid.Text(("ok", s.services.no_failed_units))]
            return Card(s.services.failed_units_title, widgets)

        widgets = self._build_unit_table(
            data.failed_units,
            status_attr="warn",
            name_attr="error",
        )
        return Card(s.services.failed_units_title, widgets)

    def _build_running_services_card(self, data: ServicesInfo) -> Card:
        s = self._strings
        if not data.running_services:
            widgets: list[urwid.Widget] = [
                urwid.Text(("muted", s.services.no_running_services))
            ]
            return Card(s.services.running_services_title, widgets)

        widgets = self._build_unit_table(data.running_services, status_attr="ok")
        return Card(s.services.running_services_title, widgets)

    def _rebuild(self) -> None:
        if self._data is None:
            self._replace_items([])
            return
        cards: list[urwid.Widget] = [
            self._build_systemd_card(self._data),
            self._build_failed_units_card(self._data),
        ]
        if self._config.services.show_running:
            cards.append(self._build_running_services_card(self._data))
        self._replace_items(cards)

    def handle_key(self, key: str) -> bool:
        key = normalize_shortcut(key)
        row = self.get_focused_row()
        if row is None or not isinstance(row.payload, SystemdUnit):
            return False
        if key in ("enter", "o"):
            self._callbacks.open_unit_modal(row.payload.name)
            return True
        if key == "c":
            self._callbacks.copy_text(row.payload.name)
            return True
        return False

    def get_context_actions(self) -> list[tuple[str, str, Callable[[], None]]]:
        row = self.get_focused_row()
        if row is None or not isinstance(row.payload, SystemdUnit):
            return []
        unit = row.payload
        s = self._strings
        return [
            (
                s.modals.unit_status_title.format(unit=unit.name),
                "Enter",
                lambda: self._callbacks.open_unit_modal(unit.name),
            ),
            (s.common.act_copy_unit, "c", lambda: self._callbacks.copy_text(unit.name)),
        ]
