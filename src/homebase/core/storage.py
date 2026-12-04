"""Block device, partition, mountpoint, SMART status, and udisksctl actions."""

import os
import re
from typing import Any

from homebase.config import StorageConfig
from homebase.core.runner import (
    CommandResult,
    get_default_timeout,
    run_command,
    run_json,
)
from homebase.models import ActionResult, BlockDevice, StorageData, SystemMount

_SMART_MAP_CACHE: dict[str, str] | None = None
_SMART_MIN_TIMEOUT = 4.0

_SYSTEM_MOUNT_FSTYPES = frozenset(
    {
        "tmpfs",
        "devtmpfs",
        "proc",
        "sysfs",
        "cgroup",
        "cgroup2",
        "efivarfs",
        "hugetlbfs",
        "mqueue",
        "debugfs",
        "tracefs",
        "securityfs",
        "pstore",
        "bpf",
        "configfs",
        "fusectl",
        "overlay",
        "devpts",
        "autofs",
        "binfmt_misc",
        "ramfs",
        "rpc_pipefs",
        "selinuxfs",
        "nsfs",
    }
)
_SYSTEM_MOUNT_PREFIXES = ("/proc", "/sys", "/dev", "/run", "/tmp")

_UDISKS_BLOCK_PREFIX = "/org/freedesktop/UDisks2/block_devices/"
_UDISKS_DRIVE_PREFIX = "/org/freedesktop/UDisks2/drives/"
_UDISKS_BLOCK_IFACE = "org.freedesktop.UDisks2.Block"
_UDISKS_ATA_IFACE = "org.freedesktop.UDisks2.Drive.Ata"
_UDISKS_NVME_IFACE = "org.freedesktop.UDisks2.NVMe.Controller"

_BASE_HIDDEN_FSTYPES = frozenset({"tmpfs", "devtmpfs", "overlay"})


