"""Typed TOML configuration system for homebase.

The configuration file is optional. When it is missing, unreadable, or contains
invalid values, homebase falls back to safe defaults and reports a short warning
instead of failing to start.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
import math
import os
from pathlib import Path
import re
import shutil
import tomllib
from typing import Any

VALID_VIEWS = (
    "overview",
    "compute",
    "storage",
    "network",
    "devices",
    "services",
    "environment",
    "places",
    "config",
    "settings",
)
VALID_THEMES = (
    "dark",
    "solarized",
    "light",
    "catppuccin",
    "tokyo-night",
    "nord",
    "gruvbox",
    "dracula",
)
VALID_UNIT_SYSTEMS = ("binary", "decimal")
VALID_TEMP_UNITS = ("celsius", "fahrenheit")

VIEW_IDS: dict[str, int] = {name: index for index, name in enumerate(VALID_VIEWS, start=1)}

_THEME_OVERRIDE_KEYS = (
    "border",
    "accent",
    "ok",
    "warn",
    "err",
    "muted",
    "selected_bg",
    "selected_fg",
)

TERMINAL_FILE_MANAGERS = ("yazi", "ranger", "lf", "nnn", "mc", "vifm")
GRAPHICAL_FILE_MANAGERS = (
    "strata",
    "dolphin",
    "thunar",
    "nautilus",
    "nemo",
    "pcmanfm-qt",
    "pcmanfm",
    "caja",
    "krusader",
)


@dataclass(frozen=True)
class GeneralConfig:
    default_view: str = "overview"
    refresh_interval: float = 0.0
    command_timeout: float = 2.0
    confirm_actions: bool = False


@dataclass(frozen=True)
class UiConfig:
    sidebar_width: int = 22
    show_footer_hints: bool = True
    mouse_support: bool = True


@dataclass(frozen=True)
class RefreshConfig:
    overview: float = 3.0
    compute: float = 2.0
    storage: float = 10.0
    network: float = 5.0
    devices: float = 5.0
    services: float = 5.0
    environment: float = 0.0
    places: float = 10.0
    sysconfig: float = 0.0
    settings: float = 0.0
    pause_refresh_when_unfocused_or_modal: bool = True

    @property
    def config(self) -> float:
        """Legacy alias for the category 9 ``sysconfig`` refresh interval."""
        return self.sysconfig


@dataclass(frozen=True)
class ThemeConfig:
    preset: str = "dark"
    border: str | None = None
    accent: str | None = None
    ok: str | None = None
    warn: str | None = None
    err: str | None = None
    muted: str | None = None
    selected_bg: str | None = None
    selected_fg: str | None = None


@dataclass(frozen=True)
class ComputeConfig:
    unit_system: str = "binary"
    temp_unit: str = "celsius"
    cpu_warn: float = 70.0
    cpu_crit: float = 90.0
    ram_warn: float = 75.0
    ram_crit: float = 90.0
    temp_warn: float = 70.0
    temp_crit: float = 85.0
    show_top_processes: bool = True
    top_processes_count: int = 5


@dataclass(frozen=True)
class StorageConfig:
    hide_loop_devices: bool = True
    hide_zram: bool = False
    excluded_fstypes: list[str] = field(default_factory=lambda: ["squashfs"])
    excluded_mountpoints: list[str] = field(default_factory=list)
    protected_mountpoints: list[str] = field(
        default_factory=lambda: ["/", "/boot", "/efi", "/home"]
    )
    usage_warn: float = 75.0
    usage_crit: float = 90.0
    file_manager: str = ""
    file_manager_terminal: bool = False


@dataclass(frozen=True)
class NetworkConfig:
    hide_loopback: bool = False
    hide_virtual: bool = False
    show_listening_ports: bool = True
    hide_localhost_ports: bool = False
    check_public_ip: bool = False
    connectivity_domain: str = "example.com"


@dataclass(frozen=True)
class DevicesConfig:
    hide_disconnected_bluetooth: bool = False


@dataclass(frozen=True)
class ServicesConfig:
    show_running: bool = True
    pinned_units: list[str] = field(default_factory=list)
    ignored_failed_units: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class EnvironmentConfig:
    extra_key_variables: list[str] = field(default_factory=list)
    mask_sensitive: bool = True
    sensitive_patterns: list[str] = field(
        default_factory=lambda: [
            "KEY",
            "SECRET",
            "TOKEN",
            "PASSWORD",
            "PASS",
            "AUTH",
            "CREDENTIAL",
        ]
    )
    unmasked_whitelist: list[str] = field(
        default_factory=lambda: [
            "SSH_AUTH_SOCK",
            "DBUS_SESSION_BUS_ADDRESS",
            "GPG_TTY",
        ]
    )


@dataclass(frozen=True)
class CustomPlace:
    name: str
    path: str


@dataclass(frozen=True)
class PlacesConfig:
    show_defaults: bool = True
    hide_missing: bool = False
    custom: list[CustomPlace] = field(default_factory=list)


@dataclass(frozen=True)
class SysConfigConfig:
    extra_paths: list[str] = field(default_factory=list)
    max_preview_bytes: int = 65536


@dataclass(frozen=True)
class AppConfig:
    general: GeneralConfig = field(default_factory=GeneralConfig)
    ui: UiConfig = field(default_factory=UiConfig)
    refresh: RefreshConfig = field(default_factory=RefreshConfig)
    theme: ThemeConfig = field(default_factory=ThemeConfig)
    compute: ComputeConfig = field(default_factory=ComputeConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    network: NetworkConfig = field(default_factory=NetworkConfig)
    devices: DevicesConfig = field(default_factory=DevicesConfig)
    services: ServicesConfig = field(default_factory=ServicesConfig)
    environment: EnvironmentConfig = field(default_factory=EnvironmentConfig)
    places: PlacesConfig = field(default_factory=PlacesConfig)
    sysconfig: SysConfigConfig = field(default_factory=SysConfigConfig)


# Backwards-compatible alias for modules that only need a bookmark entry.
PlaceConfig = CustomPlace


def resolve_config_path(explicit: str | Path | None = None) -> Path:
    """Resolve the config path using CLI, environment, XDG, then home fallbacks."""
    if explicit:
        return Path(explicit).expanduser()
    env_path = os.environ.get("HOMEBASE_CONFIG", "").strip()
    if env_path:
        return Path(env_path).expanduser()
    xdg_home = os.environ.get("XDG_CONFIG_HOME", "").strip()
    if xdg_home:
        return Path(xdg_home).expanduser() / "homebase" / "config.toml"
    return Path.home() / ".config" / "homebase" / "config.toml"


def detect_default_file_manager() -> tuple[str, bool]:
    """Detect an installed file manager, preferring terminal ones.

    Returns ``(command, is_terminal)``. When nothing is found, returns
    ``("", False)`` so callers fall back to ``xdg-open``.
    """
    for name in TERMINAL_FILE_MANAGERS:
        if shutil.which(name):
            return name, True
    for name in GRAPHICAL_FILE_MANAGERS:
        if shutil.which(name):
            return name, False
    return "", False


def view_id_for_name(name: str) -> int:
    """Map a configured default view name to its category index (1-10)."""
    return VIEW_IDS.get(str(name).strip().lower(), VIEW_IDS["overview"])


def _table(raw: dict[str, object], name: str, warnings: list[str]) -> dict[str, object]:
    value = raw.get(name)
    if value is None:
        return {}
    if not isinstance(value, dict):
        warnings.append(f"[{name}] must be a table; defaults used")
        return {}
    return value


def _read_str(
    table: dict[str, object],
    key: str,
    default: str,
    *,
    section: str,
    warnings: list[str],
    allowed: tuple[str, ...] | None = None,
    strip: bool = False,
    lowercase: bool = False,
) -> str:
    if key not in table:
        return default
    value = table[key]
    if not isinstance(value, str):
        warnings.append(f"[{section}] {key} must be a string; using default {default!r}")
        return default
    result = value.strip() if strip else value
    if lowercase:
        result = result.strip().lower()
    if allowed is not None and result.lower() not in allowed:
        options = ", ".join(allowed)
        warnings.append(
            f"[{section}] {key} must be one of: {options}; using default {default!r}"
        )
        return default
    return result


def _read_bool(
    table: dict[str, object],
    key: str,
    default: bool,
    *,
    section: str,
    warnings: list[str],
) -> bool:
    if key not in table:
        return default
    value = table[key]
    if not isinstance(value, bool):
        warnings.append(f"[{section}] {key} must be a boolean; using default {default!r}")
        return default
    return value


def _read_float(
    table: dict[str, object],
    key: str,
    default: float,
    *,
    section: str,
    warnings: list[str],
    minimum: float | None = None,
    maximum: float | None = None,
) -> float:
    if key not in table:
        return default
    value = table[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        warnings.append(f"[{section}] {key} must be a number; using default {default!r}")
        return default
    result = float(value)
    if not math.isfinite(result):
        warnings.append(f"[{section}] {key} must be finite; using default {default!r}")
        return default
    if minimum is not None and result < minimum:
        warnings.append(f"[{section}] {key} must be >= {minimum:g}; using default {default!r}")
        return default
    if maximum is not None and result > maximum:
        warnings.append(f"[{section}] {key} must be <= {maximum:g}; using default {default!r}")
        return default
    return result


def _read_int(
    table: dict[str, object],
    key: str,
    default: int,
    *,
    section: str,
    warnings: list[str],
    minimum: int | None = None,
    maximum: int | None = None,
) -> int:
    if key not in table:
        return default
    value = table[key]
    if isinstance(value, bool) or not isinstance(value, int):
        warnings.append(f"[{section}] {key} must be an integer; using default {default!r}")
        return default
    if minimum is not None and value < minimum:
        warnings.append(f"[{section}] {key} must be >= {minimum}; using default {default!r}")
        return default
    if maximum is not None and value > maximum:
        warnings.append(f"[{section}] {key} must be <= {maximum}; using default {default!r}")
        return default
    return value


def _read_refresh_interval(
    table: dict[str, object],
    key: str,
    default: float,
    *,
    section: str,
    warnings: list[str],
) -> float:
    """Read a refresh interval, clamping invalid or negative values to 0.0."""
    if key not in table:
        return default
    value = table[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        warnings.append(
            f"[{section}] {key} must be a number; using 0.0 (manual refresh)"
        )
        return 0.0
    result = float(value)
    if not math.isfinite(result) or result < 0.0:
        warnings.append(
            f"[{section}] {key} must be a finite number >= 0.0; using 0.0 (manual refresh)"
        )
        return 0.0
    return result


def _read_str_list(
    table: dict[str, object],
    key: str,
    default_factory: Callable[[], list[str]],
    *,
    section: str,
    warnings: list[str],
) -> list[str]:
    if key not in table:
        return list(default_factory())
    value = table[key]
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        warnings.append(
            f"[{section}] {key} must be an array of strings; using default values"
        )
        return list(default_factory())
    return [item.strip() for item in value if item.strip()]


def _parse_general(table: dict[str, object], warnings: list[str]) -> GeneralConfig:
    return GeneralConfig(
        default_view=_read_str(
            table,
            "default_view",
            "overview",
            section="general",
            warnings=warnings,
            allowed=VALID_VIEWS,
            lowercase=True,
        ),
        refresh_interval=_read_refresh_interval(
            table,
            "refresh_interval",
            0.0,
            section="general",
            warnings=warnings,
        ),
        command_timeout=_read_float(
            table,
            "command_timeout",
            2.0,
            section="general",
            warnings=warnings,
            minimum=0.1,
        ),
        confirm_actions=_read_bool(
            table,
            "confirm_actions",
            False,
            section="general",
            warnings=warnings,
        ),
    )


def _parse_ui(table: dict[str, object], warnings: list[str]) -> UiConfig:
    return UiConfig(
        sidebar_width=_read_int(
            table,
            "sidebar_width",
            22,
            section="ui",
            warnings=warnings,
            minimum=8,
            maximum=80,
        ),
        show_footer_hints=_read_bool(
            table,
            "show_footer_hints",
            True,
            section="ui",
            warnings=warnings,
        ),
        mouse_support=_read_bool(
            table,
            "mouse_support",
            True,
            section="ui",
            warnings=warnings,
        ),
    )


def _parse_refresh(table: dict[str, object], warnings: list[str]) -> RefreshConfig:
    defaults = RefreshConfig()
    if "sysconfig" in table:
        sysconfig = _read_refresh_interval(
            table,
            "sysconfig",
            defaults.sysconfig,
            section="refresh",
            warnings=warnings,
        )
    else:
        # Accept the pre-category-10 key name without emitting a warning.
        sysconfig = _read_refresh_interval(
            table,
            "config",
            defaults.sysconfig,
            section="refresh",
            warnings=warnings,
        )
    return RefreshConfig(
        overview=_read_refresh_interval(table, "overview", defaults.overview, section="refresh", warnings=warnings),
        compute=_read_refresh_interval(table, "compute", defaults.compute, section="refresh", warnings=warnings),
        storage=_read_refresh_interval(table, "storage", defaults.storage, section="refresh", warnings=warnings),
        network=_read_refresh_interval(table, "network", defaults.network, section="refresh", warnings=warnings),
        devices=_read_refresh_interval(table, "devices", defaults.devices, section="refresh", warnings=warnings),
        services=_read_refresh_interval(table, "services", defaults.services, section="refresh", warnings=warnings),
        environment=_read_refresh_interval(table, "environment", defaults.environment, section="refresh", warnings=warnings),
        places=_read_refresh_interval(table, "places", defaults.places, section="refresh", warnings=warnings),
        sysconfig=sysconfig,
        settings=_read_refresh_interval(table, "settings", defaults.settings, section="refresh", warnings=warnings),
        pause_refresh_when_unfocused_or_modal=_read_bool(
            table,
            "pause_refresh_when_unfocused_or_modal",
            True,
            section="refresh",
            warnings=warnings,
        ),
    )


def _parse_theme(table: dict[str, object], warnings: list[str]) -> ThemeConfig:
    preset = _read_str(
        table,
        "preset",
        "dark",
        section="theme",
        warnings=warnings,
        allowed=VALID_THEMES,
        lowercase=True,
    )
    overrides: dict[str, str] = {}
    for key in _THEME_OVERRIDE_KEYS:
        if key not in table:
            continue
        value = table[key]
        if not isinstance(value, str) or not value.strip():
            warnings.append(f"[theme] {key} must be a non-empty color string; ignored")
            continue
        overrides[key] = value.strip()
    return ThemeConfig(preset=preset, **overrides)


def _parse_compute(table: dict[str, object], warnings: list[str]) -> ComputeConfig:
    config = ComputeConfig(
        unit_system=_read_str(
            table,
            "unit_system",
            "binary",
            section="compute",
            warnings=warnings,
            allowed=VALID_UNIT_SYSTEMS,
            lowercase=True,
        ),
        temp_unit=_read_str(
            table,
            "temp_unit",
            "celsius",
            section="compute",
            warnings=warnings,
            allowed=VALID_TEMP_UNITS,
            lowercase=True,
        ),
        cpu_warn=_read_float(table, "cpu_warn", 70.0, section="compute", warnings=warnings, minimum=0.0, maximum=100.0),
        cpu_crit=_read_float(table, "cpu_crit", 90.0, section="compute", warnings=warnings, minimum=0.0, maximum=100.0),
        ram_warn=_read_float(table, "ram_warn", 75.0, section="compute", warnings=warnings, minimum=0.0, maximum=100.0),
        ram_crit=_read_float(table, "ram_crit", 90.0, section="compute", warnings=warnings, minimum=0.0, maximum=100.0),
        temp_warn=_read_float(table, "temp_warn", 70.0, section="compute", warnings=warnings, minimum=0.0, maximum=200.0),
        temp_crit=_read_float(table, "temp_crit", 85.0, section="compute", warnings=warnings, minimum=0.0, maximum=200.0),
        show_top_processes=_read_bool(
            table, "show_top_processes", True, section="compute", warnings=warnings
        ),
        top_processes_count=_read_int(
            table,
            "top_processes_count",
            5,
            section="compute",
            warnings=warnings,
            minimum=1,
            maximum=50,
        ),
    )
    for label, warn, crit in (
        ("cpu", config.cpu_warn, config.cpu_crit),
        ("ram", config.ram_warn, config.ram_crit),
        ("temp", config.temp_warn, config.temp_crit),
    ):
        if warn > crit:
            warnings.append(f"[compute] {label}_warn is greater than {label}_crit")
    return config


def _parse_storage(table: dict[str, object], warnings: list[str]) -> StorageConfig:
    config = StorageConfig(
        hide_loop_devices=_read_bool(
            table, "hide_loop_devices", True, section="storage", warnings=warnings
        ),
        hide_zram=_read_bool(
            table, "hide_zram", False, section="storage", warnings=warnings
        ),
        excluded_fstypes=_read_str_list(
            table,
            "excluded_fstypes",
            lambda: ["squashfs"],
            section="storage",
            warnings=warnings,
        ),
        excluded_mountpoints=_read_str_list(
            table,
            "excluded_mountpoints",
            lambda: [],
            section="storage",
            warnings=warnings,
        ),
        protected_mountpoints=_read_str_list(
            table,
            "protected_mountpoints",
            lambda: ["/", "/boot", "/efi", "/home"],
            section="storage",
            warnings=warnings,
        ),
        usage_warn=_read_float(
            table, "usage_warn", 75.0, section="storage", warnings=warnings, minimum=0.0, maximum=100.0
        ),
        usage_crit=_read_float(
            table, "usage_crit", 90.0, section="storage", warnings=warnings, minimum=0.0, maximum=100.0
        ),
        file_manager=_read_str(
            table, "file_manager", "", section="storage", warnings=warnings, strip=True
        ),
        file_manager_terminal=_read_bool(
            table,
            "file_manager_terminal",
            False,
            section="storage",
            warnings=warnings,
        ),
    )
    if config.usage_warn > config.usage_crit:
        warnings.append("[storage] usage_warn is greater than usage_crit")
    return config


def _parse_network(table: dict[str, object], warnings: list[str]) -> NetworkConfig:
    domain = _read_str(
        table,
        "connectivity_domain",
        "example.com",
        section="network",
        warnings=warnings,
        strip=True,
    )
    return NetworkConfig(
        hide_loopback=_read_bool(
            table, "hide_loopback", False, section="network", warnings=warnings
        ),
        hide_virtual=_read_bool(
            table, "hide_virtual", False, section="network", warnings=warnings
        ),
        show_listening_ports=_read_bool(
            table, "show_listening_ports", True, section="network", warnings=warnings
        ),
        hide_localhost_ports=_read_bool(
            table, "hide_localhost_ports", False, section="network", warnings=warnings
        ),
        check_public_ip=_read_bool(
            table, "check_public_ip", False, section="network", warnings=warnings
        ),
        connectivity_domain=domain or "example.com",
    )


def _parse_devices(table: dict[str, object], warnings: list[str]) -> DevicesConfig:
    return DevicesConfig(
        hide_disconnected_bluetooth=_read_bool(
            table,
            "hide_disconnected_bluetooth",
            False,
            section="devices",
            warnings=warnings,
        ),
    )


def _parse_services(table: dict[str, object], warnings: list[str]) -> ServicesConfig:
    return ServicesConfig(
        show_running=_read_bool(
            table, "show_running", True, section="services", warnings=warnings
        ),
        pinned_units=_read_str_list(
            table, "pinned_units", lambda: [], section="services", warnings=warnings
        ),
        ignored_failed_units=_read_str_list(
            table, "ignored_failed_units", lambda: [], section="services", warnings=warnings
        ),
    )


def _parse_environment(table: dict[str, object], warnings: list[str]) -> EnvironmentConfig:
    return EnvironmentConfig(
        extra_key_variables=_read_str_list(
            table, "extra_key_variables", lambda: [], section="environment", warnings=warnings
        ),
        mask_sensitive=_read_bool(
            table, "mask_sensitive", True, section="environment", warnings=warnings
        ),
        sensitive_patterns=_read_str_list(
            table,
            "sensitive_patterns",
            lambda: ["KEY", "SECRET", "TOKEN", "PASSWORD", "PASS", "AUTH", "CREDENTIAL"],
            section="environment",
            warnings=warnings,
        ),
        unmasked_whitelist=_read_str_list(
            table,
            "unmasked_whitelist",
            lambda: ["SSH_AUTH_SOCK", "DBUS_SESSION_BUS_ADDRESS", "GPG_TTY"],
            section="environment",
            warnings=warnings,
        ),
    )


def _parse_places(raw: dict[str, object], warnings: list[str]) -> PlacesConfig:
    table = _table(raw, "places", warnings)
    show_defaults = _read_bool(
        table, "show_defaults", True, section="places", warnings=warnings
    )
    hide_missing = _read_bool(
        table, "hide_missing", False, section="places", warnings=warnings
    )

    custom_raw = table.get("custom", [])
    custom: list[CustomPlace] = []
    if custom_raw is None:
        custom_raw = []
    if not isinstance(custom_raw, list):
        warnings.append("[places] custom must be an array of tables; ignored")
    else:
        for index, entry in enumerate(custom_raw, start=1):
            if not isinstance(entry, dict):
                warnings.append(f"[places.custom] entry #{index} must be a table; ignored")
                continue
            name = entry.get("name")
            path = entry.get("path")
            if not isinstance(name, str) or not name.strip():
                warnings.append(f"[places.custom] entry #{index} has no name; ignored")
                continue
            if not isinstance(path, str) or not path.strip():
                warnings.append(f"[places.custom] entry #{index} has no path; ignored")
                continue
            custom.append(CustomPlace(name=name.strip(), path=path.strip()))

    return PlacesConfig(show_defaults=show_defaults, hide_missing=hide_missing, custom=custom)


def _parse_sysconfig(table: dict[str, object], warnings: list[str]) -> SysConfigConfig:
    return SysConfigConfig(
        extra_paths=_read_str_list(
            table, "extra_paths", lambda: [], section="sysconfig", warnings=warnings
        ),
        max_preview_bytes=_read_int(
            table,
            "max_preview_bytes",
            65536,
            section="sysconfig",
            warnings=warnings,
            minimum=1024,
            maximum=10 * 1024 * 1024,
        ),
    )


def load_config(config_path: str | Path | None = None) -> tuple[AppConfig, str | None]:
    """Load configuration from TOML.

    Returns ``(AppConfig, warning)``. Missing files yield pure defaults with no
    warning. Syntax or field errors yield safe defaults (or partial overrides)
    plus a short warning suitable for the footer.
    """
    path = resolve_config_path(config_path)
    if not path.is_file():
        return AppConfig(), None

    try:
        with path.open("rb") as handle:
            raw = tomllib.load(handle)
    except OSError as exc:
        return AppConfig(), f"cannot read {path}: {exc}"
    except (tomllib.TOMLDecodeError, UnicodeDecodeError, ValueError) as exc:
        return AppConfig(), f"invalid TOML in {path}: {exc}"

    if not isinstance(raw, dict):
        return AppConfig(), f"invalid configuration in {path}: expected a TOML table"

    warnings: list[str] = []
    try:
        config = AppConfig(
            general=_parse_general(_table(raw, "general", warnings), warnings),
            ui=_parse_ui(_table(raw, "ui", warnings), warnings),
            refresh=_parse_refresh(_table(raw, "refresh", warnings), warnings),
            theme=_parse_theme(_table(raw, "theme", warnings), warnings),
            compute=_parse_compute(_table(raw, "compute", warnings), warnings),
            storage=_parse_storage(_table(raw, "storage", warnings), warnings),
            network=_parse_network(_table(raw, "network", warnings), warnings),
            devices=_parse_devices(_table(raw, "devices", warnings), warnings),
            services=_parse_services(_table(raw, "services", warnings), warnings),
            environment=_parse_environment(_table(raw, "environment", warnings), warnings),
            places=_parse_places(raw, warnings),
            sysconfig=_parse_sysconfig(_table(raw, "sysconfig", warnings), warnings),
        )
    except Exception as exc:  # defensive: never let configuration kill startup
        return AppConfig(), f"invalid configuration in {path}: {exc}"

    warning = _summarize_warnings(warnings)
    return config, warning


def _summarize_warnings(warnings: list[str], *, shown: int = 2, limit: int = 240) -> str | None:
    """Condense validation warnings into one short footer-friendly message."""
    if not warnings:
        return None
    suffix = f" (+{len(warnings) - shown} more)" if len(warnings) > shown else ""
    summary = "; ".join(warnings[:shown])
    budget = limit - len(suffix)
    if len(summary) > budget:
        summary = summary[: budget - 1].rstrip() + "…"
    return summary + suffix


def config_signature(path: str | Path) -> tuple[int, int] | None:
    """Return a lightweight ``(mtime_ns, size)`` signature for change detection."""
    try:
        stat = Path(path).expanduser().stat()
    except OSError:
        return None
    return (stat.st_mtime_ns, stat.st_size)


def has_config_changed(
    path: str | Path,
    last_sig: tuple[int, int] | None,
) -> bool:
    """Return True when the config file differs from the stored signature."""
    return config_signature(path) != last_sig


def validate_config_file(path: str | Path) -> str | None:
    """Return a short error message when the file cannot be parsed as TOML."""
    target = Path(path).expanduser()
    try:
        with target.open("rb") as handle:
            tomllib.load(handle)
    except OSError as exc:
        return f"cannot read {target}: {exc}"
    except (tomllib.TOMLDecodeError, UnicodeDecodeError, ValueError) as exc:
        return f"invalid TOML in {target}: {exc}"
    return None


def _format_toml_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_format_toml_value(item) for item in value) + "]"
    raise TypeError(f"unsupported TOML value: {value!r}")


_SECTION_LINE_RE = re.compile(r"^\s*\[\[?(?P<name>[^\[\]]+?)\]\]?\s*(?:#.*)?$")
_KEY_LINE_RE = re.compile(
    r"^(?P<indent>\s*)(?P<key>[A-Za-z0-9_-]+)\s*=\s*"
    r"(?P<value>.*?)(?P<comment>\s+#.*)?(?P<newline>\r?\n)?$"
)


def _update_toml_text(text: str, updates: dict[tuple[str, str], Any]) -> str:
    lines = text.splitlines(keepends=True)
    for (section, key), value in updates.items():
        section_start: int | None = None
        section_end = len(lines)
        for index, line in enumerate(lines):
            match = _SECTION_LINE_RE.match(line)
            if match is None:
                continue
            name = match.group("name").strip()
            if section_start is None:
                if name == section:
                    section_start = index
                continue
            section_end = index
            break

        if value is None:
            if section_start is not None:
                for index in range(section_start + 1, section_end):
                    match = _KEY_LINE_RE.match(lines[index])
                    if match is not None and match.group("key") == key:
                        del lines[index]
                        break
            continue

        formatted = _format_toml_value(value)

        if section_start is None:
            if lines and not lines[-1].endswith(("\n", "\r")):
                lines[-1] += "\n"
            if lines and lines[-1].strip():
                lines.append("\n")
            lines.append(f"[{section}]\n")
            lines.append(f"{key} = {formatted}\n")
            continue

        replaced = False
        for index in range(section_start + 1, section_end):
            match = _KEY_LINE_RE.match(lines[index])
            if match is None or match.group("key") != key:
                continue
            newline = match.group("newline") or ""
            comment = match.group("comment") or ""
            lines[index] = (
                f'{match.group("indent")}{key} = {formatted}{comment}{newline}'
            )
            replaced = True
            break

        if not replaced:
            header = lines[section_start]
            if not header.endswith(("\n", "\r")):
                lines[section_start] = header + "\n"
            lines.insert(section_start + 1, f"{key} = {formatted}\n")
    return "".join(lines)


def update_config_values(
    config_path: str | Path,
    updates: dict[tuple[str, str], Any],
) -> tuple[bool, str]:
    """Update scalar TOML keys in place while preserving comments and tables."""
    path = Path(config_path).expanduser()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file():
            text = path.read_text(encoding="utf-8")
        else:
            text = render_default_config()
        updated = _update_toml_text(text, updates)
        path.write_text(updated, encoding="utf-8")
    except (OSError, UnicodeDecodeError, ValueError, TypeError) as exc:
        return False, f"cannot write {path}: {exc}"
    return True, str(path)


def _update_custom_places_text(text: str, places: list[CustomPlace]) -> str:
    """Replace ``[[places.custom]]`` blocks while preserving the rest of the file."""
    lines = text.splitlines(keepends=True)

    cleaned: list[str] = []
    skipping_custom = False
    for line in lines:
        match = _SECTION_LINE_RE.match(line)
        if match is not None:
            name = match.group("name").strip()
            if name == "places.custom":
                skipping_custom = True
                continue
            skipping_custom = False
        if not skipping_custom:
            cleaned.append(line)
    lines = cleaned

    section_start: int | None = None
    section_end = len(lines)
    for index, line in enumerate(lines):
        match = _SECTION_LINE_RE.match(line)
        if match is None:
            continue
        name = match.group("name").strip()
        if section_start is None:
            if name == "places":
                section_start = index
            continue
        section_end = index
        break

    blocks: list[str] = []
    for place in places:
        blocks.append("[[places.custom]]\n")
        blocks.append(f"name = {_format_toml_value(place.name)}\n")
        blocks.append(f"path = {_format_toml_value(place.path)}\n")
        blocks.append("\n")

    if section_start is None:
        if not blocks:
            return "".join(lines)
        if lines and not lines[-1].endswith(("\n", "\r")):
            lines[-1] += "\n"
        if lines and lines[-1].strip():
            lines.append("\n")
        lines.append("[places]\n")
        lines.extend(blocks)
        return "".join(lines)

    if not blocks:
        return "".join(lines)

    insert_at = section_end
    prefix: list[str] = []
    if insert_at > 0 and lines[insert_at - 1].strip():
        prefix.append("\n")
    suffix: list[str] = ["\n"] if insert_at < len(lines) else []
    lines[insert_at:insert_at] = [*prefix, *blocks, *suffix]
    return "".join(lines)


def update_custom_places(
    config_path: str | Path,
    places: list[CustomPlace],
) -> tuple[bool, str]:
    """Persist ``[[places.custom]]`` bookmarks without losing comments."""
    path = Path(config_path).expanduser()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file():
            text = path.read_text(encoding="utf-8")
        else:
            text = render_default_config()
        path.write_text(_update_custom_places_text(text, places), encoding="utf-8")
    except (OSError, UnicodeDecodeError, ValueError, TypeError) as exc:
        return False, f"cannot write {path}: {exc}"
    return True, str(path)


def render_default_config() -> str:
    """Return a fully commented default ``config.toml`` template."""
    file_manager, file_manager_terminal = detect_default_file_manager()
    return f"""# homebase configuration
