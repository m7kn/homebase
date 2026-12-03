"""CLI entry point for homebase."""

import argparse
import sys

from homebase import __version__
from homebase.config import AppConfig, load_config
from homebase.core import actions, hardware, network, places, services, storage, system_info
from homebase.ui.app import run_app


def _format_bytes(num_bytes: int | None) -> str:
    if num_bytes is None:
        return "N/A"
    value = float(num_bytes)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024.0 or unit == "TiB":
            return f"{value:.1f} {unit}"
        value /= 1024.0
    return f"{num_bytes} B"


def _run_check_core(config: AppConfig) -> int:
    """Execute every core collector on the live system and print a summary."""
    print(f"homebase v{__version__} - Core Collector Verification")
    print("=" * 56)

    host = system_info.get_host_info()
    print(
        f"[HostInfo] host={host.hostname} os={host.os_name!r} "
        f"kernel={host.kernel} uptime={host.uptime_seconds}s "
        f"user={host.user} session={host.session_type}"
    )

    stor = storage.get_storage_data(
        show_system_mounts=config.general.show_system_mounts,
        force_smart=True,
    )
    print(
        f"[StorageData] disks/roots={len(stor.devices)} "
        f"unmounted_partitions={len(stor.unmounted_partitions)}"
    )
    for dev in stor.devices:
        print(
            f"  - {dev.name} ({dev.dev_type}) size={_format_bytes(dev.size_bytes)} "
            f"tran={dev.transport} smart={dev.smart_status} children={len(dev.children)}"
        )

    hw = hardware.get_hardware_data(force_static=True)
    print(
        f"[HardwareData] cpu={hw.cpu.model!r} "
        f"cores={hw.cpu.physical_cores}P/{hw.cpu.logical_cores}L "
        f"usage={hw.cpu.usage_percent}% load={hw.cpu.load_avg}"
    )
    print(
        f"  memory={_format_bytes(hw.memory.used_bytes)}/{_format_bytes(hw.memory.total_bytes)} "
        f"swap={_format_bytes(hw.memory.swap_used_bytes)}/{_format_bytes(hw.memory.swap_total_bytes)}"
    )
    print(
        f"  gpus={len(hw.gpus)} sensors={len(hw.sensors)} batteries={len(hw.batteries)} "
        f"pci={len(hw.pci_devices)} usb={len(hw.usb_devices)}"
    )
    for gpu in hw.gpus:
        print(
            f"    * GPU: {gpu.name} driver={gpu.driver} "
            f"vram={_format_bytes(gpu.vram_used_bytes)}/{_format_bytes(gpu.vram_total_bytes)} "
            f"temp={gpu.temp_celsius}"
        )

    net = network.get_network_data()
    print(
        f"[NetworkData] interfaces={len(net.interfaces)} "
        f"gateway={net.default_gateway} dns={list(net.dns_servers)} shares={len(net.shares)}"
    )
    for iface in net.interfaces:
        print(
            f"  - {iface.name} [{iface.state}] vpn={iface.is_vpn} "
            f"ipv4={list(iface.ipv4_addrs)}"
        )

    sys_data = services.get_system_data()
    print(
        f"[SystemData] desktop={sys_data.desktop} session={sys_data.session_type} "
        f"python={sys_data.python_version} systemd={sys_data.system_state} "
        f"failed_units={len(sys_data.failed_units)} "
        f"running_services={len(sys_data.running_services)}"
    )

    place_items = places.get_places(config.places)
    existing_places = sum(1 for item in place_items if item.exists)
    print(f"[Places] total={len(place_items)} existing={existing_places}")
    for place in place_items:
        status = _format_bytes(place.avail_bytes) + " free" if place.exists else "missing"
        print(f"  - {place.name}: {place.path} ({status})")

    overview = system_info.get_overview_data(
        show_system_mounts=config.general.show_system_mounts,
        force_static=False,
    )
    print(
        f"[OverviewData] host={overview.host.hostname} drives={len(overview.drives)} "
        f"gpus={len(overview.gpus)} interfaces={len(overview.interfaces)}"
    )

    diag = actions.get_tool_diagnostics(config)
    print("[ToolDiagnostics]")
    for key, val in diag.items():
        print(f"  - {key}: {val}")

    print("=" * 56)
    print("All core collectors executed cleanly.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="homebase",
        description="Keyboard-driven terminal system dashboard for Linux",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--config",
        metavar="PATH",
        default=None,
        help="Path to TOML configuration file",
    )
    parser.add_argument(
        "--category",
        type=int,
        choices=range(1, 7),
        default=None,
        help="Initial category index (1-6)",
    )
    parser.add_argument(
        "--check-core",
        action="store_true",
        help="Run all core data collectors and print summary",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = load_config(args.config)

    if args.check_core:
        return _run_check_core(config)

    initial_category = args.category if args.category is not None else config.general.default_category
    return run_app(config=config, initial_category=initial_category)


if __name__ == "__main__":
    sys.exit(main())
