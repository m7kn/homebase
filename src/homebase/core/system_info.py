"""Host, OS, kernel, uptime, and overview aggregate collectors."""

import getpass
import os
from pathlib import Path
import platform
import socket

from homebase.config import AppConfig
from homebase.core import compute, network, storage
from homebase.models import HostInfo, OverviewData


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None


def _parse_os_name() -> str:
    os_release = Path("/etc/os-release")
    text = _read_text(os_release)
    if text:
        for line in text.splitlines():
            if line.startswith("PRETTY_NAME="):
                val = line.split("=", 1)[1].strip()
                if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
                    val = val[1:-1]
                if val:
                    return val
    return f"{platform.system()} {platform.release()}"


def _kernel_version_key(release: str) -> tuple[int, ...]:
    """Build a comparable numeric key from a kernel release string."""
    parts: list[int] = []
    current = ""
    for char in release:
        if char.isdigit():
            current += char
        elif current:
            parts.append(int(current))
            current = ""
    if current:
        parts.append(int(current))
    return tuple(parts)


def check_reboot_required() -> tuple[bool, str | None]:
    """Detect reboot-required flags and rolling-release kernel mismatches."""
    for flag in (Path("/run/reboot-required"), Path("/var/run/reboot-required")):
        if flag.exists():
            reason = _read_text(flag) or "reboot-required flag present"
            return True, reason

    running = os.uname().release
    modules_root = Path("/usr/lib/modules")
    if not modules_root.is_dir():
        return False, None
    try:
        installed = [entry.name for entry in modules_root.iterdir() if entry.is_dir()]
    except OSError:
        return False, None
    if not installed or running in installed:
        return False, None

    running_key = _kernel_version_key(running)
    newer = [name for name in installed if _kernel_version_key(name) > running_key]
    if newer:
        return True, f"running kernel {running} has no matching module directory"
    return False, None



def get_host_info() -> HostInfo:
    """Collect system identity, kernel, uptime, user, and session type."""
    hostname = socket.gethostname()
    os_name = _parse_os_name()
    kernel = os.uname().release

    uptime_seconds = 0
    uptime_text = _read_text(Path("/proc/uptime"))
    if uptime_text:
        try:
            uptime_seconds = int(float(uptime_text.split()[0]))
        except (ValueError, IndexError):
            uptime_seconds = 0

    user = os.environ.get("USER") or ""
    if not user:
        try:
            user = getpass.getuser()
        except Exception:
            user = "unknown"

    session_type = os.environ.get("XDG_SESSION_TYPE") or "tty"

    return HostInfo(
        hostname=hostname,
        os_name=os_name,
        kernel=kernel,
        uptime_seconds=uptime_seconds,
        user=user,
        session_type=session_type,
    )


def get_overview_data(
    *,
    config: AppConfig | None = None,
    show_system_mounts: bool = False,
    force_static: bool = False,
) -> OverviewData:
    """Aggregate host, drive, CPU, memory, GPU, and network overview data."""
    app_config = config if config is not None else AppConfig()
    storage_data = storage.get_storage_data(
        config=app_config.storage,
        show_system_mounts=show_system_mounts,
        include_smart=False,
        force_smart=False,
    )
    net_data = network.get_network_data(app_config.network)
    reboot_required, reboot_reason = check_reboot_required()
    return OverviewData(
        host=get_host_info(),
        drives=storage_data.devices,
        cpu=compute.get_cpu_info(),
        memory=compute.get_memory_info(),
        gpus=compute.get_gpu_info(force_static=force_static),
        interfaces=net_data.interfaces,
        default_gateway=net_data.default_gateway,
        reboot_required=reboot_required,
        reboot_reason=reboot_reason,
    )
