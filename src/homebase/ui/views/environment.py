"""Environment view (category 7): OS/runtime identity, session, tooling, and environment."""

from collections.abc import Callable

import urwid

from homebase.config import AppConfig
from homebase.core import environment
from homebase.core.environment import MASKED_VALUE
from homebase.models import EnvironmentInfo
from homebase.strings import Strings
from homebase.ui.views.base import BaseView, ViewCallbacks
from homebase.ui.widgets import Card, KeyValueRow, SelectableRow, format_uptime, normalize_shortcut

_MASKED_VALUES = frozenset({MASKED_VALUE})


class EnvironmentView(BaseView):
    """OS identity, uptime, desktop session, tooling, and environment configuration view."""

    def __init__(
        self,
        strings: Strings,
        callbacks: ViewCallbacks,
        config: AppConfig | None = None,
    ) -> None:
        super().__init__(strings, callbacks, config)
        self._data: EnvironmentInfo | None = None

    def refresh(self, *, force_static: bool = False, show_system_mounts: bool = False) -> None:
        self._data = environment.get_environment_data(self._config.environment)
        self._rebuild()

    def _build_runtime_card(self, data: EnvironmentInfo) -> Card:
        s = self._strings
        rows: list[urwid.Widget] = [
            SelectableRow(KeyValueRow(s.common.os_label, data.os_name), payload=data.os_name),
            SelectableRow(KeyValueRow(s.common.kernel_label, data.kernel), payload=data.kernel),
            SelectableRow(
                KeyValueRow(s.overview.uptime_label, format_uptime(data.uptime_seconds)),
                payload=format_uptime(data.uptime_seconds),
            ),
        ]
        return Card(s.environment.runtime_card_title, rows)

    def _build_env_card(self, data: EnvironmentInfo) -> Card:
        s = self._strings
        env_items = [
            (s.common.desktop_label, data.desktop),
            (s.overview.session_label, data.session_type),
            (s.common.shell_label, data.shell),
            (s.common.editor_label, data.editor),
            (s.common.terminal_label, data.terminal),
            (s.common.python_label, data.python_version),
        ]
        widgets: list[urwid.Widget] = [
            SelectableRow(KeyValueRow(label, val), payload=val, hint_kind="none")
            for label, val in env_items
        ]
        return Card(s.environment.env_card_title, widgets)

    def _build_key_variables_card(self, data: EnvironmentInfo) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.key_variables:
            widgets.append(urwid.Text(("muted", s.common.no_data)))
            return Card(s.environment.KEY_VARIABLES, widgets)

        for name, value in data.key_variables:
            widgets.append(
                SelectableRow(
                    KeyValueRow(name, value, label_width=22),
                    payload=value,
                    hint_kind="none",
                )
            )
        return Card(s.environment.KEY_VARIABLES, widgets)

    def _build_path_entries_card(self, data: EnvironmentInfo) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.path_entries:
            widgets.append(urwid.Text(("muted", s.common.no_data)))
            return Card(s.environment.PATH_ENTRIES, widgets)

        for index, (entry, exists) in enumerate(data.path_entries, start=1):
            if exists:
                path_attr = "value"
                marker = ""
            else:
                path_attr = "muted"
                marker = s.environment.path_missing

            row = urwid.Columns(
                [
                    ("fixed", 4, urwid.Text(("muted", f"{index:>3}"), align="right", wrap="clip")),
                    ("weight", 1, urwid.Text((path_attr, entry), wrap="clip")),
                    ("fixed", len(marker) + 1, urwid.Text(("warn", marker), wrap="clip")),
                ],
                dividechars=1,
            )
            widgets.append(SelectableRow(row, payload=entry, hint_kind="none"))
        return Card(s.environment.PATH_ENTRIES, widgets)

    def _build_all_variables_card(self, data: EnvironmentInfo) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = [
            urwid.Columns(
                [
                    ("weight", 1, urwid.Text(("header", s.environment.VARIABLE), wrap="clip")),
                    ("weight", 2, urwid.Text(("header", s.environment.VALUE), wrap="clip")),
                ],
                dividechars=1,
            )
        ]

        if not data.all_variables:
            widgets.append(urwid.Text(("muted", s.common.no_data)))
            return Card(s.environment.ALL_VARIABLES, widgets)

        for name, value in data.all_variables:
            value_attr = "muted" if value in _MASKED_VALUES else "value"
            row = urwid.Columns(
                [
                    ("weight", 1, urwid.Text(("key", name), wrap="clip")),
                    ("weight", 2, urwid.Text((value_attr, value), wrap="clip")),
                ],
                dividechars=1,
            )
            widgets.append(SelectableRow(row, payload=value, hint_kind="none"))

        return Card(s.environment.ALL_VARIABLES, widgets)

    def _rebuild(self) -> None:
        if self._data is None:
            self._replace_items([])
            return
        cards: list[urwid.Widget] = [
            self._build_runtime_card(self._data),
            self._build_env_card(self._data),
            self._build_key_variables_card(self._data),
            self._build_path_entries_card(self._data),
            self._build_all_variables_card(self._data),
        ]
        self._replace_items(cards)

    def get_focused_hint_kind(self) -> str:
        row = self.get_focused_row()
        if row is not None:
            return "environment"
        return "none"

    def handle_key(self, key: str) -> bool:
        key = normalize_shortcut(key)
        if key != "c":
            return False
        row = self.get_focused_row()
        if row is None or not isinstance(row.payload, str) or not row.payload:
            return False
        self._callbacks.copy_text(row.payload)
        return True

    def get_context_actions(self) -> list[tuple[str, str, Callable[[], None]]]:
        row = self.get_focused_row()
        if row is not None and isinstance(row.payload, str) and row.payload:
            value = row.payload
            return [(self._strings.modals.act_copy_value, "c", lambda: self._callbacks.copy_text(value))]
        return []
