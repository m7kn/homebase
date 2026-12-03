"""Network interfaces, routing, DNS, and SMB/NFS/SSHFS share collector."""

from pathlib import Path
from typing import Any

from homebase.config import NetworkConfig
from homebase.core.runner import run_command, run_json
from homebase.models import ActionResult, NetworkData, NetworkInterface, NetworkShare

_VPN_PREFIXES = ("wg", "tun", "tap", "tailscale", "ppp", "vpn")
_VIRTUAL_PREFIXES = ("veth", "docker", "virbr", "br-")
_NET_FSTYPES = frozenset({"cifs", "smb3", "nfs", "nfs4", "fuse.sshfs", "sshfs"})


def _read_sys_int(path: Path) -> int | None:
    try:
        text = path.read_text(encoding="utf-8").strip()
        return int(text)
    except (OSError, ValueError):
        return None


def _get_interfaces(filters: NetworkConfig) -> tuple[NetworkInterface, ...]:
    data, res = run_json(["ip", "-j", "addr"])
    if not res.ok or not isinstance(data, list):
        return ()

    interfaces: list[NetworkInterface] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        name = str(item.get("ifname") or "")
        if not name:
            continue
        if filters.hide_loopback and name == "lo":
            continue
        if filters.hide_virtual and name.startswith(_VIRTUAL_PREFIXES):
            continue

        state = str(item.get("operstate") or "UNKNOWN").upper()
        raw_mac = item.get("address")
        mac = str(raw_mac) if isinstance(raw_mac, str) and raw_mac and raw_mac != "00:00:00:00:00:00" else None

        ipv4: list[str] = []
        ipv6: list[str] = []
        addr_info = item.get("addr_info")
        if isinstance(addr_info, list):
            for addr in addr_info:
                if not isinstance(addr, dict):
                    continue
                family = addr.get("family")
                local = addr.get("local")
                prefix = addr.get("prefixlen")
                if not isinstance(local, str) or not local:
                    continue
                formatted = f"{local}/{prefix}" if prefix is not None else local
                if family == "inet":
                    ipv4.append(formatted)
                elif family == "inet6":
                    ipv6.append(formatted)

        sys_net = Path("/sys/class/net") / name
        raw_speed = _read_sys_int(sys_net / "speed")
        speed_mbps = raw_speed if raw_speed is not None and raw_speed > 0 else None
        rx_bytes = _read_sys_int(sys_net / "statistics" / "rx_bytes") or 0
        tx_bytes = _read_sys_int(sys_net / "statistics" / "tx_bytes") or 0

        interfaces.append(
            NetworkInterface(
                name=name,
                state=state,
                mac=mac,
                ipv4_addrs=tuple(ipv4),
                ipv6_addrs=tuple(ipv6),
                speed_mbps=speed_mbps,
                rx_bytes=rx_bytes,
                tx_bytes=tx_bytes,
                is_vpn=name.startswith(_VPN_PREFIXES),
            )
        )

    return tuple(interfaces)


def _get_default_gateway() -> str | None:
    data, res = run_json(["ip", "-j", "route"])
    if not res.ok or not isinstance(data, list):
        return None
    for route in data:
        if isinstance(route, dict) and route.get("dst") == "default":
            gw = route.get("gateway")
            if isinstance(gw, str) and gw:
                return gw
            dev = route.get("dev")
            if isinstance(dev, str) and dev:
                return f"dev {dev}"
    return None


def _get_dns_servers() -> tuple[str, ...]:
    resolv = Path("/etc/resolv.conf")
    if not resolv.is_file():
        return ()
    servers: list[str] = []
    try:
        for line in resolv.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            parts = stripped.split()
            if len(parts) >= 2 and parts[0] == "nameserver":
                if parts[1] not in servers:
                    servers.append(parts[1])
    except OSError:
        return ()
    return tuple(servers)


def _collect_findmnt_shares(entries: list[dict[str, Any]], out: list[NetworkShare]) -> None:
    for entry in entries:
        source = entry.get("source")
        target = entry.get("target")
        fstype = entry.get("fstype")
        if isinstance(source, str) and isinstance(target, str) and isinstance(fstype, str):
            out.append(
                NetworkShare(
                    source=source,
                    mountpoint=target,
                    fstype=fstype,
                    is_mounted=True,
                )
            )
        children = entry.get("children")
        if isinstance(children, list):
            _collect_findmnt_shares(children, out)


def _get_network_shares() -> tuple[NetworkShare, ...]:
    shares: list[NetworkShare] = []
    mounted_targets: set[str] = set()

    data, res = run_json(["findmnt", "-J", "-t", "cifs,smb3,nfs,nfs4,fuse.sshfs"])
    if res.ok and isinstance(data, dict):
        filesystems = data.get("filesystems")
        if isinstance(filesystems, list):
            _collect_findmnt_shares(filesystems, shares)
            mounted_targets = {s.mountpoint for s in shares}

    fstab = Path("/etc/fstab")
    if fstab.is_file():
        try:
            for line in fstab.read_text(encoding="utf-8", errors="replace").splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                parts = stripped.split()
                if len(parts) >= 3:
                    source, mountpoint, fstype = parts[0], parts[1], parts[2]
                    if fstype in _NET_FSTYPES and mountpoint not in mounted_targets:
                        shares.append(
                            NetworkShare(
                                source=source,
                                mountpoint=mountpoint,
                                fstype=fstype,
                                is_mounted=False,
                            )
                        )
                        mounted_targets.add(mountpoint)
        except OSError:
            pass

    return tuple(shares)


def get_network_data(config: NetworkConfig | None = None) -> NetworkData:
    """Collect network interfaces, default gateway, DNS servers, and shares."""
    filters = config if config is not None else NetworkConfig()
    return NetworkData(
        interfaces=_get_interfaces(filters),
        default_gateway=_get_default_gateway(),
        dns_servers=_get_dns_servers(),
        shares=_get_network_shares(),
    )


def mount_share(mountpoint: str) -> ActionResult:
    """Mount a configured network share by mountpoint."""
    res = run_command(["mount", mountpoint])
    if res.ok:
        return ActionResult(success=True, message=mountpoint)
    return ActionResult(success=False, message=res.error or f"Failed to mount {mountpoint}")


def unmount_share(mountpoint: str) -> ActionResult:
    """Unmount a network share by mountpoint."""
    res = run_command(["umount", mountpoint])
    if res.ok:
        return ActionResult(success=True, message=mountpoint)
    return ActionResult(success=False, message=res.error or f"Failed to unmount {mountpoint}")
