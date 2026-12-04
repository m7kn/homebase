"""Config view (category 9): active system parameters and curated config files."""

from collections.abc import Callable
from pathlib import Path

import urwid

from homebase.config import AppConfig
from homebase.core import sysconfig
from homebase.models import ConfigFileEntry, SysConfigSnapshot, SystemParamEntry
from homebase.strings import Strings
from homebase.ui.views.base import BaseView, ViewCallbacks
from homebase.ui.widgets import Card, SelectableRow, format_bytes, normalize_shortcut


class ConfigView(BaseView):
    """Read-only system parameters with config file preview and editor launch."""

    def __init__(
        self,
        strings: Strings,
        callbacks: ViewCallbacks,
        config: AppConfig | None = None,
    ) -> None:
        super().__init__(strings, callbacks, config)
        self._data: SysConfigSnapshot | None = None

    def refresh(self, *, force_static: bool = False, show_system_mounts: bool = False) -> None:
        self._data = sysconfig.get_sysconfig_snapshot(self._config.sysconfig)
        self._rebuild()

    def _fmt(self, value: int | None) -> str:
        return format_bytes(value, unit_system=self._config.compute.unit_system)

    def _build_params_card(self, data: SysConfigSnapshot) -> Card:
        s = self._strings.sysconfig
        widgets: list[urwid.Widget] = [
            urwid.Columns(
                [
                    ("weight", 2, urwid.Text(("header", s.col_key), wrap="clip")),
                    ("weight", 3, urwid.Text(("header", s.col_value), wrap="clip")),
                    ("weight", 2, urwid.Text(("header", s.col_source), wrap="clip")),
                ],
                dividechars=1,
            )
        ]
        if not data.params:
            widgets.append(urwid.Text(("muted", s.no_params)))
            return Card(s.params_card_title, widgets)

        for entry in data.params:
            row = urwid.Columns(
                [
                    ("weight", 2, urwid.Text(("key", entry.key), wrap="clip")),
                    ("weight", 3, urwid.Text(entry.value, wrap="clip")),
                    ("weight", 2, urwid.Text(("muted", entry.source), wrap="clip")),
                ],
                dividechars=1,
            )
            widgets.append(
                SelectableRow(row, payload=entry, hint_kind="config_param")
            )
        return Card(s.params_card_title, widgets)

    def _build_files_card(
        self,
        title: str,
        entries: tuple[ConfigFileEntry, ...],
    ) -> Card:
        s = self._strings.sysconfig
        widgets: list[urwid.Widget] = [
            urwid.Columns(
                [
                    ("weight", 2, urwid.Text(("header", s.col_name), wrap="clip")),
                    ("weight", 3, urwid.Text(("header", s.col_path), wrap="clip")),
                    ("fixed", 10, urwid.Text(("header", s.col_size), align="right", wrap="clip")),
                    ("fixed", 18, urwid.Text(("header", s.col_modified), wrap="clip")),
                    ("fixed", 10, urwid.Text(("header", s.col_readable), wrap="clip")),
                ],
                dividechars=1,
            )
        ]
        if not entries:
            widgets.append(urwid.Text(("muted", s.no_files)))
            return Card(title, widgets)

        for entry in entries:
            readable_attr = "ok" if entry.readable else "error"
            readable_text = s.readable_yes if entry.readable else s.readable_no
            row = urwid.Columns(
                [
                    ("weight", 2, urwid.Text(("key", entry.name), wrap="clip")),
                    ("weight", 3, urwid.Text(entry.path, wrap="clip")),
                    ("fixed", 10, urwid.Text(self._fmt(entry.size_bytes), align="right", wrap="clip")),
                    ("fixed", 18, urwid.Text(("muted", entry.modified), wrap="clip")),
                    ("fixed", 10, urwid.Text((readable_attr, readable_text), wrap="clip")),
                ],
                dividechars=1,
            )
            widgets.append(
                SelectableRow(row, payload=entry, hint_kind="config_file")
            )
        return Card(title, widgets)

    def _rebuild(self) -> None:
        if self._data is None:
            self._replace_items([])
            return
        s = self._strings.sysconfig
        cards: list[urwid.Widget] = [
            self._build_params_card(self._data),
            self._build_files_card(s.system_files_card_title, self._data.system_files),
            self._build_files_card(s.user_files_card_title, self._data.user_files),
        ]
        self._replace_items(cards)

    def _preview_file(self, entry: ConfigFileEntry) -> None:
        s = self._strings.sysconfig
        text, readable, truncated, masked = sysconfig.read_file_preview(
            entry.path,
            self._config.sysconfig.max_preview_bytes,
            environment=self._config.environment,
        )
        if not readable:
            body = s.preview_unreadable
        else:
            notices: list[str] = []
            if truncated:
                notices.append(
                    s.preview_truncated.format(
                        limit=self._config.sysconfig.max_preview_bytes
                    )
                )
            if masked:
                notices.append(s.preview_sensitive)
            body = "\n".join([*notices, text]) if notices else text
        self._callbacks.open_text_modal(
            s.preview_title.format(name=entry.name),
            body,
        )

    def _preview_param(self, entry: SystemParamEntry) -> None:
        s = self._strings.sysconfig
        text = f"{entry.key} = {entry.value}\n\n{s.col_source}: {entry.source}"
        self._callbacks.open_text_modal(
            s.param_preview_title.format(key=entry.key),
            text,
        )

    def get_focused_hint_kind(self) -> str:
        row = self.get_focused_row()
        return "config" if row is not None else "none"

    def handle_key(self, key: str) -> bool:
        key = normalize_shortcut(key)
        row = self.get_focused_row()
        if row is None:
            return False
        if isinstance(row.payload, ConfigFileEntry):
            entry = row.payload
            if key == "enter":
                self._preview_file(entry)
                return True
            if key == "o":
                self._callbacks.edit_file(entry.path)
                return True
            if key == "c":
                self._callbacks.copy_text(entry.path)
                return True
            return False
        if isinstance(row.payload, SystemParamEntry):
            entry = row.payload
            if key in ("enter", "o"):
                self._preview_param(entry)
                return True
            if key == "c":
                self._callbacks.copy_text(entry.value)
                return True
        return False

    def get_context_actions(self) -> list[tuple[str, str, Callable[[], None]]]:
        row = self.get_focused_row()
        if row is None:
            return []
        s = self._strings
        if isinstance(row.payload, ConfigFileEntry):
            entry = row.payload
            return [
                (
                    s.modals.act_preview_file,
                    "Enter",
                    lambda e=entry: self._preview_file(e),
                ),
                (
                    s.modals.act_edit_editor,
                    "o",
                    lambda e=entry: self._callbacks.edit_file(e.path),
                ),
                (
                    s.modals.act_open_folder,
                    "",
                    lambda e=entry: self._callbacks.open_path(str(Path(e.path).parent)),
                ),
                (
                    s.modals.act_copy_path,
                    "c",
                    lambda e=entry: self._callbacks.copy_text(e.path),
                ),
            ]
        if isinstance(row.payload, SystemParamEntry):
            entry = row.payload
            return [
                (
                    s.modals.act_view_details,
                    "Enter",
                    lambda e=entry: self._preview_param(e),
                ),
                (
                    s.modals.act_copy_value,
                    "c",
                    lambda e=entry: self._callbacks.copy_text(e.value),
                ),
            ]
        return []
