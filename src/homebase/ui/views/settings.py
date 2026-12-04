"""Settings view (category 10): browse and edit every config.toml option."""

from collections.abc import Callable
from dataclasses import dataclass
import math
import re
from typing import Any

import urwid

from homebase.config import (
    AppConfig,
    CustomPlace,
    VALID_THEMES,
    VALID_VIEWS,
)
from homebase.strings import Strings
from homebase.ui.views.base import BaseView, ViewCallbacks
from homebase.ui.widgets import Card, SelectableRow, normalize_shortcut


@dataclass(frozen=True)
class SettingSpec:
    section: str
    key: str
    kind: str
    description: str
    choices: tuple[str, ...] = ()
    minimum: float | None = None
    maximum: float | None = None


_SECTION_TITLES: dict[str, str] = {
    "general": "General",
    "ui": "UI",
    "theme": "Theme",
    "refresh": "Refresh Intervals",
    "compute": "Compute",
    "storage": "Storage",
    "network": "Network",
    "devices": "Devices",
    "services": "Services",
    "environment": "Environment",
    "places": "Places",
    "sysconfig": "System Config",
}


def _spec(
    section: str,
    key: str,
    kind: str,
    description: str,
    *,
    choices: tuple[str, ...] = (),
    minimum: float | None = None,
    maximum: float | None = None,
) -> SettingSpec:
    return SettingSpec(
        section,
        key,
        kind,
        description,
        choices=choices,
        minimum=minimum,
        maximum=maximum,
    )


def _refresh_spec(key: str, category: str, default: float) -> SettingSpec:
    return _spec(
        "refresh",
        key,
        "float",
        f"Auto-refresh interval for {category} in seconds "
        f"(default {default:g}; 0 = manual refresh only).",
        minimum=0.0,
    )


