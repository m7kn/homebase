"""Runtime environment, OS identity, and tooling collector."""

import os
import sys

from homebase.core import system_info
from homebase.models import EnvironmentInfo


def get_environment_data() -> EnvironmentInfo:
    """Collect OS/kernel identity, uptime, desktop session, tooling, and PATH."""
    host = system_info.get_host_info()
    path_raw = os.environ.get("PATH", "")
    path_entries = tuple(p for p in path_raw.split(os.pathsep) if p)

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
        path_entries=path_entries,
    )