def _to_int(value: Any, default: int = 0) -> int:
    if value is None or isinstance(value, bool):
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _to_opt_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _to_opt_percent(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().rstrip("%").strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _extract_mountpoint(node: dict[str, Any]) -> str | None:
    mp = node.get("mountpoint")
    if isinstance(mp, str) and mp:
        return mp
    mps = node.get("mountpoints")
    if isinstance(mps, list):
        for item in mps:
            if isinstance(item, str) and item:
                return item
    return None


def _extract_mount_option(options: object, name: str) -> str | None:
    """Extract a single ``name=value`` option from a mount options string."""
    if not isinstance(options, str):
        return None
    prefix = f"{name}="
    for token in options.split(","):
        if token.startswith(prefix):
            value = token[len(prefix) :].strip()
            if value:
                return value
    return None


def _extract_btrfs_subvolume(options: object) -> str | None:
    return _extract_mount_option(options, "subvol")


def _extract_btrfs_compress(options: object) -> str | None:
    return _extract_mount_option(options, "compress")


def _flatten_findmnt(entries: list[dict[str, Any]], mapping: dict[str, dict[str, Any]]) -> None:
    for entry in entries:
        source = entry.get("source")
        target = entry.get("target")
        if isinstance(source, str) and isinstance(target, str):
            dev_key = source.split("[", 1)[0]
            if dev_key.startswith("/dev/"):
                mapping.setdefault(dev_key, entry)
        children = entry.get("children")
        if isinstance(children, list):
            _flatten_findmnt(children, mapping)


def _get_findmnt_map() -> dict[str, dict[str, Any]]:
    data, res = run_json(["findmnt", "-J"])
    mapping: dict[str, dict[str, Any]] = {}
    if res.ok and isinstance(data, dict):
        filesystems = data.get("filesystems")
        if isinstance(filesystems, list):
            _flatten_findmnt(filesystems, mapping)
    return mapping


def _unquote(value: str) -> str:
    text = value.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ("'", '"'):
        return text[1:-1]
    return text


def _to_bool(value: str | None) -> bool | None:
    if value is None:
        return None
    text = value.strip().lower()
    if text == "true":
        return True
    if text == "false":
        return False
    return None


def _parse_udisks_sections(text: str) -> dict[str, dict[str, dict[str, str]]]:
    """Parse ``udisksctl dump`` output into object path -> interface -> fields."""
    sections: dict[str, dict[str, dict[str, str]]] = {}
    current_obj: str | None = None
    current_iface: str | None = None
    current_key: str | None = None

    for raw_line in text.splitlines():
        if not raw_line.strip():
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        stripped = raw_line.strip()
        if indent == 0:
            current_key = None
            if stripped.endswith(":"):
                current_obj = stripped[:-1]
                sections.setdefault(current_obj, {})
                current_iface = None
            continue
        if current_obj is None:
            continue
        if indent == 2 and stripped.endswith(":"):
            current_iface = stripped[:-1]
            current_key = None
            sections[current_obj].setdefault(current_iface, {})
            continue
        if current_iface is None:
            continue
        if indent == 4 and ":" in stripped:
            key, _, value = stripped.partition(":")
            current_key = key.strip()
            sections[current_obj][current_iface][current_key] = value.strip()
            continue
        # Continuation lines of multi-value fields (e.g. array items) carry the
        # value at a deeper indent. Keep them attached to the previous key.
        if indent > 4 and current_key is not None:
            existing = sections[current_obj][current_iface][current_key]
            sections[current_obj][current_iface][current_key] = (
                f"{existing} {stripped}".strip()
            )

    return sections


def _nvme_critical_warning(value: str) -> str:
    """Classify an NVMe SmartCriticalWarning field as OK / WARN / FAILING.

    udisks exposes ``SmartCriticalWarning`` as an array of warning-name strings
    (``as``); an empty array means no warning is active.
    """
    text = value.strip()
    if text in ("", "[]", "()", "{}", "0", "0x00"):
        return "OK"

    normalized = text
    for ch in "[](){},'\"":
        normalized = normalized.replace(ch, " ")
    tokens = normalized.split()
    if not tokens:
        return "OK"

    severe_markers = ("reliab", "read-only", "readonly", "volatile", "persistent")
    for token in tokens:
        low = token.lower()
        if low == "0":
            continue
        try:
            mask = int(low, 0)
        except ValueError:
            if any(marker in low for marker in severe_markers):
                return "FAILING"
            return "WARN"
        if mask == 0:
            continue
        if mask & ((1 << 2) | (1 << 3) | (1 << 4) | (1 << 5)):
            return "FAILING"
        return "WARN"
    return "OK"


def _drive_smart_status(interfaces: dict[str, dict[str, str]]) -> str | None:
    ata = interfaces.get(_UDISKS_ATA_IFACE)
    if ata is not None:
        failing = _to_bool(ata.get("SmartFailing"))
        enabled = _to_bool(ata.get("SmartEnabled"))
        supported = _to_bool(ata.get("SmartSupported"))
        if failing is True:
            return "FAILING"
        if supported is False or enabled is False:
            return "Disabled"
        if enabled is True:
            return "OK"
        return None

    nvme = interfaces.get(_UDISKS_NVME_IFACE)
    if nvme is not None:
        warning = nvme.get("SmartCriticalWarning")
        if warning is None:
            return None
        return _nvme_critical_warning(warning)

    return None


def _load_smart_map(*, force_refresh: bool = False) -> dict[str, str]:
    """Map physical device paths (e.g. /dev/sda) to SMART health via udisksctl."""
    global _SMART_MAP_CACHE
    if _SMART_MAP_CACHE is not None and not force_refresh:
        return _SMART_MAP_CACHE

    timeout = max(get_default_timeout(), _SMART_MIN_TIMEOUT)
    res = run_command(["udisksctl", "dump"], timeout=timeout)
    mapping: dict[str, str] = {}
    if res.ok and res.stdout.strip():
        sections = _parse_udisks_sections(res.stdout)

        block_to_drive: dict[str, str] = {}
        for obj_path, interfaces in sections.items():
            if not obj_path.startswith(_UDISKS_BLOCK_PREFIX):
                continue
            block = interfaces.get(_UDISKS_BLOCK_IFACE)
            if block is None:
                continue
            device = _unquote(block.get("Device", ""))
            drive = _unquote(block.get("Drive", ""))
            if device.startswith("/dev/") and drive.startswith(_UDISKS_DRIVE_PREFIX):
                block_to_drive[device] = drive

        drive_to_status: dict[str, str] = {}
        for obj_path, interfaces in sections.items():
            if not obj_path.startswith(_UDISKS_DRIVE_PREFIX):
                continue
            status = _drive_smart_status(interfaces)
            if status is not None:
                drive_to_status[obj_path] = status

        for device, drive in block_to_drive.items():
            status = drive_to_status.get(drive)
            if status is not None:
                mapping[device] = status

    if res.ok or res.tool_missing:
        _SMART_MAP_CACHE = mapping
    return mapping


def _get_smart_status(kname: str, dev_type: str, smart_map: dict[str, str]) -> str:
    if dev_type != "disk" or kname.startswith(("loop", "zram", "ram", "sr")):
        return "N/A"
    dev_path = kname if kname.startswith("/dev/") else f"/dev/{kname}"
    return smart_map.get(dev_path, "N/A")


def _read_io_scheduler(kname: str) -> str | None:
    path = f"/sys/block/{kname}/queue/scheduler"
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read().strip()
    except OSError:
        return None
    if not text:
        return None
    match = re.search(r"\[([^\]]+)\]", text)
    if match is not None:
        return match.group(1)
    tokens = text.split()
    return tokens[0] if tokens else None


def _read_trim_supported(kname: str) -> bool | None:
    path = f"/sys/block/{kname}/queue/discard_max_bytes"
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read().strip()
    except OSError:
        return None
    try:
        return int(text) > 0
    except ValueError:
        return None


def _matches_mountpoint(mountpoint: str, candidate: str) -> bool:
    """Match an exact mountpoint or a path nested beneath it."""
    if not candidate:
        return False
    candidate = candidate.rstrip("/") or "/"
    if mountpoint == candidate:
        return True
    return mountpoint.startswith(candidate + "/")


def _is_hidden_device(
    kname: str,
    dev_type: str,
    fstype: str | None,
    mountpoint: str | None,
    filters: StorageConfig,
) -> bool:
    if filters.hide_loop_devices and (dev_type == "loop" or kname.startswith("loop")):
        return True
    if filters.hide_zram and (dev_type == "zram" or kname.startswith("zram")):
        return True
    if dev_type == "ram":
        return True
    if fstype is not None:
        hidden = {item.lower() for item in filters.excluded_fstypes}
        if fstype.lower() in hidden or fstype.lower() in _BASE_HIDDEN_FSTYPES:
            return True
    if mountpoint:
        for excluded in filters.excluded_mountpoints:
            if _matches_mountpoint(mountpoint, excluded):
                return True
        for prefix in ("/boot", "/snap"):
            if _matches_mountpoint(mountpoint, prefix):
                return True
    return False


def is_protected_mountpoint(mountpoint: str | None, filters: StorageConfig) -> bool:
    """Return True when a mountpoint is protected from unmount actions."""
    if not mountpoint:
        return False
    return any(_matches_mountpoint(mountpoint, item) for item in filters.protected_mountpoints)


def _parse_block_node(
    node: dict[str, Any],
    findmnt_map: dict[str, dict[str, Any]],
    *,
    show_system_mounts: bool,
    include_smart: bool,
    smart_map: dict[str, str],
    filters: StorageConfig,
    parent_kname: str | None = None,
) -> BlockDevice | None:
    name = str(node.get("name") or "")
    kname = str(node.get("kname") or name)
    dev_type = str(node.get("type") or "")
    fstype = node.get("fstype") or None
    mountpoint = _extract_mountpoint(node)

    fm_entry = findmnt_map.get(f"/dev/{kname}")
    if mountpoint is None and fm_entry:
        target = fm_entry.get("target")
        if isinstance(target, str) and target:
            mountpoint = target
    if fstype is None and fm_entry:
        fm_fs = fm_entry.get("fstype")
        if isinstance(fm_fs, str) and fm_fs:
            fstype = fm_fs

    mount_options = fm_entry.get("options") if fm_entry else None
    btrfs_subvolume = _extract_btrfs_subvolume(mount_options)
    btrfs_compress = _extract_btrfs_compress(mount_options)
    if mountpoint is not None and btrfs_subvolume is None and fstype == "btrfs":
        for entry in _read_proc_mounts():
            if entry.get("target") == mountpoint:
                btrfs_subvolume = _extract_btrfs_subvolume(entry.get("options"))
                btrfs_compress = _extract_btrfs_compress(entry.get("options"))
                break

    if not show_system_mounts and _is_hidden_device(
        kname, dev_type, fstype, mountpoint, filters
    ):
        return None

    raw_children = node.get("children")
    parsed_children: list[BlockDevice] = []
    if isinstance(raw_children, list):
        for child in raw_children:
            if isinstance(child, dict):
                parsed = _parse_block_node(
                    child,
                    findmnt_map,
                    show_system_mounts=show_system_mounts,
                    include_smart=include_smart,
                    smart_map=smart_map,
                    filters=filters,
                    parent_kname=kname,
                )
                if parsed is not None:
                    parsed_children.append(parsed)

    size_bytes = _to_int(node.get("size"), 0)
    used_bytes = _to_opt_int(node.get("fsused"))
    avail_bytes = _to_opt_int(node.get("fsavail"))
    use_percent = _to_opt_percent(node.get("fsuse%"))

    # Fill filesystem usage via os.statvfs if mounted and lsblk omitted fsused/fsavail
    if mountpoint and (used_bytes is None or avail_bytes is None):
        try:
            st = os.statvfs(mountpoint)
            total = st.f_blocks * st.f_frsize
            avail = st.f_bavail * st.f_frsize
            free_root = st.f_bfree * st.f_frsize
            used = max(0, total - free_root)
            if used_bytes is None:
                used_bytes = used
            if avail_bytes is None:
                avail_bytes = avail
            if use_percent is None and total > 0:
                use_percent = round((used / total) * 100.0, 1)
        except OSError:
            pass

    pkname = node.get("pkname") or parent_kname
    model = node.get("model")
    if isinstance(model, str):
        model = model.strip() or None

    if dev_type == "disk":
        smart_status = _get_smart_status(kname, dev_type, smart_map) if include_smart else "N/A"
        if kname.startswith(("loop", "zram", "ram", "sr")):
            io_scheduler = None
            trim_supported = None
        else:
            io_scheduler = _read_io_scheduler(kname)
            trim_supported = _read_trim_supported(kname)
    else:
        smart_status = "—"
        io_scheduler = None
        trim_supported = None

    return BlockDevice(
        name=name,
        kname=kname,
        pkname=str(pkname) if pkname else None,
        dev_type=dev_type,
        label=node.get("label") or None,
        uuid=node.get("uuid") or None,
        fstype=fstype,
        size_bytes=size_bytes,
        used_bytes=used_bytes,
        avail_bytes=avail_bytes,
        use_percent=use_percent,
        mountpoint=mountpoint,
        hotplug=bool(node.get("hotplug", False)),
        removable=bool(node.get("rm", False)),
        read_only=bool(node.get("ro", False)),
        transport=node.get("tran") or None,
        model=model,
        smart_status=smart_status,
        btrfs_subvolume=btrfs_subvolume,
        btrfs_compress=btrfs_compress,
        io_scheduler=io_scheduler,
        trim_supported=trim_supported,
        children=tuple(parsed_children),
    )


def _collect_unmounted(devices: tuple[BlockDevice, ...], out: list[BlockDevice]) -> None:
    for dev in devices:
        if (
            dev.dev_type in ("part", "crypt", "lvm")
            and dev.mountpoint is None
            and not dev.children
            and dev.fstype not in (None, "swap", "LVM2_member")
        ):
            out.append(dev)
        if dev.children:
            _collect_unmounted(dev.children, out)


def _decode_mount_field(value: str) -> str:
    """Decode the octal escapes used by /proc/mounts for whitespace."""
    out = value
    for code, char in (("040", " "), ("011", "\t"), ("012", "\n"), ("134", "\\")):
        out = out.replace(f"\\{code}", char)
    return out


def _read_proc_mounts() -> list[dict[str, Any]]:
    """Fallback mount table parser for systems without a usable findmnt."""
    entries: list[dict[str, Any]] = []
    try:
        with open("/proc/mounts", encoding="utf-8", errors="replace") as handle:
            lines = handle.readlines()
    except OSError:
        return entries
    for line in lines:
        parts = line.split()
        if len(parts) < 4:
            continue
        entries.append(
            {
                "source": _decode_mount_field(parts[0]),
                "target": _decode_mount_field(parts[1]),
                "fstype": parts[2],
                "options": parts[3],
            }
        )
    return entries


def _read_mount_entries() -> list[dict[str, Any]]:
    """Return active mount entries from findmnt, falling back to /proc/mounts."""
    data, res = run_json(["findmnt", "-J", "-l"])
    entries: list[dict[str, Any]] = []
    if res.ok and isinstance(data, dict):
        filesystems = data.get("filesystems")
        if isinstance(filesystems, list):
            entries = [item for item in filesystems if isinstance(item, dict)]
    if entries:
        return entries
    return _read_proc_mounts()


def _normalize_mountpoint(mountpoint: str) -> str:
    return mountpoint.rstrip("/") or "/"


def _is_system_mount(mountpoint: str, fstype: str) -> bool:
    if fstype.lower() in _SYSTEM_MOUNT_FSTYPES:
        return True
    return any(
        _matches_mountpoint(mountpoint, prefix) for prefix in _SYSTEM_MOUNT_PREFIXES
    )


def _collect_device_mountpoints(
    devices: tuple[BlockDevice, ...],
    out: set[str],
) -> None:
    for dev in devices:
        if dev.mountpoint:
            out.add(_normalize_mountpoint(dev.mountpoint))
        if dev.children:
            _collect_device_mountpoints(dev.children, out)


def _format_size_pair(used: int, total: int) -> str:
    def _fmt(value: int) -> str:
        number = float(max(0, value))
        for unit in ("B", "KiB", "MiB", "GiB", "TiB", "PiB"):
            if number < 1024.0 or unit == "PiB":
                return f"{int(number)} B" if unit == "B" else f"{number:.1f} {unit}"
            number /= 1024.0
        return f"{value} B"

    return f"{_fmt(used)} / {_fmt(total)}"


def _mount_size(mountpoint: str) -> str:
    """Return ``used / total`` from statvfs when the mount reports a size."""
    try:
        st = os.statvfs(mountpoint)
    except OSError:
        return "—"
    total = st.f_blocks * st.f_frsize
    if total <= 0:
        return "—"
    free = st.f_bfree * st.f_frsize
    used = max(0, total - free)
    return _format_size_pair(used, total)


def _collect_system_mounts(devices: tuple[BlockDevice, ...]) -> list[SystemMount]:
    """Collect virtual/system mounts that are absent from the block device table."""
    in_table: set[str] = set()
    _collect_device_mountpoints(devices, in_table)

    by_mountpoint: dict[str, SystemMount] = {}
    for entry in _read_mount_entries():
        mountpoint = entry.get("target")
        if not isinstance(mountpoint, str) or not mountpoint:
            continue
        source = entry.get("source")
        fstype = entry.get("fstype")
        options = entry.get("options")
        fstype = fstype if isinstance(fstype, str) and fstype else "—"
        if not _is_system_mount(mountpoint, fstype):
            continue
        normalized = _normalize_mountpoint(mountpoint)
        if normalized in in_table:
            continue
        by_mountpoint[normalized] = SystemMount(
            mountpoint=mountpoint,
            source=source if isinstance(source, str) and source else "—",
            fstype=fstype,
            options=options if isinstance(options, str) else "",
            size=_mount_size(mountpoint),
        )

    return [by_mountpoint[key] for key in sorted(by_mountpoint)]


def get_zfs_status() -> str | None:
    """Return ``zpool status -x`` health text when ZFS pools are present."""
    res = run_command(["zpool", "status", "-x"])
    if res.tool_missing:
        return None
    output = (res.stdout or res.stderr).strip()
    if not output:
        return None
    if "no pools available" in output.lower():
        return None
    return output


def get_storage_data(
    *,
    config: StorageConfig | None = None,
    show_system_mounts: bool = False,
    include_smart: bool = True,
    force_smart: bool = False,
) -> StorageData:
    """Collect hierarchical block devices, mountpoints, usage, and SMART health."""
    filters = config if config is not None else StorageConfig()
    cmd = [
        "lsblk",
        "-J",
        "-b",
        "-o",
        "NAME,KNAME,PKNAME,TYPE,LABEL,UUID,FSTYPE,SIZE,FSUSED,FSAVAIL,FSUSE%,MOUNTPOINT,HOTPLUG,RM,RO,TRAN,MODEL",
    ]
    data, res = run_json(cmd)
    if not res.ok or not isinstance(data, dict):
        return StorageData(devices=(), unmounted_partitions=())

    raw_devices = data.get("blockdevices")
    if not isinstance(raw_devices, list):
        return StorageData(devices=(), unmounted_partitions=())

    findmnt_map = _get_findmnt_map()
    smart_map = _load_smart_map(force_refresh=force_smart) if include_smart else {}
    devices: list[BlockDevice] = []
    for node in raw_devices:
        if isinstance(node, dict):
            parsed = _parse_block_node(
                node,
                findmnt_map,
                show_system_mounts=show_system_mounts,
                include_smart=include_smart,
                smart_map=smart_map,
                filters=filters,
            )
            if parsed is not None:
                devices.append(parsed)

    devices_tuple = tuple(devices)
    unmounted: list[BlockDevice] = []
    _collect_unmounted(devices_tuple, unmounted)

    system_mounts = _collect_system_mounts(devices_tuple) if show_system_mounts else []

    return StorageData(
        devices=devices_tuple,
        unmounted_partitions=tuple(unmounted),
        system_mounts=system_mounts,
        zfs_status=get_zfs_status(),
    )


def can_power_off(dev: BlockDevice) -> bool:
    """Return True only for hotplug or removable physical drives."""
    return dev.hotplug or dev.removable


def _run_udisksctl(action: str, dev_path: str, *, interactive: bool) -> CommandResult:
    args = ["udisksctl", action, "-b", dev_path]
    if not interactive:
        args.append("--no-user-interaction")
    if interactive:
        return run_command(args, timeout=None)
    return run_command(args)


def mount_device(kname: str, *, interactive: bool = False) -> ActionResult:
    """Mount a block device via D-Bus udisksctl without sudo."""
    dev_path = f"/dev/{kname}" if not kname.startswith("/dev/") else kname
    res = _run_udisksctl("mount", dev_path, interactive=interactive)
    if res.ok:
        msg = res.stdout.strip() or dev_path
        # udisksctl typically prints: "Mounted /dev/sdb1 at /run/media/..."
        if " at " in msg:
            msg = msg.split(" at ", 1)[1].rstrip(".")
        return ActionResult(success=True, message=msg)
    if "NotAuthorizedCanObtain" in res.stderr:
        return ActionResult(
            success=False,
            message=res.error or f"Authorization required to mount {dev_path}",
            needs_auth=True,
        )
    return ActionResult(success=False, message=res.error or f"Failed to mount {dev_path}")


def unmount_device(kname: str, *, interactive: bool = False) -> ActionResult:
    """Unmount a block device via D-Bus udisksctl without sudo."""
    dev_path = f"/dev/{kname}" if not kname.startswith("/dev/") else kname
    res = _run_udisksctl("unmount", dev_path, interactive=interactive)
    if res.ok:
        return ActionResult(success=True, message=dev_path)
    if "NotAuthorizedCanObtain" in res.stderr:
        return ActionResult(
            success=False,
            message=res.error or f"Authorization required to unmount {dev_path}",
            needs_auth=True,
        )
    return ActionResult(success=False, message=res.error or f"Failed to unmount {dev_path}")


def power_off_device(
    disk_kname: str,
    *,
    hotplug: bool = False,
    removable: bool = False,
) -> ActionResult:
    """Safely power off a hotplug or removable physical drive via udisksctl."""
    dev_path = f"/dev/{disk_kname}" if not disk_kname.startswith("/dev/") else disk_kname
    if not (hotplug or removable):
        return ActionResult(
            success=False,
            message=f"Refusing to power off internal drive {dev_path}",
        )
    res = run_command(["udisksctl", "power-off", "-b", dev_path, "--no-user-interaction"])
    if res.ok:
        return ActionResult(success=True, message=dev_path)
    return ActionResult(success=False, message=res.error or f"Failed to power off {dev_path}")
