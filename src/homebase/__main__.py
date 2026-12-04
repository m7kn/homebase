"""CLI entry point for homebase."""

import argparse
from dataclasses import replace
from importlib.metadata import PackageNotFoundError, version as package_version
from pathlib import Path
import sys

from homebase.config import (
    AppConfig,
    StorageConfig,
    detect_default_file_manager,
    load_config,
    render_default_config,
    resolve_config_path,
    view_id_for_name,
    write_default_config,
)
from homebase.core import (
    actions,
    compute,
    devices,
    environment,
    export,
    network,
    places,
    runner,
    services,
    storage,
    sysconfig,
    system_info,
)
from homebase.ui.app import run_app


def _detect_version() -> str:
    """Resolve the installed version, with a safe fallback for one-file builds."""
    try:
        return package_version("homebase")
    except PackageNotFoundError:
        return "0.4.0"


__version__ = _detect_version()


def _format_bytes(num_bytes: int | None, *, unit_system: str = "binary") -> str:
    if num_bytes is None:
        return "N/A"
    value = float(num_bytes)
    step = 1000.0 if unit_system == "decimal" else 1024.0
    units = (
        ("B", "KB", "MB", "GB", "TB")
        if unit_system == "decimal"
        else ("B", "KiB", "MiB", "GiB", "TiB")
    )
    for unit in units:
        if value < step or unit == units[-1]:
            return f"{value:.1f} {unit}"
        value /= step
    return f"{num_bytes} B"


_COMPLETION_FLAGS = (
    "--category",
    "--export",
    "--config",
    "--init-config",
    "--print-config",
    "--check-core",
    "--completions",
    "--version",
    "--help",
    "--force",
)


def render_completions(shell: str) -> str:
    """Return a ready-to-source completion script for the requested shell."""
    formats = " ".join(export.VALID_FORMATS)
    categories = " ".join(str(index) for index in range(1, 11))
    flags = " ".join(_COMPLETION_FLAGS)
    if shell == "bash":
        return f"""_homebase_completions() {{
    local cur="${{COMP_WORDS[COMP_CWORD]}}"
    case "$cur" in
        --export) COMPREPLY=( $(compgen -W "{formats}" -- "$cur") );;
        --completions) COMPREPLY=( $(compgen -W "bash zsh fish" -- "$cur") );;
        --category) COMPREPLY=( $(compgen -W "{categories}" -- "$cur") );;
        *) COMPREPLY=( $(compgen -W "{flags}" -- "$cur") );;
    esac
}}
complete -F _homebase_completions homebase
"""
    if shell == "zsh":
        return f"""#compdef homebase
_homebase() {{
    _arguments \\
        '--category[Initial category index (1-10)]:category:({categories})' \\
        '--export[Export a diagnostic report]:format:({formats})' \\
        '--config[Path to TOML configuration file]:file:_files' \\
        '--init-config[Write the default config template and exit]' \\
        '--print-config[Print the default config template and exit]' \\
        '--check-core[Run all core collectors and print a summary]' \\
        '--completions[Print a shell completion script]:shell:(bash zsh fish)' \\
        '--force[Overwrite an existing config with --init-config]' \\
        '--version[Show version and exit]' \\
        '--help[Show help and exit]'
}}
_homebase "$@"
"""
    if shell == "fish":
        lines = [
            "complete -c homebase -s h -l help -d 'Show help and exit'",
            "complete -c homebase -l version -d 'Show version and exit'",
            f"complete -c homebase -l category -d 'Initial category index (1-10)' -xa '{categories}'",
            f"complete -c homebase -l export -d 'Export a diagnostic report' -xa '{formats}'",
            "complete -c homebase -l config -d 'Path to TOML configuration file' -r",
            "complete -c homebase -l init-config -d 'Write the default config template and exit'",
            "complete -c homebase -l print-config -d 'Print the default config template and exit'",
            "complete -c homebase -l check-core -d 'Run all core collectors and print a summary'",
            "complete -c homebase -l completions -d 'Print a shell completion script' -xa 'bash zsh fish'",
            "complete -c homebase -l force -d 'Overwrite an existing config with --init-config'",
        ]
        return "\n".join(lines) + "\n"
    return ""