# Location: ~/.config/homebase/config.toml
# Regenerate with: homebase --print-config > config.toml
# Every key is optional; omitted keys keep the defaults shown here.

[general]
# overview | compute | storage | network | devices | services | environment | places | config | settings
default_view = "overview"
# 0 = use the per-category [refresh] values; > 0 = override every category with this interval
refresh_interval = 0.0
# Timeout for external system commands, in seconds (must be >= 0.1)
command_timeout = 2.0
# Ask for confirmation before unmounting volumes or powering off drives
confirm_actions = false

[ui]
# Sidebar width in columns (integer 8-80)
sidebar_width = 22
# Show the contextual shortcut hints in the footer
show_footer_hints = true
# Enable mouse clicks and wheel scrolling in the TUI
mouse_support = true

[refresh]
# Per-category automatic refresh interval in seconds (0 = manual refresh only).
# Category mapping: 1 overview, 2 compute, 3 storage, 4 network, 5 devices,
# 6 services, 7 environment, 8 places, 9 sysconfig/config, 10 settings.
# general.refresh_interval > 0 overrides every value below.
overview = 3.0
compute = 2.0
storage = 10.0
network = 5.0
devices = 5.0
services = 5.0
environment = 0.0
places = 10.0
# Category 9 (Config) refresh interval
sysconfig = 0.0
# Category 10 (Settings) refresh interval
settings = 0.0
# Pause automatic refreshes while a modal, the / filter bar, or a Settings input is open
pause_refresh_when_unfocused_or_modal = true

