"""Diagnostic report collection and JSON/Markdown serialization."""

from dataclasses import asdict
from datetime import datetime
import json
from typing import Any

from homebase.config import AppConfig
from homebase.core import (
    compute,
    devices,
    environment,
    network,
    places,
    services,
    storage,
    system_info,
)
from homebase.models import EnvironmentInfo

VALID_FORMATS = ("json", "md")


def _format_value(value: Any) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, (list, tuple)):
        return ", ".join(_format_value(item) for item in value) or "—"
    if isinstance(value, dict):
        return ", ".join(f"{key}={_format_value(val)}" for key, val in value.items())
    return str(value)


def _table(headers: list[str], rows: list[list[Any]]) -> str:
    if not rows:
        return "_No entries._\n"
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(_format_value(cell) for cell in row) + " |")
    return "\n".join(lines) + "\n"


def _key_values(mapping: dict[str, Any]) -> str:
    return "\n".join(f"- **{key}:** {_format_value(value)}" for key, value in mapping.items()) + "\n"


def _masked_environment(data: EnvironmentInfo, config: AppConfig) -> dict[str, Any]:
    """Serialize environment data, re-applying the sensitive-value masking rules."""
    payload = asdict(data)
    filters = config.environment
    payload["key_variables"] = [
        [name, environment.mask_value(name, value, filters)]
        for name, value in payload.get("key_variables", [])
    ]
    payload["all_variables"] = [
        [name, environment.mask_value(name, value, filters)]
        for name, value in payload.get("all_variables", [])
    ]
    return payload


