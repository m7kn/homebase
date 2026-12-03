"""Environment variables and systemd service health collector."""

import os
import sys

from homebase.core.runner import run_command, run_json
from homebase.models import SystemData, SystemdUnit


def _get_systemd_state() -> str:
    res = run_command(["systemctl", "is-system-running"])
    out = res.stdout.strip()
    if out:
        return out
    if res.tool_missing:
        return "unavailable"
    return "offline"


def _get_failed_units() -> tuple[SystemdUnit, ...]:
    data, res = run_json(
        ["systemctl", "list-units", "--state=failed", "--output=json", "--no-pager"]
    )
    if isinstance(data, list):
        units: list[SystemdUnit] = []
        for item in data:
            if not isinstance(item, dict):
                continue
            name = str(item.get("unit") or "")
            if not name:
                continue
            units.append(
                SystemdUnit(
                    name=name,
                    load_state=str(item.get("load") or ""),
                    active_state=str(item.get("active") or ""),
                    sub_state=str(item.get("sub") or ""),
                    description=str(item.get("description") or ""),
                )
            )
        return tuple(units)

    if res.tool_missing:
        return ()

    # If systemd isn't PID 1 / D-Bus is unavailable, avoid fallback spam
    stderr_lower = res.stderr.lower()
    if "not been booted with systemd" in stderr_lower or "failed to connect" in stderr_lower:
        return ()

    # Fallback for older systemd versions without --output=json
    plain_res = run_command(
        ["systemctl", "list-units", "--state=failed", "--plain", "--no-legend", "--no-pager"]
    )
    if not plain_res.ok or not plain_res.stdout.strip():
        return ()

    units = []
    for line in plain_res.stdout.splitlines():
        parts = line.strip().split(None, 4)
        if len(parts) >= 4:
            units.append(
                SystemdUnit(
                    name=parts[0],
                    load_state=parts[1],
                    active_state=parts[2],
                    sub_state=parts[3],
                    description=parts[4] if len(parts) > 4 else "",
                )
            )
    return tuple(units)


def get_system_data() -> SystemData:
    """Collect desktop environment, tooling variables, and systemd unit health."""
    path_raw = os.environ.get("PATH", "")
    path_entries = tuple(p for p in path_raw.split(os.pathsep) if p)

    return SystemData(
        desktop=os.environ.get("XDG_CURRENT_DESKTOP") or os.environ.get("DESKTOP_SESSION") or "unknown",
        session_type=os.environ.get("XDG_SESSION_TYPE") or "tty",
        shell=os.environ.get("SHELL") or "/bin/bash",
        editor=os.environ.get("EDITOR") or os.environ.get("VISUAL") or "none",
        terminal=os.environ.get("TERMINAL") or os.environ.get("TERM") or "unknown",
        python_version=sys.version.split()[0],
        path_entries=path_entries,
        system_state=_get_systemd_state(),
        failed_units=_get_failed_units(),
    )


def get_unit_status(unit_name: str) -> str:
    """Fetch detailed status and recent journal lines for a systemd unit."""
    res = run_command(["systemctl", "status", unit_name, "-n", "20", "--no-pager"])
    output = res.stdout.strip() or res.stderr.strip() or res.error
    return output or f"No status available for {unit_name}"
