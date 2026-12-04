"""Network interfaces, routing, DNS, shares, ports, VPN, and diagnostics collector."""

from pathlib import Path
import re
import socket
from typing import Any
import urllib.request

from homebase.config import NetworkConfig
from homebase.core.runner import check_tool, run_command, run_json
from homebase.models import (
    ActionResult,
    ConnectivityReport,
    ListeningPort,
    NetworkData,
    NetworkInterface,
    NetworkShare,
    VpnStatus,
)

_VPN_PREFIXES = ("wg", "tun", "tap", "tailscale", "ppp", "vpn")
_VIRTUAL_PREFIXES = ("veth", "docker", "virbr", "br-")
_NET_FSTYPES = frozenset({"cifs", "smb3", "nfs", "nfs4", "fuse.sshfs", "sshfs"})
_SS_PROCESS = re.compile(r'users:\(\("([^"]+)",pid=(\d+)')
_PROC_IPV4 = re.compile(r"^[0-9A-Fa-f]{8}$")
_PROC_IPV6 = re.compile(r"^[0-9A-Fa-f]{32}$")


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


def _split_socket_address(value: str) -> tuple[str, int | None]:
    """Split an ss/proc socket address into a bind address and numeric port."""
    text = value.strip()
    if not text:
        return "", None
    if text.startswith("["):
        host, _, rest = text.partition("]")
        host = host[1:]
        port_text = rest.lstrip(":").split(":", 1)[0]
    else:
        host, _, port_text = text.rpartition(":")
        if not host:
            host = text
            port_text = ""
    host = host.split("%", 1)[0]
    if host in ("*", "0.0.0.0", "::", "[::]"):
        host = "0.0.0.0" if host in ("*", "0.0.0.0") else "::"
    try:
        port = int(port_text)
    except ValueError:
        port = None
    return host, port


def _parse_ss_ports(output: str) -> tuple[ListeningPort, ...]:
    ports: list[ListeningPort] = []
    for line in output.splitlines():
        parts = line.split()
        if len(parts) < 5:
            continue
        protocol = parts[0].upper()
        if protocol not in ("TCP", "UDP"):
            continue
        bind_address, port = _split_socket_address(parts[4])
        if port is None:
            continue
        process = ""
        pid: int | None = None
        match = _SS_PROCESS.search(line)
        if match:
            process = match.group(1)
            try:
                pid = int(match.group(2))
            except ValueError:
                pid = None
        ports.append(
            ListeningPort(
                protocol=protocol,
                bind_address=bind_address,
                port=port,
                process=process,
                pid=pid,
            )
        )
    return tuple(ports)


def _decode_proc_address(value: str) -> str | None:
    try:
        if _PROC_IPV4.match(value):
            packed = bytes.fromhex(value)
            return ".".join(str(byte) for byte in packed[::-1])
        if _PROC_IPV6.match(value):
            raw = b"".join(
                bytes.fromhex(value[index : index + 8])[::-1]
                for index in range(0, 32, 8)
            )
            return socket.inet_ntop(socket.AF_INET6, raw)
    except (ValueError, OSError):
        return None
    return None


def _parse_proc_ports() -> tuple[ListeningPort, ...]:
    ports: list[ListeningPort] = []
    for path, protocol in (
        (Path("/proc/net/tcp"), "TCP"),
        (Path("/proc/net/tcp6"), "TCP"),
        (Path("/proc/net/udp"), "UDP"),
        (Path("/proc/net/udp6"), "UDP"),
    ):
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines[1:]:
            parts = line.split()
            if len(parts) < 4:
                continue
            state = parts[3].upper()
            if protocol == "TCP" and state != "0A":
                continue
            local = parts[1]
            address_hex, _, port_hex = local.partition(":")
            bind_address = _decode_proc_address(address_hex)
            try:
                port = int(port_hex, 16)
            except ValueError:
                continue
            if bind_address is None:
                continue
            ports.append(
                ListeningPort(
                    protocol=protocol,
                    bind_address=bind_address,
                    port=port,
                    process="",
                    pid=None,
                )
            )
    return tuple(ports)


def _is_localhost(address: str) -> bool:
    return address.startswith("127.") or address in ("::1", "localhost")


def get_listening_ports(config: NetworkConfig | None = None) -> tuple[ListeningPort, ...]:
    """Collect listening TCP/UDP sockets via ss with a /proc fallback."""
    filters = config if config is not None else NetworkConfig()
    if not filters.show_listening_ports:
        return ()

    res = run_command(["ss", "-tulnpH"])
    ports = _parse_ss_ports(res.stdout) if res.ok else ()
    if not ports and not res.ok:
        ports = _parse_proc_ports()

    if filters.hide_localhost_ports:
        ports = tuple(port for port in ports if not _is_localhost(port.bind_address))

    return tuple(
        sorted(ports, key=lambda port: (port.protocol, port.port, port.bind_address))
    )