def _run_check_core(config: AppConfig) -> int:
    """Execute every core collector on the live system and print a summary."""
    unit_system = config.compute.unit_system
    print(f"homebase v{__version__} - Core Collector Verification")
    print("=" * 56)

    host = system_info.get_host_info()
    print(
        f"[HostInfo] host={host.hostname} os={host.os_name!r} "
        f"kernel={host.kernel} uptime={host.uptime_seconds}s "
        f"user={host.user} session={host.session_type}"
    )

    stor = storage.get_storage_data(
        config=config.storage,
        include_smart=True,
        force_smart=True,
    )
    print(
        f"[StorageData] disks/roots={len(stor.devices)} "
        f"unmounted_partitions={len(stor.unmounted_partitions)}"
    )
    for dev in stor.devices:
        print(
            f"  - {dev.name} ({dev.dev_type}) size={_format_bytes(dev.size_bytes, unit_system=unit_system)} "
            f"tran={dev.transport} smart={dev.smart_status} children={len(dev.children)}"
        )

    comp = compute.get_compute_data(force_static=True, config=config.compute)
    print(
        f"[ComputeInfo] cpu={comp.cpu.model!r} "
        f"cores={comp.cpu.physical_cores}P/{comp.cpu.logical_cores}L "
        f"usage={comp.cpu.usage_percent}% load={comp.cpu.load_avg}"
    )
    print(
        f"  memory={_format_bytes(comp.memory.used_bytes, unit_system=unit_system)}"
        f"/{_format_bytes(comp.memory.total_bytes, unit_system=unit_system)} "
        f"swap={_format_bytes(comp.memory.swap_used_bytes, unit_system=unit_system)}"
        f"/{_format_bytes(comp.memory.swap_total_bytes, unit_system=unit_system)}"
    )
    print(f"  gpus={len(comp.gpus)} sensors={len(comp.sensors)}")
    print(f"  top_cpu_processes={len(comp.top_cpu_processes)} top_memory_processes={len(comp.top_memory_processes)}")
    for process in comp.top_cpu_processes:
        print(
            f"    * PID {process.pid} {process.name}: "
            f"{process.cpu_percent:.1f}% CPU, "
            f"{_format_bytes(process.rss_bytes, unit_system=unit_system)} RSS"
        )
    for gpu in comp.gpus:
        print(
            f"    * GPU: {gpu.name} driver={gpu.driver} "
            f"vram={_format_bytes(gpu.vram_used_bytes, unit_system=unit_system)}"
            f"/{_format_bytes(gpu.vram_total_bytes, unit_system=unit_system)} "
            f"temp={gpu.temp_celsius}"
        )

    dev_info = devices.get_devices_data(force_static=True, config=config.devices)
    print(
        f"[DevicesInfo] batteries={len(dev_info.batteries)} "
        f"pci={len(dev_info.pci_devices)} usb={len(dev_info.usb_devices)} "
        f"bluetooth_controllers={len(dev_info.bluetooth_controllers)} "
        f"bluetooth_devices={len(dev_info.bluetooth_devices)} "
        f"audio={'yes' if dev_info.audio_output else 'no'}"
    )

    net = network.get_network_data(config.network)
    print(
        f"[NetworkData] interfaces={len(net.interfaces)} "
        f"gateway={net.default_gateway} dns={list(net.dns_servers)} shares={len(net.shares)} "
        f"listening_ports={len(net.listening_ports)} vpn={net.vpn.backend if net.vpn else 'none'}"
    )
    for iface in net.interfaces:
        print(
            f"  - {iface.name} [{iface.state}] vpn={iface.is_vpn} "
            f"ipv4={list(iface.ipv4_addrs)}"
        )

    svc = services.get_services_data(config.services)
    print(
        f"[ServicesInfo] systemd={svc.system_state} "
        f"failed_units={len(svc.failed_units)} "
        f"running_services={len(svc.running_services)} "
        f"containers={len(svc.containers)} runtime={svc.container_runtime or 'none'}"
    )
    scheduled = services.get_scheduled_tasks()
    print(
        f"[ScheduledTasks] timers={len(scheduled.timers)} "
        f"cron={len(scheduled.cron)} scope={scheduled.scope}"
    )

    env = environment.get_environment_data(config.environment)
    print(
        f"[EnvironmentInfo] os={env.os_name!r} kernel={env.kernel} "
        f"uptime={env.uptime_seconds}s desktop={env.desktop} session={env.session_type} "
        f"shell={env.shell} python={env.python_version} "
        f"path_entries={len(env.path_entries)}"
    )

    place_items = places.get_places(config.places)
    existing_places = sum(1 for item in place_items if item.exists)
    print(f"[Places] total={len(place_items)} existing={existing_places}")
    for place in place_items:
        status = (
            _format_bytes(place.avail_bytes, unit_system=unit_system) + " free"
            if place.exists
            else "missing"
        )
        print(f"  - {place.name}: {place.path} ({status})")
        if place.is_trash:
            print(
                f"    Trash: {place.trash_items or 0} items, "
                f"{_format_bytes(place.trash_bytes, unit_system=unit_system)}"
            )

    sys_snapshot = sysconfig.get_sysconfig_snapshot(config.sysconfig)
    print(
        f"[SysConfigSnapshot] params={len(sys_snapshot.params)} "
        f"system_files={len(sys_snapshot.system_files)} "
        f"user_files={len(sys_snapshot.user_files)}"
    )
    for param in sys_snapshot.params:
        print(f"  - {param.key}: {param.value} ({param.source})")

    overview = system_info.get_overview_data(
        config=config,
        show_system_mounts=False,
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


def _init_config(path: Path, *, force: bool) -> int:
    """Create the config file from the default template."""
    if path.is_file() and not force:
        print(
            f"Config already exists: {path}\n"
            "Refusing to overwrite. Use --force to replace it.",
            file=sys.stderr,
        )
        return 1
    try:
        write_default_config(path, force=force)
    except OSError as exc:
        print(f"Failed to write config: {exc}", file=sys.stderr)
        return 1
    print(f"Wrote default configuration to {path}")
    return 0


def _detected_default_config() -> AppConfig:
    """Build an in-memory config from detected defaults without any file."""
    file_manager, file_manager_terminal = detect_default_file_manager()
    return replace(
        AppConfig(),
        storage=replace(
            StorageConfig(),
            file_manager=file_manager,
            file_manager_terminal=file_manager_terminal,
        ),
    )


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
        "--init-config",
        action="store_true",
        help="Write the default config template to the config path and exit",
    )
    parser.add_argument(
        "--print-config",
        action="store_true",
        help="Print the default config template to stdout and exit",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite an existing config file when used with --init-config",
    )
    parser.add_argument(
        "--category",
        type=int,
        choices=range(1, 11),
        default=None,
        help="Initial category index (1-10)",
    )
    parser.add_argument(
        "--check-core",
        action="store_true",
        help="Run all core data collectors and print summary",
    )
    parser.add_argument(
        "--completions",
        choices=("bash", "zsh", "fish"),
        default=None,
        help="Print a ready-to-source shell completion script and exit",
    )
    parser.add_argument(
        "--export",
        choices=export.VALID_FORMATS,
        default=None,
        help="Print a full diagnostic report in the requested format and exit",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.print_config:
        sys.stdout.write(render_default_config())
        return 0

    if args.completions:
        sys.stdout.write(render_completions(args.completions))
        return 0

    if args.init_config:
        return _init_config(resolve_config_path(args.config), force=args.force)

    config_path = resolve_config_path(args.config)
    if not config_path.is_file():
        try:
            write_default_config(config_path)
        except OSError as exc:
            config = _detected_default_config()
            warning = f"could not create {config_path}: {exc}"
        else:
            config, warning = load_config(args.config)
    else:
        config, warning = load_config(args.config)
    runner.set_default_timeout(config.general.command_timeout)

    if warning:
        print(f"warning: {warning}", file=sys.stderr)

    if args.export:
        sys.stdout.write(export.export_report(config, args.export))
        return 0

    if args.check_core:
        return _run_check_core(config)

    initial_category = (
        args.category
        if args.category is not None
        else view_id_for_name(config.general.default_view)
    )
    return run_app(
        config=config,
        initial_category=initial_category,
        warning=warning,
        config_path=config_path,
    )


if __name__ == "__main__":
    sys.exit(main())
