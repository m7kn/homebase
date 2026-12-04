"""Systemd service state, unit health, and container runtime collector."""

import json
import os
from pathlib import Path
from typing import Literal

from homebase.config import ServicesConfig
from homebase.core.runner import check_tool, run_command, run_json
from homebase.models import (
    ActionResult,
    ContainerInfo,
    CronEntry,
    ScheduledTasks,
    ScheduledTimer,
    ServicesInfo,
    SystemdUnit,
)

ServiceScope = Literal["system", "user"]
ContainerAction = Literal["start", "stop", "restart"]


def _scope_args(scope: str) -> list[str]:
    return ["--user"] if scope == "user" else []


def _get_systemd_state(scope: str = "system") -> str:
    res = run_command(["systemctl", *_scope_args(scope), "is-system-running"])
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


def _query_units(
    state: str,
    *,
    unit_type: str | None = None,
    scope: str = "system",
) -> tuple[SystemdUnit, ...]:
    """Query systemd units for a given state, using JSON with a plain fallback."""
    common = [f"--type={unit_type}"] if unit_type else []
    scope_args = _scope_args(scope)
    data, res = run_json(
        [
            "systemctl",
            *scope_args,
            "list-units",
            *common,
            f"--state={state}",
            "--output=json",
            "--no-pager",
        ]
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
            *scope_args,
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


def _get_failed_units(ignored: list[str], scope: str = "system") -> tuple[SystemdUnit, ...]:
    ignored_set = {name.strip() for name in ignored if name.strip()}
    units = _query_units("failed", scope=scope)
    if not ignored_set:
        return units
    return tuple(unit for unit in units if unit.name not in ignored_set)


def _sort_with_pinned(units: tuple[SystemdUnit, ...], pinned: list[str]) -> tuple[SystemdUnit, ...]:
    by_name = {unit.name: unit for unit in units}
    ordered: list[SystemdUnit] = []
    used: set[str] = set()
    for name in pinned:
        unit = by_name.get(name.strip())
        if unit is not None and unit.name not in used:
            ordered.append(unit)
            used.add(unit.name)
    ordered.extend(sorted((u for u in units if u.name not in used), key=lambda u: u.name))
    return tuple(ordered)


def _get_running_services(pinned: list[str], scope: str = "system") -> tuple[SystemdUnit, ...]:
    return _sort_with_pinned(_query_units("running", unit_type="service", scope=scope), pinned)


def _timers_from_json(data: list[object], scope: str) -> tuple[ScheduledTimer, ...]:
    timers: list[ScheduledTimer] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        unit = str(item.get("unit") or "")
        if not unit:
            continue
        timers.append(
            ScheduledTimer(
                unit=unit,
                next_run=str(item.get("next") or "—"),
                last_run=str(item.get("last") or "—"),
                activates=str(item.get("activates") or "—"),
                scope=scope,
            )
        )
    return tuple(timers)


def get_scheduled_timers(scope: str = "system") -> tuple[ScheduledTimer, ...]:
    """Collect systemd timers through ``systemctl list-timers`` JSON output."""
    if not check_tool("systemctl"):
        return ()
    data, res = run_json(
        [
            "systemctl",
            *_scope_args(scope),
            "list-timers",
            "--all",
            "--no-pager",
            "--output=json",
        ]
    )
    if isinstance(data, list):
        return _timers_from_json(data, scope)
    if not res.ok:
        return ()
    return ()


def _parse_cron_line(line: str, source: str) -> CronEntry | None:
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return None
    if "=" in stripped.split(None, 1)[0]:
        return None

    fields = stripped.split()
    if not fields:
        return None
    if fields[0].startswith("@"):
        schedule = fields[0]
        command = " ".join(fields[1:])
    elif source.startswith("/etc/cron.d/") or source == "/etc/crontab":
        if len(fields) < 7:
            return None
        schedule = " ".join(fields[:6])
        command = " ".join(fields[6:])
    else:
        if len(fields) < 6:
            return None
        schedule = " ".join(fields[:5])
        command = " ".join(fields[5:])
    if not command:
        return None
    return CronEntry(schedule=schedule, command=command, source=source)


def _cron_entries() -> tuple[CronEntry, ...]:
    entries: list[CronEntry] = []

    user_res = run_command(["crontab", "-l"])
    if user_res.ok and user_res.stdout.strip():
        for line in user_res.stdout.splitlines():
            entry = _parse_cron_line(line, "user crontab")
            if entry is not None:
                entries.append(entry)

    system_sources = [Path("/etc/crontab")]
    cron_d = Path("/etc/cron.d")
    if cron_d.is_dir():
        try:
            system_sources.extend(sorted(cron_d.iterdir()))
        except OSError:
            pass

    for source_path in system_sources:
        try:
            if not source_path.is_file() or not os.access(source_path, os.R_OK):
                continue
            text = source_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for line in text.splitlines():
            entry = _parse_cron_line(line, str(source_path))
            if entry is not None:
                entries.append(entry)
    return tuple(entries)


def get_scheduled_tasks(scope: str = "system") -> ScheduledTasks:
    """Collect systemd timers and readable cron entries."""
    return ScheduledTasks(
        timers=get_scheduled_timers(scope),
        cron=_cron_entries(),
        scope=scope,
    )


def detect_container_runtime() -> str | None:
    """Return the first available container runtime executable."""
    for tool in ("docker", "podman"):
        if check_tool(tool):
            return tool
    return None


def _normalize_container(entry: dict[str, object], runtime: str) -> ContainerInfo | None:
    name = entry.get("Names") or entry.get("Name") or ""
    if isinstance(name, list):
        name = name[0] if name else ""
    container_id = str(entry.get("ID") or entry.get("Id") or "")[:12]
    if not name and not container_id:
        return None
    ports = entry.get("Ports")
    if isinstance(ports, list):
        ports_text = ", ".join(str(item) for item in ports)
    else:
        ports_text = str(ports or "")
    return ContainerInfo(
        id=container_id,
        name=str(name or container_id),
        image=str(entry.get("Image") or ""),
        state=str(entry.get("State") or ""),
        status=str(entry.get("Status") or ""),
        ports=ports_text,
        runtime=runtime,
    )


def get_containers() -> tuple[str | None, tuple[ContainerInfo, ...]]:
    """Collect Docker/Podman containers via ``ps -a --format json``."""
    runtime = detect_container_runtime()
    if runtime is None:
        return None, ()
    res = run_command([runtime, "ps", "-a", "--format", "json"])
    if not res.ok or not res.stdout.strip():
        return runtime, ()

    entries: list[object] = []
    try:
        parsed = json.loads(res.stdout)
    except (json.JSONDecodeError, ValueError):
        for line in res.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except (json.JSONDecodeError, ValueError):
                continue
    else:
        entries = parsed if isinstance(parsed, list) else [parsed]

    containers: list[ContainerInfo] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        normalized = _normalize_container(entry, runtime)
        if normalized is not None:
            containers.append(normalized)
    return runtime, tuple(containers)


def get_container_logs(name: str, tail: int = 100) -> str:
    """Fetch recent container logs through the detected runtime."""
    runtime = detect_container_runtime()
    if runtime is None:
        return "No Docker or Podman runtime detected."
    res = run_command([runtime, "logs", "--tail", str(tail), name])
    output = res.stdout.strip() or res.stderr.strip() or res.error
    return output or f"No logs available for {name}"


def container_action(name: str, action: ContainerAction) -> ActionResult:
    """Start, stop, or restart a container."""
    if action not in ("start", "stop", "restart"):
        return ActionResult(success=False, message=f"Unknown container action: {action}")
    runtime = detect_container_runtime()
    if runtime is None:
        return ActionResult(success=False, message="No Docker or Podman runtime detected")
    res = run_command([runtime, action, name])
    if res.ok:
        return ActionResult(success=True, message=name)
    return ActionResult(success=False, message=res.error or f"Failed to {action} {name}")


def get_services_data(
    config: ServicesConfig | None = None,
    *,
    scope: ServiceScope = "system",
) -> ServicesInfo:
    """Collect systemd state, failed units, running services, and containers."""
    filters = config if config is not None else ServicesConfig()
    running = _get_running_services(filters.pinned_units, scope) if filters.show_running else ()
    runtime, containers = get_containers()
    return ServicesInfo(
        system_state=_get_systemd_state(scope),
        failed_units=_get_failed_units(filters.ignored_failed_units, scope),
        running_services=running,
        scope=scope,
        containers=containers,
        container_runtime=runtime,
    )


def collect_services(
    scope: ServiceScope = "system",
    *,
    config: ServicesConfig | None = None,
) -> ServicesInfo:
    """Collect systemd data for a system or user scope."""
    return get_services_data(config, scope=scope)


def get_unit_status(unit_name: str, scope: ServiceScope = "system") -> str:
    """Fetch detailed status and recent journal lines for a systemd unit."""
    res = run_command(
        ["systemctl", *_scope_args(scope), "status", unit_name, "-n", "20", "--no-pager"]
    )
    output = res.stdout.strip() or res.stderr.strip() or res.error
    return output or f"No status available for {unit_name}"
