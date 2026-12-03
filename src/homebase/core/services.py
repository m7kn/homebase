"""Systemd service state and unit health collector."""

from homebase.core.runner import run_command, run_json
from homebase.models import ServicesInfo, SystemdUnit


def _get_systemd_state() -> str:
    res = run_command(["systemctl", "is-system-running"])
    out = res.stdout.strip()
    if out:
        return out
    if res.tool_missing:
        return "unavailable"
    return "offline"


def _units_from_json(data: list[object]) -> tuple[SystemdUnit, ...]:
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


def _units_from_plain(stdout: str) -> tuple[SystemdUnit, ...]:
    units: list[SystemdUnit] = []
    for line in stdout.splitlines():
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


def _query_units(state: str, *, unit_type: str | None = None) -> tuple[SystemdUnit, ...]:
    """Query systemd units for a given state, using JSON with a plain fallback."""
    common = [f"--type={unit_type}"] if unit_type else []
    data, res = run_json(
        ["systemctl", "list-units", *common, f"--state={state}", "--output=json", "--no-pager"]
    )
    if isinstance(data, list):
        return _units_from_json(data)

    if res.tool_missing:
        return ()

    # If systemd isn't PID 1 / D-Bus is unavailable, avoid fallback spam
    stderr_lower = res.stderr.lower()
    if "not been booted with systemd" in stderr_lower or "failed to connect" in stderr_lower:
        return ()

    # Fallback for older systemd versions without --output=json
    plain_res = run_command(
        [
            "systemctl",
            "list-units",
            *common,
            f"--state={state}",
            "--plain",
            "--no-legend",
            "--no-pager",
        ]
    )
    if not plain_res.ok or not plain_res.stdout.strip():
        return ()
    return _units_from_plain(plain_res.stdout)


def _get_failed_units() -> tuple[SystemdUnit, ...]:
    return _query_units("failed")


def _get_running_services() -> tuple[SystemdUnit, ...]:
    return tuple(sorted(_query_units("running", unit_type="service"), key=lambda u: u.name))


def get_services_data() -> ServicesInfo:
    """Collect systemd state, failed units, and running services."""
    return ServicesInfo(
        system_state=_get_systemd_state(),
        failed_units=_get_failed_units(),
        running_services=_get_running_services(),
    )


def get_unit_status(unit_name: str) -> str:
    """Fetch detailed status and recent journal lines for a systemd unit."""
    res = run_command(["systemctl", "status", unit_name, "-n", "20", "--no-pager"])
    output = res.stdout.strip() or res.stderr.strip() or res.error
    return output or f"No status available for {unit_name}"