[theme]
# dark | solarized | light | catppuccin | tokyo-night | nord | gruvbox | dracula
# Switch live inside the TUI with: t, or from Category 10 (Settings)
preset = "dark"
# Optional color overrides (urwid color names, e.g. "light cyan", "dark red")
# Leave a key deleted (or empty in Settings) to use the preset color.
# border = "dark cyan"
# accent = "light cyan"
# ok = "light green"
# warn = "yellow"
# err = "light red"
# muted = "dark gray"
# selected_bg = "light gray"
# selected_fg = "black"

[compute]
# binary = GiB/MiB, decimal = GB/MB
unit_system = "binary"
# celsius | fahrenheit
temp_unit = "celsius"
# Warning / critical thresholds in percent (0-100). *_warn must be <= *_crit.
cpu_warn = 70.0
cpu_crit = 90.0
ram_warn = 75.0
ram_crit = 90.0
# Warning / critical temperature thresholds in degrees Celsius (0-200)
temp_warn = 70.0
temp_crit = 85.0
# Show the Top CPU / Top Memory process tables
show_top_processes = true
# Number of processes to show in each Top Processes table (integer 1-50)
top_processes_count = 5

[storage]
# Hide loop devices and zram block devices
hide_loop_devices = true
hide_zram = false
# Filesystem types and mountpoints to exclude from the Storage view
excluded_fstypes = ["squashfs"]
excluded_mountpoints = []
# Mountpoints that must never be unmounted from the TUI
protected_mountpoints = ["/", "/boot", "/efi", "/home"]
# Warning / critical usage thresholds in percent (0-100). usage_warn must be <= usage_crit.
usage_warn = 75.0
usage_crit = 90.0
# Empty = xdg-open; otherwise a command, e.g. "thunar" or "dolphin"
file_manager = "{file_manager}"
# false = graphical file manager (launched silently in the background)
# true = terminal file manager (yazi, ranger, lf, mc, nnn) run in this terminal
file_manager_terminal = {"true" if file_manager_terminal else "false"}

