"""Services view (category 6): Systemd state, failed units, and running services."""

from collections.abc import Callable

import urwid

from homebase.config import AppConfig
from homebase.core import services
from homebase.models import (
    ContainerInfo,
    CronEntry,
    ScheduledTasks,
    ScheduledTimer,
    ServicesInfo,
    SystemdUnit,
)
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
        self._scheduled: ScheduledTasks | None = None
        self._scope = "system"
        self._mode = "units"

    def refresh(self, *, force_static: bool = False, show_system_mounts: bool = False) -> None:
        self._data = services.get_services_data(self._config.services, scope=self._scope)
        if self._mode == "scheduled":
            self._scheduled = services.get_scheduled_tasks(self._scope)
        else:
            self._scheduled = None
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
        scope_label = (
            s.services.user_units_label if data.scope == "user" else s.services.system_units_label
        )
        widgets: list[urwid.Widget] = [
            KeyValueRow(s.services.scope_label, scope_label),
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

    def _build_containers_card(self, data: ServicesInfo) -> Card:
        s = self._strings
        title = s.services.containers_card_title
        if data.container_runtime:
            title = f"{title} ({data.container_runtime})"
        widgets: list[urwid.Widget] = []
        if data.container_runtime is None:
            widgets.append(urwid.Text(("muted", s.services.no_container_runtime)))
            return Card(title, widgets)
        if not data.containers:
            widgets.append(urwid.Text(("muted", s.services.no_containers)))
            return Card(title, widgets)

        widgets.append(
            urwid.Columns(
                [
                    ("weight", 2, urwid.Text(("header", s.services.col_container_name), wrap="clip")),
                    ("weight", 3, urwid.Text(("header", s.services.col_container_image), wrap="clip")),
                    ("fixed", 12, urwid.Text(("header", s.services.col_container_state), wrap="clip")),
                    ("weight", 2, urwid.Text(("header", s.services.col_container_ports), wrap="clip")),
                ],
                dividechars=1,
            )
        )
        for container in data.containers:
            state_attr = "ok" if container.state.lower() == "running" else "muted"
            row = urwid.Columns(
                [
                    ("weight", 2, urwid.Text(container.name, wrap="clip")),
                    ("weight", 3, urwid.Text(("muted", container.image), wrap="clip")),
                    ("fixed", 12, urwid.Text((state_attr, container.state), wrap="clip")),
                    ("weight", 2, urwid.Text(("muted", container.ports or "—"), wrap="clip")),
                ],
                dividechars=1,
            )
            widgets.append(
                SelectableRow(row, payload=container, hint_kind="container")
            )
        return Card(title, widgets)

    def _open_container_logs(self, container: ContainerInfo) -> None:
        s = self._strings
        logs = services.get_container_logs(container.name)
        self._callbacks.open_text_modal(
            s.services.container_logs_title.format(name=container.name),
            logs,
        )

    def _container_action(self, container: ContainerInfo, action: str) -> None:
        s = self._strings
        label = {
            "start": s.modals.act_start_container,
            "stop": s.modals.act_stop_container,
            "restart": s.modals.act_restart_container,
        }.get(action, action)
        self._callbacks.show_status(
            s.status.working_target.format(action=label, target=container.name)
        )
        self._callbacks.redraw()
        res = services.container_action(container.name, action)
        if res.success:
            self._callbacks.show_status(
                s.status.container_action_success.format(action=label, target=container.name)
            )
        else:
            self._callbacks.show_status(
                s.status.action_failed.format(action=label, reason=res.message),
                is_error=True,
            )
        self._callbacks.refresh_active(force_static=False)
        self._callbacks.redraw()

    def _toggle_scope(self) -> None:
        self._scope = "user" if self._scope == "system" else "system"
        self._callbacks.refresh_active(force_static=False)

    def _build_scheduled_card(self, scheduled: ScheduledTasks) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = [
            urwid.Text(("header", s.services.timers_title)),
        ]
        if not scheduled.timers:
            widgets.append(urwid.Text(("muted", s.services.no_timers)))
        else:
            widgets.append(
                urwid.Columns(
                    [
                        ("weight", 2, urwid.Text(("header", s.common.col_unit), wrap="clip")),
                        ("weight", 2, urwid.Text(("header", s.services.col_next_run), wrap="clip")),
                        ("weight", 2, urwid.Text(("header", s.services.col_last_run), wrap="clip")),
                        ("weight", 2, urwid.Text(("header", s.services.col_activates), wrap="clip")),
                    ],
                    dividechars=1,
                )
            )
            for timer in scheduled.timers:
                row = urwid.Columns(
                    [
                        ("weight", 2, urwid.Text(("key", timer.unit), wrap="clip")),
                        ("weight", 2, urwid.Text(timer.next_run, wrap="clip")),
                        ("weight", 2, urwid.Text(("muted", timer.last_run), wrap="clip")),
                        ("weight", 2, urwid.Text(("muted", timer.activates), wrap="clip")),
                    ],
                    dividechars=1,
                )
                widgets.append(
                    SelectableRow(row, payload=timer, hint_kind="scheduled")
                )

        widgets.extend(
            [
                urwid.Divider("─"),
                urwid.Text(("header", s.services.cron_title)),
            ]
        )
        if not scheduled.cron:
            widgets.append(urwid.Text(("muted", s.services.no_cron)))
        else:
            widgets.append(
                urwid.Columns(
                    [
                        ("weight", 2, urwid.Text(("header", s.services.col_schedule), wrap="clip")),
                        ("weight", 3, urwid.Text(("header", s.services.col_command), wrap="clip")),
                        ("weight", 2, urwid.Text(("header", s.common.col_source), wrap="clip")),
                    ],
                    dividechars=1,
                )
            )
            for entry in scheduled.cron:
                row = urwid.Columns(
                    [
                        ("weight", 2, urwid.Text(("key", entry.schedule), wrap="clip")),
                        ("weight", 3, urwid.Text(entry.command, wrap="clip")),
                        ("weight", 2, urwid.Text(("muted", entry.source), wrap="clip")),
                    ],
                    dividechars=1,
                )
                widgets.append(
                    SelectableRow(row, payload=entry, hint_kind="scheduled")
                )

        return Card(s.services.scheduled_card_title, widgets)

    def _open_scheduled_details(self, entry: ScheduledTimer | CronEntry) -> None:
        s = self._strings
        if isinstance(entry, ScheduledTimer):
            title = s.modals.unit_status_title.format(unit=entry.unit)
            text = (
                f"{s.services.col_next_run}: {entry.next_run}\n"
                f"{s.services.col_last_run}: {entry.last_run}\n"
                f"{s.services.col_activates}: {entry.activates}\n"
                f"{s.services.col_scope}: {entry.scope}"
            )
        else:
            title = s.services.cron_title
            text = (
                f"{s.services.col_schedule}: {entry.schedule}\n"
                f"{s.services.col_command}: {entry.command}\n"
                f"{s.common.col_source}: {entry.source}"
            )
        self._callbacks.open_text_modal(title, text)

    def _toggle_mode(self) -> None:
        self._mode = "scheduled" if self._mode == "units" else "units"
        self._callbacks.refresh_active(force_static=False)

    def _rebuild(self) -> None:
        if self._mode == "scheduled":
            if self._scheduled is None:
                self._replace_items([])
                return
            self._replace_items([self._build_scheduled_card(self._scheduled)])
            return
        if self._data is None:
            self._replace_items([])
            return
        cards: list[urwid.Widget] = [
            self._build_systemd_card(self._data),
            self._build_failed_units_card(self._data),
        ]
        if self._config.services.show_running:
            cards.append(self._build_running_services_card(self._data))
        cards.append(self._build_containers_card(self._data))
        self._replace_items(cards)

    def handle_key(self, key: str) -> bool:
        key = normalize_shortcut(key)
        if key == "t":
            self._toggle_mode()
            return True
        if key == "u":
            self._toggle_scope()
            return True
        row = self.get_focused_row()
        if row is None:
            return False
        if isinstance(row.payload, (ScheduledTimer, CronEntry)):
            if key in ("enter", "o"):
                self._open_scheduled_details(row.payload)
                return True
            if key == "c":
                value = (
                    row.payload.unit
                    if isinstance(row.payload, ScheduledTimer)
                    else row.payload.command
                )
                self._callbacks.copy_text(value)
                return True
            return False
        if isinstance(row.payload, ContainerInfo):
            if key in ("enter", "o"):
                self._open_container_logs(row.payload)
                return True
            if key == "c":
                self._callbacks.copy_text(row.payload.name)
                return True
            return False
        if not isinstance(row.payload, SystemdUnit):
            return False
        if key in ("enter", "o"):
            self._callbacks.open_unit_modal(row.payload.name, self._scope)
            return True
        if key == "c":
            self._callbacks.copy_text(row.payload.name)
            return True
        return False

    def get_context_actions(self) -> list[tuple[str, str, Callable[[], None]]]:
        row = self.get_focused_row()
        if row is None:
            return []
        s = self._strings
        if isinstance(row.payload, (ScheduledTimer, CronEntry)):
            entry = row.payload
            value = entry.unit if isinstance(entry, ScheduledTimer) else entry.command
            return [
                (
                    s.modals.act_view_details,
                    "Enter",
                    lambda e=entry: self._open_scheduled_details(e),
                ),
                (
                    s.modals.act_copy_value,
                    "c",
                    lambda: self._callbacks.copy_text(value),
                ),
            ]
        if isinstance(row.payload, ContainerInfo):
            container = row.payload
            return [
                (
                    s.services.container_logs_title.format(name=container.name),
                    "Enter",
                    lambda c=container: self._open_container_logs(c),
                ),
                (
                    s.modals.act_start_container,
                    "",
                    lambda c=container: self._container_action(c, "start"),
                ),
                (
                    s.modals.act_stop_container,
                    "",
                    lambda c=container: self._container_action(c, "stop"),
                ),
                (
                    s.modals.act_restart_container,
                    "",
                    lambda c=container: self._container_action(c, "restart"),
                ),
                (
                    s.modals.act_copy_value,
                    "c",
                    lambda c=container: self._callbacks.copy_text(c.name),
                ),
            ]
        if not isinstance(row.payload, SystemdUnit):
            return []
        unit = row.payload
        return [
            (
                s.modals.unit_status_title.format(unit=unit.name),
                "Enter",
                lambda: self._callbacks.open_unit_modal(unit.name, self._scope),
            ),
            (s.common.act_copy_unit, "c", lambda: self._callbacks.copy_text(unit.name)),
        ]
