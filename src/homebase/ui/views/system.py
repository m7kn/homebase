"""System view (category 5): Environment variables and systemd service health."""

from collections.abc import Callable

import urwid

from homebase.core import services
from homebase.models import SystemData, SystemdUnit
from homebase.strings import Strings
from homebase.ui.views.base import BaseView, ViewCallbacks
from homebase.ui.widgets import Card, KeyValueRow, SelectableRow, normalize_shortcut


class SystemView(BaseView):
    """Environment configuration and systemd failed unit inspector."""

    def __init__(self, strings: Strings, callbacks: ViewCallbacks) -> None:
        super().__init__(strings, callbacks)
        self._data: SystemData | None = None

    def refresh(self, *, force_static: bool = False, show_system_mounts: bool = False) -> None:
        self._data = services.get_system_data()
        self._rebuild()

    def _build_env_card(self, data: SystemData) -> Card:
        s = self._strings
        env_items = [
            (s.common.desktop_label, data.desktop),
            (s.overview.session_label, data.session_type),
            (s.common.shell_label, data.shell),
            (s.common.editor_label, data.editor),
            (s.common.terminal_label, data.terminal),
            (s.common.python_label, data.python_version),
            (s.common.path_label, ":".join(data.path_entries)),
        ]
        widgets: list[urwid.Widget] = [
            SelectableRow(KeyValueRow(label, val), payload=val, hint_kind="none")
            for label, val in env_items
        ]
        return Card(s.system.env_card_title, widgets)

    def _build_systemd_card(self, data: SystemData) -> Card:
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
                s.system.running_label,
                str(running_count),
                value_attr="ok" if running_count else "muted",
            ),
            KeyValueRow(
                s.system.failed_label,
                str(failed_count),
                value_attr="error" if failed_count else "ok",
            ),
        ]
        return Card(s.system.systemd_card_title, widgets)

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

    def _build_failed_units_card(self, data: SystemData) -> Card:
        s = self._strings
        if not data.failed_units:
            widgets: list[urwid.Widget] = [urwid.Text(("ok", s.system.no_failed_units))]
            return Card(s.system.failed_units_title, widgets)

        widgets = self._build_unit_table(
            data.failed_units,
            status_attr="warn",
            name_attr="error",
        )
        return Card(s.system.failed_units_title, widgets)

    def _build_running_services_card(self, data: SystemData) -> Card:
        s = self._strings
        if not data.running_services:
            widgets: list[urwid.Widget] = [
                urwid.Text(("muted", s.system.no_running_services))
            ]
            return Card(s.system.running_services_title, widgets)

        widgets = self._build_unit_table(data.running_services, status_attr="ok")
        return Card(s.system.running_services_title, widgets)

    def _rebuild(self) -> None:
        if self._data is None:
            self._replace_items([])
            return
        cards: list[urwid.Widget] = [
            self._build_env_card(self._data),
            self._build_systemd_card(self._data),
            self._build_failed_units_card(self._data),
            self._build_running_services_card(self._data),
        ]
        self._replace_items(cards)

    def handle_key(self, key: str) -> bool:
        key = normalize_shortcut(key)
        row = self.get_focused_row()
        if row is None:
            return False
        if isinstance(row.payload, SystemdUnit):
            if key in ("enter", "o"):
                self._callbacks.open_unit_modal(row.payload.name)
                return True
            if key == "c":
                self._callbacks.copy_text(row.payload.name)
                return True
            return False
        if isinstance(row.payload, str) and key == "c":
            self._callbacks.copy_text(row.payload)
            return True
        return False

    def get_context_actions(self) -> list[tuple[str, str, Callable[[], None]]]:
        row = self.get_focused_row()
        if row is None:
            return []
        s = self._strings
        if isinstance(row.payload, SystemdUnit):
            unit = row.payload
            return [
                (
                    s.modals.unit_status_title.format(unit=unit.name),
                    "Enter",
                    lambda: self._callbacks.open_unit_modal(unit.name),
                ),
                (s.common.act_copy_unit, "c", lambda: self._callbacks.copy_text(unit.name)),
            ]
        if isinstance(row.payload, str) and row.payload:
            val = row.payload
            return [(s.modals.act_copy_value, "c", lambda: self._callbacks.copy_text(val))]
        return []