[network]
hide_loopback = false
# Hide veth*, docker*, virbr*, and br-* interfaces
hide_virtual = false
# Show the listening TCP/UDP ports table
show_listening_ports = true
# Hide services bound only to 127.0.0.1 / ::1
hide_localhost_ports = false
# On-demand connectivity diagnostics may query a public IP service
check_public_ip = false
# Domain resolved by the on-demand connectivity diagnostics (n)
connectivity_domain = "example.com"

[devices]
# Hide Bluetooth devices that are neither connected nor paired
hide_disconnected_bluetooth = false

[services]
# Show the running services table
show_running = true
# Pinned units are listed first
pinned_units = []
# Failed units matching these names are ignored
ignored_failed_units = []

[environment]
# Extra variable names to show in Key Environment Variables
extra_key_variables = []
# Mask values whose variable names match sensitive_patterns
mask_sensitive = true
sensitive_patterns = ["KEY", "SECRET", "TOKEN", "PASSWORD", "PASS", "AUTH", "CREDENTIAL"]
# Variables that are always shown unmasked
unmasked_whitelist = ["SSH_AUTH_SOCK", "DBUS_SESSION_BUS_ADDRESS", "GPG_TTY"]

[places]
# Show the built-in XDG / system places
show_defaults = true
# Hide places whose directory does not exist
hide_missing = false

