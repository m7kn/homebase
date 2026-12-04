"""Active system parameters and curated configuration file collector."""

from __future__ import annotations

import os
from pathlib import Path
import re
import time

from homebase.config import EnvironmentConfig, SysConfigConfig
from homebase.core.runner import check_tool, run_command
from homebase.models import ConfigFileEntry, SystemParamEntry, SysConfigSnapshot

_SYSTEM_FILES: tuple[tuple[str, str], ...] = (
    ("fstab", "/etc/fstab"),
    ("hosts", "/etc/hosts"),
    ("resolv.conf", "/etc/resolv.conf"),
    ("nsswitch.conf", "/etc/nsswitch.conf"),
    ("hostname", "/etc/hostname"),
    ("os-release", "/etc/os-release"),
    ("pacman.conf", "/etc/pacman.conf"),
    ("mkinitcpio.conf", "/etc/mkinitcpio.conf"),
    ("apt sources.list", "/etc/apt/sources.list"),
    ("dnf.conf", "/etc/dnf/dnf.conf"),
    ("default grub", "/etc/default/grub"),
    ("sshd_config", "/etc/ssh/sshd_config"),
    ("journald.conf", "/etc/systemd/journald.conf"),
    ("logind.conf", "/etc/systemd/logind.conf"),
)

_USER_FILES: tuple[tuple[str, str], ...] = (
    ("homebase config", "~/.config/homebase/config.toml"),
    ("zshrc", "~/.zshrc"),
    ("bashrc", "~/.bashrc"),
    ("fish config", "~/.config/fish/config.fish"),
    ("gitconfig", "~/.gitconfig"),
    ("ssh config", "~/.ssh/config"),
    ("niri config", "~/.config/niri/config.kdl"),
    ("hyprland config", "~/.config/hypr/hyprland.conf"),
    ("sway config", "~/.config/sway/config"),
    ("waybar config", "~/.config/waybar/config"),
    ("waybar config.jsonc", "~/.config/waybar/config.jsonc"),
    ("kitty config", "~/.config/kitty/kitty.conf"),
    ("alacritty config", "~/.config/alacritty/alacritty.toml"),
    ("zellij config", "~/.config/zellij/config.kdl"),
    ("nvim init.lua", "~/.config/nvim/init.lua"),
    ("helix config", "~/.config/helix/config.toml"),
    ("zed settings", "~/.config/zed/settings.json"),
)

_SYSCTL_PARAMS: tuple[tuple[str, str], ...] = (
    ("vm.swappiness", "/proc/sys/vm/swappiness"),
    ("fs.inotify.max_user_watches", "/proc/sys/fs/inotify/max_user_watches"),
    ("net.ipv4.ip_forward", "/proc/sys/net/ipv4/ip_forward"),
    ("kernel.sysrq", "/proc/sys/kernel/sysrq"),
)

_SENSITIVE_ASSIGNMENT_RE = re.compile(
    r"^(?P<prefix>\s*(?:export\s+)?)(?P<key>[A-Za-z0-9_.-]+)"
    r"(?P<sep>\s*[=:]\s*)(?P<value>.*)$"
)
_MASK = "••••••••"


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None


def _parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    text = _read_text(path)
    if not text:
        return values
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            values[key] = value
    return values


def _timezone_param() -> SystemParamEntry:
    localtime = Path("/etc/localtime")
    try:
        target = os.readlink(localtime)
    except OSError:
        target = ""
    if "zoneinfo/" in target:
        return SystemParamEntry("Timezone", target.split("zoneinfo/", 1)[1], str(localtime))
    text = _read_text(Path("/etc/timezone"))
    if text:
        return SystemParamEntry("Timezone", text.splitlines()[0].strip(), "/etc/timezone")
    return SystemParamEntry("Timezone", "unknown", str(localtime))


def _locale_params() -> list[SystemParamEntry]:
    params: list[SystemParamEntry] = []
    locale_conf = Path("/etc/locale.conf")
    values = _parse_env_file(locale_conf)
    for key in sorted(values):
        if key == "LANG" or key.startswith("LC_"):
            params.append(SystemParamEntry(key, values[key], str(locale_conf)))
    vconsole = Path("/etc/vconsole.conf")
    vconsole_values = _parse_env_file(vconsole)
    if "KEYMAP" in vconsole_values:
        params.append(SystemParamEntry("KEYMAP", vconsole_values["KEYMAP"], str(vconsole)))
    return params


def _boot_params() -> list[SystemParamEntry]:
    params: list[SystemParamEntry] = []
    cmdline = _read_text(Path("/proc/cmdline"))
    params.append(SystemParamEntry("Kernel cmdline", cmdline or "—", "/proc/cmdline"))

    loader = Path("/boot/loader/loader.conf")
    grub_default = Path("/etc/default/grub")
    if loader.is_file():
        params.append(SystemParamEntry("Bootloader", "systemd-boot", str(loader)))
    elif grub_default.is_file():
        params.append(SystemParamEntry("Bootloader", "GRUB", str(grub_default)))
    else:
        params.append(SystemParamEntry("Bootloader", "not detected", "—"))
    return params


def _sysctl_params() -> list[SystemParamEntry]:
    params: list[SystemParamEntry] = []
    for key, raw_path in _SYSCTL_PARAMS:
        path = Path(raw_path)
        value = _read_text(path)
        if value is not None:
            params.append(SystemParamEntry(key, value, raw_path))
    return params


