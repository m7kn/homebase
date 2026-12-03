"""Block device, partition, mountpoint, SMART status, and udisksctl actions."""

import os
from typing import Any

from homebase.config import StorageConfig
from homebase.core.runner import CommandResult, run_command, run_json
from homebase.models import ActionResult, BlockDevice, StorageData

_SMART_CACHE: dict[str, str] = {}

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


def _get_smart_status(kname: str, dev_type: str, *, force_refresh: bool = False) -> str:
    if dev_type != "disk" or kname.startswith(("loop", "zram", "ram", "sr")):
        return "N/A"
    if not force_refresh and kname in _SMART_CACHE:
        return _SMART_CACHE[kname]

    data, _ = run_json(["smartctl", "-H", "-j", f"/dev/{kname}"])
    status = "N/A"
    if isinstance(data, dict):
        smart_info = data.get("smart_status")
        if isinstance(smart_info, dict) and "passed" in smart_info:
            status = "PASSED" if smart_info["passed"] else "FAILED"
    _SMART_CACHE[kname] = status
    return status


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
    force_smart: bool,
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
                    force_smart=force_smart,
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

    smart_status = (
        _get_smart_status(kname, dev_type, force_refresh=force_smart)
        if include_smart
        else "N/A"
    )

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
    devices: list[BlockDevice] = []
    for node in raw_devices:
        if isinstance(node, dict):
            parsed = _parse_block_node(
                node,
                findmnt_map,
                show_system_mounts=show_system_mounts,
                include_smart=include_smart,
                force_smart=force_smart,
                filters=filters,
            )
            if parsed is not None:
                devices.append(parsed)

    devices_tuple = tuple(devices)
    unmounted: list[BlockDevice] = []
    _collect_unmounted(devices_tuple, unmounted)

    return StorageData(
        devices=devices_tuple,
        unmounted_partitions=tuple(unmounted),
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