# Add custom bookmarks by uncommenting the block below:
# [[places.custom]]
# name = "Projects"
# path = "~/projects"
#
# [[places.custom]]
# name = "Notes"
# path = "~/Documents/notes"

[sysconfig]
# Extra configuration files to list in the Config view (supports ~ expansion)
extra_paths = []
# Maximum number of bytes read for the read-only file preview modal (1024-10485760)
max_preview_bytes = 65536
"""


def write_default_config(path: Path, force: bool = False) -> bool:
    """Write the generated default config to ``path``.

    Creates parent directories as needed. Returns ``True`` when the file was
    written, ``False`` when it already exists and ``force`` is not set.
    Raises :class:`OSError` when the file cannot be written.
    """
    if path.is_file() and not force:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_default_config(), encoding="utf-8")
    return True


_SECTION_HEADER_RE = re.compile(r"^\[\s*([^\]]+?)\s*\]")
_PRESET_LINE_RE = re.compile(
    r'^(?P<indent>\s*)preset\s*=\s*(?P<quote>["\']).*?(?P=quote)'
    r"(?P<rest>\s*(?:#.*)?)(?P<newline>\r?\n)?$"
)


def _default_config_with_preset(preset: str) -> str:
    """Return the fully commented default config with ``preset`` selected."""
    return re.sub(
        r'(?m)^(\s*preset\s*=\s*)"[^"]*"',
        lambda match: f'{match.group(1)}"{preset}"',
        render_default_config(),
        count=1,
    )


def _update_theme_preset_text(text: str, preset: str) -> str:
    """Update only the ``preset`` value in the ``[theme]`` table."""
    lines = text.splitlines(keepends=True)
    section: str | None = None
    theme_header: int | None = None

    for index, line in enumerate(lines):
        header_match = _SECTION_HEADER_RE.match(line.strip())
        if header_match is not None:
            section = header_match.group(1).strip()
            if section == "theme":
                theme_header = index
            continue
        if section != "theme":
            continue
        preset_match = _PRESET_LINE_RE.match(line)
        if preset_match is not None:
            lines[index] = (
                f'{preset_match.group("indent")}preset = "{preset}"'
                f'{preset_match.group("rest")}{preset_match.group("newline") or ""}'
            )
            return "".join(lines)

    if theme_header is not None:
        if not lines[theme_header].endswith(("\n", "\r")):
            lines[theme_header] += "\n"
        lines.insert(theme_header + 1, f'preset = "{preset}"\n')
        return "".join(lines)

    updated = text
    if updated and not updated.endswith("\n"):
        updated += "\n"
    if updated and not updated.endswith("\n\n"):
        updated += "\n"
    return f'{updated}[theme]\npreset = "{preset}"\n'


def save_theme_preset(
    config_path: str | Path,
    preset: str,
) -> tuple[bool, str]:
    """Persist a theme preset in ``config.toml`` without losing user settings.

    Existing comments and unrelated keys are preserved. When the file does not
    exist yet, the commented default template is written with ``preset``
    selected. Returns ``(success, message)`` so the TUI can show a short footer
    warning instead of crashing on permission or IO errors.
    """
    normalized = str(preset).strip().lower()
    if normalized not in VALID_THEMES:
        return False, f"unknown theme preset: {preset!r}"

    path = Path(config_path).expanduser()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            updated = _update_theme_preset_text(text, normalized)
        else:
            updated = _default_config_with_preset(normalized)
        path.write_text(updated, encoding="utf-8")
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return False, f"cannot write {path}: {exc}"
    return True, str(path)
