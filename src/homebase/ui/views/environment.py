"""Environment view (category 7): OS/runtime identity, session, tooling, and PATH."""

from collections.abc import Callable

import urwid

from homebase.core import environment
from homebase.models import EnvironmentInfo
from homebase.strings import Strings
from homebase.ui.views.base import BaseView, ViewCallbacks
from homebase.ui.widgets import Card, KeyValueRow, SelectableRow, format_uptime, normalize_shortcut


class EnvironmentView(BaseView):
    """OS identity, uptime, desktop session, and tooling configuration view."""

    def __init__(self, strings: Strings, callbacks: ViewCallbacks) -> None:
        super().__init__(strings, callbacks)
        self._data: EnvironmentInfo | None = None

    def refresh(self, *, force_static: bool = False, show_system_mounts: bool = False) -> None:
        self._data = environment.get_environment_data()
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
            (s.common.path_label, ":".join(data.path_entries)),
        ]
        widgets: list[urwid.Widget] = [
            SelectableRow(KeyValueRow(label, val), payload=val, hint_kind="none")
            for label, val in env_items
        ]
        return Card(s.environment.env_card_title, widgets)

    def _rebuild(self) -> None:
        if self._data is None:
            self._replace_items([])
            return
        cards: list[urwid.Widget] = [
            self._build_runtime_card(self._data),
            self._build_env_card(self._data),
        ]
        self._replace_items(cards)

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