def _package_summary() -> list[SystemParamEntry]:
    params: list[SystemParamEntry] = []

    pacman_dir = Path("/var/lib/pacman/local")
    if pacman_dir.is_dir():
        try:
            count = sum(1 for entry in pacman_dir.iterdir() if entry.is_dir())
        except OSError:
            count = 0
        if count:
            params.append(
                SystemParamEntry("Packages", f"{count} (pacman)", str(pacman_dir))
            )

    dpkg_status = Path("/var/lib/dpkg/status")
    if dpkg_status.is_file():
        try:
            text = dpkg_status.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        count = text.count("Status: install ok installed")
        if count:
            params.append(
                SystemParamEntry("Packages", f"{count} (dpkg)", str(dpkg_status))
            )

    if check_tool("rpm"):
        res = run_command(["rpm", "-qa"])
        if res.ok:
            count = len([line for line in res.stdout.splitlines() if line.strip()])
            if count:
                params.append(SystemParamEntry("Packages", f"{count} (rpm)", "rpm -qa"))

    if check_tool("flatpak"):
        res = run_command(["flatpak", "list", "--app", "--columns=application"])
        if res.ok:
            count = len([line for line in res.stdout.splitlines() if line.strip()])
            if count:
                params.append(
                    SystemParamEntry("Packages", f"{count} (flatpak)", "flatpak list")
                )

    if not params:
        params.append(SystemParamEntry("Packages", "unknown", "—"))
    return params


def _file_entry(
    name: str,
    raw_path: str,
    scope: str,
) -> ConfigFileEntry | None:
    path = Path(os.path.expanduser(raw_path))
    try:
        stat = path.stat()
    except OSError:
        return None
    if not path.is_file():
        return None
    try:
        modified = time.strftime("%Y-%m-%d %H:%M", time.localtime(stat.st_mtime))
    except (OverflowError, ValueError, OSError):
        modified = "—"
    return ConfigFileEntry(
        name=name,
        path=str(path),
        scope="user" if scope == "user" else "system",
        size_bytes=stat.st_size,
        modified=modified,
        readable=os.access(path, os.R_OK),
    )


def _collect_files(
    candidates: tuple[tuple[str, str], ...],
    scope: str,
    *,
    extra_paths: list[str] | None = None,
) -> tuple[ConfigFileEntry, ...]:
    entries: list[ConfigFileEntry] = []
    seen: set[str] = set()
    for name, raw_path in candidates:
        entry = _file_entry(name, raw_path, scope)
        if entry is None or entry.path in seen:
            continue
        seen.add(entry.path)
        entries.append(entry)
    for raw_path in extra_paths or []:
        if not raw_path.strip():
            continue
        expanded = os.path.expanduser(raw_path.strip())
        name = Path(expanded).name or expanded
        entry = _file_entry(name, expanded, scope)
        if entry is None or entry.path in seen:
            continue
        seen.add(entry.path)
        entries.append(entry)
    return tuple(entries)


def get_sysconfig_snapshot(config: SysConfigConfig | None = None) -> SysConfigSnapshot:
    """Collect active system parameters plus curated system and user config files."""
    filters = config if config is not None else SysConfigConfig()
    params: list[SystemParamEntry] = [_timezone_param()]
    params.extend(_locale_params())
    params.extend(_boot_params())
    params.extend(_sysctl_params())
    params.extend(_package_summary())

    return SysConfigSnapshot(
        params=tuple(params),
        system_files=_collect_files(_SYSTEM_FILES, "system"),
        user_files=_collect_files(
            _USER_FILES,
            "user",
            extra_paths=filters.extra_paths,
        ),
    )


def _is_sensitive_key(
    key: str,
    patterns: tuple[str, ...],
    whitelist: set[str],
) -> bool:
    upper = key.upper()
    if upper in whitelist:
        return False
    return any(pattern.upper() in upper for pattern in patterns)


def _mask_line(
    line: str,
    patterns: tuple[str, ...],
    whitelist: set[str],
) -> tuple[str, bool]:
    match = _SENSITIVE_ASSIGNMENT_RE.match(line)
    if match is None:
        return line, False
    if not _is_sensitive_key(match.group("key"), patterns, whitelist):
        return line, False
    return (
        f'{match.group("prefix")}{match.group("key")}{match.group("sep")}{_MASK}',
        True,
    )


def read_file_preview(
    path: str,
    max_bytes: int,
    *,
    environment: EnvironmentConfig | None = None,
) -> tuple[str, bool, bool, bool]:
    """Read a bounded, optionally masked preview.

    Returns ``(text, readable, truncated, masked)``. Unreadable files return an
    empty string with ``readable=False`` so the UI can show a permission notice.
    """
    target = Path(os.path.expanduser(path))
    try:
        with target.open("rb") as handle:
            raw = handle.read(max(1, max_bytes) + 1)
    except OSError:
        return "", False, False, False

    truncated = len(raw) > max_bytes
    if truncated:
        raw = raw[:max_bytes]
    text = raw.decode("utf-8", errors="replace")
    if text.endswith("\n"):
        text = text[:-1]

    env_config = environment if environment is not None else EnvironmentConfig()
    if not env_config.mask_sensitive:
        return text, True, truncated, False

    patterns = tuple(pattern for pattern in env_config.sensitive_patterns if pattern)
    whitelist = {name.upper() for name in env_config.unmasked_whitelist}
    masked_any = False
    masked_lines: list[str] = []
    for line in text.splitlines():
        masked_line, masked = _mask_line(line, patterns, whitelist)
        masked_any = masked_any or masked
        masked_lines.append(masked_line)
    return "\n".join(masked_lines), True, truncated, masked_any
