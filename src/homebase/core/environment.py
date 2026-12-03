"""Runtime environment, OS identity, and tooling collector."""

import os
import sys

from homebase.core import system_info
from homebase.models import EnvironmentInfo

_MISSING = "—"
_MASK = "••••••••"

_ALWAYS_KEY_VARIABLES: tuple[str, ...] = (
    "LANG",
    "LC_ALL",
    "TZ",
    "WAYLAND_DISPLAY",
    "DISPLAY",
    "TERM",
    "COLORTERM",
    "XDG_CONFIG_HOME",
    "XDG_DATA_HOME",
    "XDG_CACHE_HOME",
    "XDG_RUNTIME_DIR",
)

_OPTIONAL_KEY_VARIABLES: tuple[str, ...] = (
    "VIRTUAL_ENV",
    "CONDA_DEFAULT_ENV",
    "CARGO_HOME",
    "RUSTUP_HOME",
    "GOPATH",
    "JAVA_HOME",
    "ANDROID_HOME",
    "ANDROID_SDK_ROOT",
    "CUDA_HOME",
    "OLLAMA_HOST",
)

_SENSITIVE_MARKERS: tuple[str, ...] = (
    "KEY",
    "SECRET",
    "TOKEN",
    "PASSWORD",
    "PASS",
    "AUTH",
    "CREDENTIAL",
)


def _is_sensitive(name: str) -> bool:
    """Return True when a variable name looks like it holds a secret."""
    upper = name.upper()
    return any(marker in upper for marker in _SENSITIVE_MARKERS)


def _collect_key_variables() -> list[tuple[str, str]]:
    """Return always-present key variables first, then optional ones that are set."""
    items: list[tuple[str, str]] = [
        (name, os.environ.get(name) or _MISSING) for name in _ALWAYS_KEY_VARIABLES
    ]
    for name in _OPTIONAL_KEY_VARIABLES:
        value = os.environ.get(name)
        if value:
            items.append((name, value))
    return items


def _collect_path_entries() -> list[tuple[str, bool]]:
    """Split PATH and flag each entry according to whether the directory exists."""
    path_raw = os.environ.get("PATH", "")
    return [
        (entry, os.path.isdir(entry))
        for entry in path_raw.split(os.pathsep)
        if entry
    ]


def _collect_all_variables() -> list[tuple[str, str]]:
    """Return every variable sorted by name, masking sensitive values, PATH excluded."""
    items: list[tuple[str, str]] = []
    for name in sorted(os.environ):
        if name == "PATH":
            continue
        value = os.environ[name]
        items.append((name, _MASK if _is_sensitive(name) else value))
    return items


def get_environment_data() -> EnvironmentInfo:
    """Collect OS/kernel identity, uptime, desktop session, tooling, and environment."""
    host = system_info.get_host_info()
    path_entries = _collect_path_entries()

    return EnvironmentInfo(
        os_name=host.os_name,
        kernel=host.kernel,
        uptime_seconds=host.uptime_seconds,
        desktop=os.environ.get("XDG_CURRENT_DESKTOP") or os.environ.get("DESKTOP_SESSION") or "unknown",
        session_type=os.environ.get("XDG_SESSION_TYPE") or "tty",
        shell=os.environ.get("SHELL") or "/bin/bash",
        editor=os.environ.get("EDITOR") or os.environ.get("VISUAL") or "none",
        terminal=os.environ.get("TERMINAL") or os.environ.get("TERM") or "unknown",
        python_version=sys.version.split()[0],
        key_variables=_collect_key_variables(),
        path_entries=path_entries,
        all_variables=_collect_all_variables(),
    )