def _flatten_block_devices(
    devices_list: list[dict[str, Any]],
    *,
    depth: int = 0,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for device in devices_list:
        rows.append({**device, "depth": depth})
        children = device.get("children")
        if isinstance(children, list):
            rows.extend(_flatten_block_devices(children, depth=depth + 1))
    return rows


def collect_report(config: AppConfig) -> dict[str, Any]:
    """Collect every view's snapshot into one serializable report dictionary."""
    host = system_info.get_host_info()
    overview = system_info.get_overview_data(config=config)
    compute_data = compute.get_compute_data(config=config.compute)
    storage_data = storage.get_storage_data(config=config.storage)
    network_data = network.get_network_data(config.network)
    devices_data = devices.get_devices_data(config=config.devices)
    services_data = services.get_services_data(config.services)
    environment_data = environment.get_environment_data(config.environment)
    place_items = places.get_places(config.places)

    return {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "host": asdict(host),
        "overview": asdict(overview),
        "compute": asdict(compute_data),
        "storage": asdict(storage_data),
        "network": asdict(network_data),
        "devices": asdict(devices_data),
        "services": asdict(services_data),
        "environment": _masked_environment(environment_data, config),
        "places": [asdict(item) for item in place_items],
    }


def render_report_json(report: dict[str, Any]) -> str:
    """Serialize a report dictionary as pretty-printed JSON."""
    return json.dumps(report, indent=2, ensure_ascii=False, default=str)


def render_report_markdown(report: dict[str, Any]) -> str:
    """Serialize a report dictionary as a human-readable Markdown document."""
    sections: list[str] = [
        "# homebase diagnostic report",
        "",
        f"Generated: {_format_value(report.get('generated_at'))}",
        "",
        "## System",
        "",
        _key_values(report.get("host", {})),
        "## Overview",
        "",
        _key_values(
            {
                "Drives": len(report.get("overview", {}).get("drives", [])),
                "GPUs": len(report.get("overview", {}).get("gpus", [])),
                "Interfaces": len(report.get("overview", {}).get("interfaces", [])),
                "Reboot required": report.get("overview", {}).get("reboot_required"),
                "Reboot reason": report.get("overview", {}).get("reboot_reason"),
            }
        ),
    ]

    compute_section = report.get("compute", {})
    cpu = compute_section.get("cpu", {})
    memory = compute_section.get("memory", {})
    sections.extend(
        [
            "## Compute",
            "",
            _key_values(
                {
                    "CPU": cpu.get("model"),
                    "Physical cores": cpu.get("physical_cores"),
                    "Logical cores": cpu.get("logical_cores"),
                    "Governor": cpu.get("governor"),
                    "Power profile": cpu.get("power_profile"),
                    "Usage percent": cpu.get("usage_percent"),
                    "Memory total": memory.get("total_bytes"),
                    "Memory used": memory.get("used_bytes"),
                    "Swap used": memory.get("swap_used_bytes"),
                }
            ),
            "### GPUs",
            "",
            _table(
                ["Name", "Driver", "VRAM used", "VRAM total", "Temp", "Utilization"],
                [
                    [
                        gpu.get("name"),
                        gpu.get("driver"),
                        gpu.get("vram_used_bytes"),
                        gpu.get("vram_total_bytes"),
                        gpu.get("temp_celsius"),
                        gpu.get("utilization_percent"),
                    ]
                    for gpu in compute_section.get("gpus", [])
                ],
            ),
            "### Sensors",
            "",
            _table(
                ["Chip", "Label", "Value", "Unit"],
                [
                    [item.get("chip"), item.get("label"), item.get("value"), item.get("unit")]
                    for item in compute_section.get("sensors", [])
                ],
            ),
        ]
    )

    storage_section = report.get("storage", {})
    block_rows = _flatten_block_devices(storage_section.get("devices", []))
    sections.extend(
        [
            "## Storage",
            "",
            _table(
                ["Device", "Type", "FS", "Size", "Used", "Free", "Mountpoint", "SMART", "Subvolume"],
                [
                    [
                        ("  " * int(item.get("depth", 0))) + str(item.get("name") or ""),
                        item.get("dev_type"),
                        item.get("fstype"),
                        item.get("size_bytes"),
                        item.get("used_bytes"),
                        item.get("avail_bytes"),
                        item.get("mountpoint"),
                        item.get("smart_status"),
                        item.get("btrfs_subvolume"),
                    ]
                    for item in block_rows
                ],
            ),
            f"**ZFS status:** {_format_value(storage_section.get('zfs_status'))}",
            "",
        ]
    )

    network_section = report.get("network", {})
    vpn = network_section.get("vpn") or {}
    sections.extend(
        [
            "## Network",
            "",
            f"**Default gateway:** {_format_value(network_section.get('default_gateway'))}",
            "",
            f"**DNS servers:** {_format_value(network_section.get('dns_servers'))}",
            "",
            "### Interfaces",
            "",
            _table(
                ["Interface", "State", "MAC", "IPv4", "IPv6", "Speed", "VPN"],
                [
                    [
                        item.get("name"),
                        item.get("state"),
                        item.get("mac"),
                        item.get("ipv4_addrs"),
                        item.get("ipv6_addrs"),
                        item.get("speed_mbps"),
                        item.get("is_vpn"),
                    ]
                    for item in network_section.get("interfaces", [])
                ],
            ),
            "### Listening Ports",
            "",
            _table(
                ["Protocol", "Bind", "Port", "Process", "PID"],
                [
                    [
                        item.get("protocol"),
                        item.get("bind_address"),
                        item.get("port"),
                        item.get("process"),
                        item.get("pid"),
                    ]
                    for item in network_section.get("listening_ports", [])
                ],
            ),
            "### Shares",
            "",
            _table(
                ["Source", "Mountpoint", "Type", "Mounted"],
                [
                    [
                        item.get("source"),
                        item.get("mountpoint"),
                        item.get("fstype"),
                        item.get("is_mounted"),
                    ]
                    for item in network_section.get("shares", [])
                ],
            ),
            "### VPN",
            "",
            _key_values(
                {
                    "Backend": vpn.get("backend"),
                    "State": vpn.get("state"),
                    "Self IP": vpn.get("self_ip"),
                    "Exit node": vpn.get("exit_node"),
                    "Peers online": vpn.get("peers_online"),
                    "Peers total": vpn.get("peers_total"),
                    "Interfaces": vpn.get("interfaces"),
                }
            ),
        ]
    )

    devices_section = report.get("devices", {})
    sections.extend(
        [
            "## Devices",
            "",
            "### Batteries",
            "",
            _table(
                ["Name", "Capacity", "Status"],
                [
                    [item.get("name"), item.get("capacity_percent"), item.get("status")]
                    for item in devices_section.get("batteries", [])
                ],
            ),
            "### USB",
            "",
            _table(
                ["USB ID", "Bus", "Device", "Description"],
                [
                    [
                        item.get("usb_id"),
                        item.get("bus"),
                        item.get("device"),
                        item.get("description"),
                    ]
                    for item in devices_section.get("usb_devices", [])
                ],
            ),
            "### PCI",
            "",
            _table(
                ["Slot", "Class", "Vendor", "Device"],
                [
                    [
                        item.get("slot"),
                        item.get("device_class"),
                        item.get("vendor"),
                        item.get("device"),
                    ]
                    for item in devices_section.get("pci_devices", [])
                ],
            ),
            "### Bluetooth Controllers",
            "",
            _table(
                ["Interface", "Address", "Alias", "Powered", "Soft blocked", "Hard blocked"],
                [
                    [
                        item.get("interface"),
                        item.get("address"),
                        item.get("alias"),
                        item.get("powered"),
                        item.get("soft_blocked"),
                        item.get("hard_blocked"),
                    ]
                    for item in devices_section.get("bluetooth_controllers", [])
                ],
            ),
            "### Bluetooth Devices",
            "",
            _table(
                ["Name", "Type", "MAC", "Battery", "RSSI", "Connected", "Paired", "Trusted"],
                [
                    [
                        item.get("name"),
                        item.get("category"),
                        item.get("mac"),
                        item.get("battery_percent"),
                        item.get("rssi"),
                        item.get("connected"),
                        item.get("paired"),
                        item.get("trusted"),
                    ]
                    for item in devices_section.get("bluetooth_devices", [])
                ],
            ),
            "### Audio Output",
            "",
            _key_values(devices_section.get("audio_output") or {}),
        ]
    )

    services_section = report.get("services", {})
    sections.extend(
        [
            "## Services",
            "",
            _key_values(
                {
                    "Scope": services_section.get("scope"),
                    "Systemd state": services_section.get("system_state"),
                    "Container runtime": services_section.get("container_runtime"),
                }
            ),
            "### Failed Units",
            "",
            _table(
                ["Unit", "Load", "Active", "Sub", "Description"],
                [
                    [
                        item.get("name"),
                        item.get("load_state"),
                        item.get("active_state"),
                        item.get("sub_state"),
                        item.get("description"),
                    ]
                    for item in services_section.get("failed_units", [])
                ],
            ),
            "### Running Services",
            "",
            _table(
                ["Unit", "Load", "Active", "Sub", "Description"],
                [
                    [
                        item.get("name"),
                        item.get("load_state"),
                        item.get("active_state"),
                        item.get("sub_state"),
                        item.get("description"),
                    ]
                    for item in services_section.get("running_services", [])
                ],
            ),
            "### Containers",
            "",
            _table(
                ["Name", "Image", "State", "Status", "Ports", "Runtime"],
                [
                    [
                        item.get("name"),
                        item.get("image"),
                        item.get("state"),
                        item.get("status"),
                        item.get("ports"),
                        item.get("runtime"),
                    ]
                    for item in services_section.get("containers", [])
                ],
            ),
        ]
    )

    environment_section = report.get("environment", {})
    sections.extend(
        [
            "## Environment",
            "",
            _key_values(
                {
                    "OS": environment_section.get("os_name"),
                    "Kernel": environment_section.get("kernel"),
                    "Desktop": environment_section.get("desktop"),
                    "Session": environment_section.get("session_type"),
                    "Shell": environment_section.get("shell"),
                    "Editor": environment_section.get("editor"),
                    "Terminal": environment_section.get("terminal"),
                    "Python": environment_section.get("python_version"),
                }
            ),
            "### Key Variables",
            "",
            _table(
                ["Variable", "Value"],
                [
                    [name, value]
                    for name, value in environment_section.get("key_variables", [])
                ],
            ),
            "### PATH Entries",
            "",
            _table(
                ["Path", "Exists"],
                [
                    [entry, exists]
                    for entry, exists in environment_section.get("path_entries", [])
                ],
            ),
            "### All Variables",
            "",
            _table(
                ["Variable", "Value"],
                [
                    [name, value]
                    for name, value in environment_section.get("all_variables", [])
                ],
            ),
        ]
    )

    sections.extend(
        [
            "## Places",
            "",
            _table(
                ["Name", "Path", "Exists", "Available", "Total"],
                [
                    [
                        item.get("name"),
                        item.get("path"),
                        item.get("exists"),
                        item.get("avail_bytes"),
                        item.get("total_bytes"),
                    ]
                    for item in report.get("places", [])
                ],
            ),
        ]
    )

    return "\n".join(sections).rstrip() + "\n"


def export_report(config: AppConfig, fmt: str) -> str:
    """Collect a report and render it in the requested format."""
    report = collect_report(config)
    if fmt == "json":
        return render_report_json(report)
    if fmt == "md":
        return render_report_markdown(report)
    raise ValueError(f"Unsupported export format: {fmt}")