def _build_specs() -> list[SettingSpec]:
    return [
        _spec(
            "general",
            "default_view",
            "enum",
            "Category opened at startup.",
            choices=VALID_VIEWS,
        ),
        _spec(
            "general",
            "refresh_interval",
            "float",
            "Global refresh override in seconds; 0 uses the per-category [refresh] values.",
            minimum=0.0,
        ),
        _spec(
            "general",
            "command_timeout",
            "float",
            "Timeout for external system commands, in seconds.",
            minimum=0.1,
        ),
        _spec(
            "general",
            "confirm_actions",
            "bool",
            "Ask before unmounting volumes or powering off drives.",
        ),
        _spec(
            "ui",
            "sidebar_width",
            "int",
            "Sidebar width in columns.",
            minimum=8,
            maximum=80,
        ),
        _spec("ui", "show_footer_hints", "bool", "Show contextual shortcut hints in the footer."),
        _spec("ui", "mouse_support", "bool", "Enable mouse clicks and wheel scrolling."),
        _refresh_spec("overview", "category 1 Overview", 3.0),
        _refresh_spec("compute", "category 2 Compute", 2.0),
        _refresh_spec("storage", "category 3 Storage", 10.0),
        _refresh_spec("network", "category 4 Network", 5.0),
        _refresh_spec("devices", "category 5 Devices", 5.0),
        _refresh_spec("services", "category 6 Services", 5.0),
        _refresh_spec("environment", "category 7 Environment", 0.0),
        _refresh_spec("places", "category 8 Places", 10.0),
        _refresh_spec("sysconfig", "category 9 Config", 0.0),
        _refresh_spec("settings", "category 10 Settings", 0.0),
        _spec(
            "refresh",
            "pause_refresh_when_unfocused_or_modal",
            "bool",
            "Pause auto-refresh while a modal, filter bar, or Settings input is open.",
        ),
        _spec(
            "theme",
            "preset",
            "enum",
            "Active color theme preset.",
            choices=VALID_THEMES,
        ),
        _spec("theme", "border", "color", "Optional card and modal border color override."),
        _spec("theme", "accent", "color", "Optional accent color override."),
        _spec("theme", "ok", "color", "Optional success color override."),
        _spec("theme", "warn", "color", "Optional warning color override."),
        _spec("theme", "err", "color", "Optional error color override."),
        _spec("theme", "muted", "color", "Optional muted text color override."),
        _spec("theme", "selected_bg", "color", "Optional selected-row background override."),
        _spec("theme", "selected_fg", "color", "Optional selected-row foreground override."),
        _spec(
            "compute",
            "unit_system",
            "enum",
            "Byte units: binary (GiB/MiB) or decimal (GB/MB).",
            choices=("binary", "decimal"),
        ),
        _spec(
            "compute",
            "temp_unit",
            "enum",
            "Temperature unit.",
            choices=("celsius", "fahrenheit"),
        ),
        _spec(
            "compute",
            "cpu_warn",
            "float",
            "CPU warning threshold in percent.",
            minimum=0.0,
            maximum=100.0,
        ),
        _spec(
            "compute",
            "cpu_crit",
            "float",
            "CPU critical threshold in percent.",
            minimum=0.0,
            maximum=100.0,
        ),
        _spec(
            "compute",
            "ram_warn",
            "float",
            "Memory warning threshold in percent.",
            minimum=0.0,
            maximum=100.0,
        ),
        _spec(
            "compute",
            "ram_crit",
            "float",
            "Memory critical threshold in percent.",
            minimum=0.0,
            maximum=100.0,
        ),
        _spec(
            "compute",
            "temp_warn",
            "float",
            "Temperature warning threshold in degrees Celsius.",
            minimum=0.0,
            maximum=200.0,
        ),
        _spec(
            "compute",
            "temp_crit",
            "float",
            "Temperature critical threshold in degrees Celsius.",
            minimum=0.0,
            maximum=200.0,
        ),
        _spec("compute", "show_top_processes", "bool", "Show the Top CPU / Top Memory process tables."),
        _spec(
            "compute",
            "top_processes_count",
            "int",
            "Number of processes shown in each Top Processes table.",
            minimum=1,
            maximum=50,
        ),
        _spec("storage", "hide_loop_devices", "bool", "Hide loop block devices."),
        _spec("storage", "hide_zram", "bool", "Hide zram block devices."),
        _spec(
            "storage",
            "excluded_fstypes",
            "list",
            "Filesystem types excluded from the Storage view.",
        ),
        _spec(
            "storage",
            "excluded_mountpoints",
            "list",
            "Mountpoints excluded from the Storage view.",
        ),
        _spec(
            "storage",
            "protected_mountpoints",
            "list",
            "Mountpoints that can never be unmounted from the TUI.",
        ),
        _spec(
            "storage",
            "usage_warn",
            "float",
            "Storage usage warning threshold in percent.",
            minimum=0.0,
            maximum=100.0,
        ),
        _spec(
            "storage",
            "usage_crit",
            "float",
            "Storage usage critical threshold in percent.",
            minimum=0.0,
            maximum=100.0,
        ),
        _spec(
            "storage",
            "file_manager",
            "str",
            "File manager command; empty uses xdg-open.",
        ),
        _spec(
            "storage",
            "file_manager_terminal",
            "bool",
            "Run file_manager in this terminal instead of launching it in the background.",
        ),
        _spec("network", "hide_loopback", "bool", "Hide loopback interfaces."),
        _spec(
            "network",
            "hide_virtual",
            "bool",
            "Hide veth*, docker*, virbr*, and br-* interfaces.",
        ),
        _spec("network", "show_listening_ports", "bool", "Show the listening TCP/UDP ports table."),
        _spec(
            "network",
            "hide_localhost_ports",
            "bool",
            "Hide services bound only to 127.0.0.1 or ::1.",
        ),
        _spec("network", "check_public_ip", "bool", "Allow diagnostics to query a public IP service."),
        _spec(
            "network",
            "connectivity_domain",
            "str",
            "Domain resolved by on-demand connectivity diagnostics.",
        ),
        _spec(
            "devices",
            "hide_disconnected_bluetooth",
            "bool",
            "Hide Bluetooth devices that are neither connected nor paired.",
        ),
        _spec("services", "show_running", "bool", "Show the running services table."),
        _spec("services", "pinned_units", "list", "Units listed first in the Services view."),
        _spec(
            "services",
            "ignored_failed_units",
            "list",
            "Failed units matching these names are ignored.",
        ),
        _spec(
            "environment",
            "extra_key_variables",
            "list",
            "Extra environment variable names shown in Key Environment Variables.",
        ),
        _spec("environment", "mask_sensitive", "bool", "Mask values that look sensitive."),
        _spec(
            "environment",
            "sensitive_patterns",
            "list",
            "Variable-name patterns used for masking.",
        ),
        _spec(
            "environment",
            "unmasked_whitelist",
            "list",
            "Variables that are always shown unmasked.",
        ),
        _spec("places", "show_defaults", "bool", "Show the built-in XDG and system places."),
        _spec("places", "hide_missing", "bool", "Hide places whose directory does not exist."),
        _spec(
            "places",
            "custom",
            "custom",
            "Custom bookmarks as Name=Path entries.",
        ),
        _spec(
            "sysconfig",
            "extra_paths",
            "list",
            "Extra configuration files listed in the Config view.",
        ),
        _spec(
            "sysconfig",
            "max_preview_bytes",
            "int",
            "Maximum bytes read for the read-only file preview.",
            minimum=1024,
            maximum=10 * 1024 * 1024,
        ),
    ]