def _probe_gateway(gateway: str | None, timeout: float) -> bool:
    if not gateway or gateway.startswith("dev "):
        return False
    for port in (53, 443, 80):
        try:
            with socket.create_connection((gateway, port), timeout=timeout):
                return True
        except OSError:
            continue
    return False


def _query_public_ip(url: str, timeout: float) -> str | None:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            value = response.read(128).decode("utf-8", errors="replace").strip()
            return value or None
    except Exception:  # network probes must never break the diagnostics flow
        return None


def run_connectivity_check(
    timeout: float,
    *,
    domain: str = "example.com",
    check_public_ip: bool = False,
) -> ConnectivityReport:
    """Run on-demand gateway, DNS, and optional public-IP diagnostics."""
    gateway = _get_default_gateway()
    messages: list[str] = []

    gateway_ok = _probe_gateway(gateway, timeout)
    messages.append(
        "Default gateway reachable" if gateway_ok else "Default gateway unreachable"
    )

    resolved: list[str] = []
    dns_ok = False
    try:
        results = socket.getaddrinfo(domain, 443, type=socket.SOCK_STREAM)
        for result in results:
            address = result[4][0]
            if address not in resolved:
                resolved.append(address)
        dns_ok = bool(resolved)
    except OSError as exc:
        messages.append(f"DNS resolution failed: {exc}")
    if dns_ok:
        messages.append(f"Resolved {domain} to {len(resolved)} address(es)")

    public_ipv4: str | None = None
    public_ipv6: str | None = None
    if check_public_ip:
        public_ipv4 = _query_public_ip("https://api.ipify.org", timeout)
        public_ipv6 = _query_public_ip("https://api64.ipify.org", timeout)
        if public_ipv4:
            messages.append(f"Public IPv4: {public_ipv4}")
        if public_ipv6:
            messages.append(f"Public IPv6: {public_ipv6}")

    return ConnectivityReport(
        gateway=gateway,
        gateway_ok=gateway_ok,
        dns_ok=dns_ok,
        resolved_addresses=tuple(resolved),
        public_ipv4=public_ipv4,
        public_ipv6=public_ipv6,
        messages=tuple(messages),
    )


def _tailscale_vpn_status() -> VpnStatus | None:
    data, res = run_json(["tailscale", "status", "--json"])
    if not res.ok or not isinstance(data, dict):
        return None

    state = str(data.get("BackendState") or "unknown")
    self_info = data.get("Self")
    self_ip: str | None = None
    if isinstance(self_info, dict):
        addresses = self_info.get("TailscaleIPs")
        if isinstance(addresses, list) and addresses:
            self_ip = str(addresses[0])

    peers = data.get("Peer")
    peers_total = 0
    peers_online = 0
    exit_node: str | None = None
    if isinstance(peers, dict):
        peers_total = len(peers)
        for peer in peers.values():
            if not isinstance(peer, dict):
                continue
            online = bool(peer.get("Online"))
            if online:
                peers_online += 1
            if peer.get("ExitNode") and online:
                exit_node = str(peer.get("HostName") or peer.get("DNSName") or "")
    exit_status = data.get("ExitNodeStatus")
    if exit_node is None and isinstance(exit_status, dict):
        addresses = exit_status.get("TailscaleIPs")
        if isinstance(addresses, list) and addresses:
            exit_node = str(addresses[0])

    return VpnStatus(
        backend="tailscale",
        state=state,
        self_ip=self_ip,
        exit_node=exit_node or None,
        peers_online=peers_online,
        peers_total=peers_total,
        interfaces=("tailscale0",),
    )


def _wireguard_vpn_status() -> VpnStatus | None:
    interfaces_res = run_command(["wg", "show", "interfaces"])
    if not interfaces_res.ok:
        return None
    interfaces = tuple(interfaces_res.stdout.split())
    if not interfaces:
        return None

    peers_total = 0
    show_res = run_command(["wg", "show"])
    if show_res.ok:
        peers_total = sum(
            1 for line in show_res.stdout.splitlines() if line.strip().startswith("peer:")
        )
    return VpnStatus(
        backend="wireguard",
        state="active",
        peers_total=peers_total,
        interfaces=interfaces,
    )


def get_vpn_status() -> VpnStatus | None:
    """Return Tailscale status when available, otherwise WireGuard interface data."""
    if check_tool("tailscale"):
        status = _tailscale_vpn_status()
        if status is not None:
            return status
    if check_tool("wg"):
        return _wireguard_vpn_status()
    return None


def get_network_data(config: NetworkConfig | None = None) -> NetworkData:
    """Collect interfaces, routing, DNS, shares, listening ports, and VPN status."""
    filters = config if config is not None else NetworkConfig()
    return NetworkData(
        interfaces=_get_interfaces(filters),
        default_gateway=_get_default_gateway(),
        dns_servers=_get_dns_servers(),
        shares=_get_network_shares(),
        listening_ports=get_listening_ports(filters),
        vpn=get_vpn_status(),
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