class _SettingInputBar(urwid.WidgetWrap):
    """Compact inline editor for a single setting value."""

    def __init__(
        self,
        *,
        on_submit: Callable[[str], None],
        on_cancel: Callable[[], None],
    ) -> None:
        self._on_submit = on_submit
        self._on_cancel = on_cancel
        self._edit = urwid.Edit(("key", ""), "")
        super().__init__(urwid.AttrMap(self._edit, "body"))

    def set_caption(self, caption: str) -> None:
        self._edit.set_caption(("key", caption))

    def activate(self, text: str) -> None:
        self._edit.set_edit_text(text)
        self._edit.set_edit_pos(len(text))

    def deactivate(self) -> None:
        self._edit.set_edit_text("")

    def keypress(self, size: tuple[int, int], key: str) -> str | None:
        if key == "esc":
            self._on_cancel()
            return None
        if key == "enter":
            self._on_submit(self._edit.edit_text)
            return None
        return super().keypress(size, key)


class SettingsView(BaseView):
    """Interactive editor for every option in config.toml."""

    handles_horizontal_keys = True
    handles_space_key = True

    def __init__(
        self,
        strings: Strings,
        callbacks: ViewCallbacks,
        config: AppConfig | None = None,
    ) -> None:
        super().__init__(strings, callbacks, config)
        self._specs = _build_specs()
        self._pending_spec: SettingSpec | None = None
        self._prompt_active = False
        self._prompt_bar = _SettingInputBar(
            on_submit=self._submit_prompt,
            on_cancel=self._cancel_prompt,
        )

    @property
    def input_active(self) -> bool:
        return self._prompt_active

    def refresh(self, *, force_static: bool = False, show_system_mounts: bool = False) -> None:
        self._rebuild()

    def _value(self, spec: SettingSpec) -> Any:
        section = getattr(self._config, spec.section, None)
        return getattr(section, spec.key, None)

    def _display_value(self, spec: SettingSpec, value: Any) -> str:
        s = self._strings.settings
        if value is None:
            return s.value_default
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, (list, tuple)):
            if not value:
                return s.list_empty
            if spec.kind == "custom":
                return ", ".join(
                    f"{place.name}={place.path}"
                    for place in value
                    if isinstance(place, CustomPlace)
                ) or s.list_empty
            return ", ".join(str(item) for item in value)
        return str(value)

    def _editable_text(self, spec: SettingSpec) -> str:
        value = self._value(spec)
        if value is None:
            return ""
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, (list, tuple)):
            if spec.kind == "custom":
                return ", ".join(
                    f"{place.name}={place.path}"
                    for place in value
                    if isinstance(place, CustomPlace)
                )
            return ", ".join(str(item) for item in value)
        if isinstance(value, float):
            return f"{value:g}"
        return str(value)

    def _type_text(self, spec: SettingSpec) -> str:
        s = self._strings.settings
        if spec.kind == "bool":
            return s.type_bool
        if spec.kind == "enum":
            return f"{s.type_enum}: {', '.join(spec.choices)}"
        if spec.kind == "color":
            return s.type_color
        if spec.kind == "list":
            return s.type_list
        if spec.kind == "custom":
            return s.type_custom
        if spec.kind == "int":
            return self._ranged(s.type_int, spec)
        if spec.kind == "float":
            return self._ranged(s.type_float, spec)
        return s.type_string

    @staticmethod
    def _ranged(label: str, spec: SettingSpec) -> str:
        if spec.minimum is not None and spec.maximum is not None:
            return f"{label} {spec.minimum:g}..{spec.maximum:g}"
        if spec.minimum is not None:
            return f"{label} >= {spec.minimum:g}"
        if spec.maximum is not None:
            return f"{label} <= {spec.maximum:g}"
        return label

    def _build_section_card(self, section: str, specs: list[SettingSpec]) -> Card:
        header = urwid.Columns(
            [
                ("fixed", 28, urwid.Text(("header", "Key"), wrap="clip")),
                ("weight", 3, urwid.Text(("header", "Value"), wrap="clip")),
                ("fixed", 32, urwid.Text(("header", "Allowed / Type"), wrap="clip")),
                ("weight", 5, urwid.Text(("header", "Description"), wrap="clip")),
            ],
            dividechars=1,
        )
        widgets: list[urwid.Widget] = [header]
        for spec in specs:
            value_text = self._display_value(spec, self._value(spec))
            row = urwid.Columns(
                [
                    ("fixed", 28, urwid.Text(("key", spec.key), wrap="clip")),
                    ("weight", 3, urwid.Text(("value", value_text), wrap="clip")),
                    ("fixed", 32, urwid.Text(("muted", self._type_text(spec)), wrap="clip")),
                    ("weight", 5, urwid.Text(spec.description, wrap="clip")),
                ],
                dividechars=1,
            )
            widgets.append(SelectableRow(row, payload=spec, hint_kind="setting"))
        title = f"[{section}] {_SECTION_TITLES.get(section, section)}"
        return Card(title, widgets)

    def _rebuild(self) -> None:
        grouped: dict[str, list[SettingSpec]] = {}
        for spec in self._specs:
            grouped.setdefault(spec.section, []).append(spec)
        cards = [
            self._build_section_card(section, specs)
            for section, specs in grouped.items()
        ]
        self._replace_items(cards)

    def _toggle_bool(self, spec: SettingSpec) -> None:
        value = not bool(self._value(spec))
        self._callbacks.apply_setting(
            spec.section,
            spec.key,
            value,
            display="true" if value else "false",
        )

    def _cycle_enum(self, spec: SettingSpec, direction: int) -> None:
        if not spec.choices:
            return
        current = self._value(spec)
        try:
            index = spec.choices.index(str(current))
        except ValueError:
            index = 0
        value = spec.choices[(index + direction) % len(spec.choices)]
        self._callbacks.apply_setting(spec.section, spec.key, value, display=value)

    def _begin_edit(self, spec: SettingSpec) -> None:
        self._pending_spec = spec
        self._prompt_active = True
        self._prompt_bar.set_caption(
            f" {self._strings.settings.edit_title.format(key=f'{spec.section}.{spec.key}')}: "
        )
        self._prompt_bar.activate(self._editable_text(spec))
        self._filter_placeholder.original_widget = self._prompt_bar
        self._body.focus_position = 0
        self._callbacks.on_view_focus_changed()

    def _cancel_prompt(self) -> None:
        self._prompt_active = False
        self._pending_spec = None
        self._prompt_bar.deactivate()
        self._filter_placeholder.original_widget = urwid.Text("")
        self._body.focus_position = 1
        self._callbacks.on_view_focus_changed()

    def _submit_prompt(self, text: str) -> None:
        spec = self._pending_spec
        if spec is None:
            self._cancel_prompt()
            return
        try:
            value = self._parse_value(spec, text)
        except ValueError as exc:
            self._callbacks.show_status(
                self._strings.settings.invalid_value.format(
                    key=f"{spec.section}.{spec.key}",
                    reason=str(exc),
                ),
                is_error=True,
            )
            return
        display = self._display_value(spec, value)
        ok = self._callbacks.apply_setting(
            spec.section,
            spec.key,
            value,
            display=display,
        )
        if ok:
            self._cancel_prompt()

    def _parse_value(self, spec: SettingSpec, text: str) -> Any:
        raw = text.strip()
        if spec.kind == "str":
            return raw
        if spec.kind == "color":
            return raw or None
        if spec.kind == "list":
            return [part.strip() for part in re.split(r"[,;]", raw) if part.strip()]
        if spec.kind == "custom":
            places: list[CustomPlace] = []
            for entry in re.split(r"[,;]", raw):
                entry = entry.strip()
                if not entry:
                    continue
                if "=" not in entry:
                    raise ValueError("use Name=Path entries")
                name, path = entry.split("=", 1)
                name = name.strip()
                path = path.strip()
                if not name or not path:
                    raise ValueError("each entry needs a non-empty name and path")
                places.append(CustomPlace(name=name, path=path))
            return places
        if spec.kind == "int":
            try:
                value = int(raw)
            except ValueError as exc:
                raise ValueError("must be an integer") from exc
        elif spec.kind == "float":
            try:
                value = float(raw)
            except ValueError as exc:
                raise ValueError("must be a number") from exc
            if not math.isfinite(value):
                raise ValueError("must be a finite number")
        else:
            return raw

        number = float(value)
        if spec.minimum is not None and number < spec.minimum:
            raise ValueError(f"must be >= {spec.minimum:g}")
        if spec.maximum is not None and number > spec.maximum:
            raise ValueError(f"must be <= {spec.maximum:g}")
        return value

    def deactivate_filter(self, *, clear: bool = True) -> None:
        if self._prompt_active:
            self._cancel_prompt()
        super().deactivate_filter(clear=clear)

    def get_focused_hint_kind(self) -> str:
        return "setting" if self.get_focused_row() is not None else "none"

    def handle_key(self, key: str) -> bool:
        if self._prompt_active:
            return False
        key = normalize_shortcut(key)
        row = self.get_focused_row()
        if row is None or not isinstance(row.payload, SettingSpec):
            return False
        spec = row.payload
        if key in ("enter", " "):
            if spec.kind == "bool":
                self._toggle_bool(spec)
                return True
            if spec.kind == "enum":
                self._cycle_enum(spec, 1)
                return True
            self._begin_edit(spec)
            return True
        if key in ("left", "right"):
            if spec.kind == "enum":
                self._cycle_enum(spec, -1 if key == "left" else 1)
                return True
            return False
        if key == "o":
            self._callbacks.open_config_editor()
            return True
        return False

    def get_context_actions(self) -> list[tuple[str, str, Callable[[], None]]]:
        s = self._strings.settings
        actions: list[tuple[str, str, Callable[[], None]]] = []
        row = self.get_focused_row()
        if row is not None and isinstance(row.payload, SettingSpec):
            spec = row.payload
            actions.append(
                (
                    s.edit_setting_action,
                    "Enter",
                    lambda item=spec: self._edit_from_menu(item),
                )
            )
        actions.extend(
            [
                (s.open_file_action, "o", self._callbacks.open_config_editor),
                (s.reload_action, "", self._callbacks.reload_config),
                (s.reset_action, "", self._callbacks.reset_config_defaults),
            ]
        )
        return actions

    def _edit_from_menu(self, spec: SettingSpec) -> None:
        if spec.kind == "bool":
            self._toggle_bool(spec)
        elif spec.kind == "enum":
            self._cycle_enum(spec, 1)
        else:
            self._begin_edit(spec)
