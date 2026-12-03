"""Centralized, typed UI string bundles for homebase."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SidebarStrings:
    overview: str
    compute: str
    storage: str
    network: str
    devices: str
    services: str
    environment: str
    places: str
    # Compact labels for narrow terminals (width < 90 columns)
    overview_short: str
    compute_short: str
    storage_short: str
    network_short: str
    devices_short: str
    services_short: str
    environment_short: str
    places_short: str


@dataclass(frozen=True)
class FooterStrings:
    global_hints: str
    menu_hints: str
    partition_unmounted_hints: str
    partition_mounted_hints: str
    place_hints: str
    network_share_hints: str
    service_hints: str


@dataclass(frozen=True)
class OverviewStrings:
    host_card_title: str
    drives_card_title: str
    resources_card_title: str
    network_card_title: str
    uptime_label: str
    session_label: str
    unmounted_badge: str
    no_active_network: str


@dataclass(frozen=True)
class StorageStrings:
    mounted_section_title: str
    unmounted_section_title: str
    col_device: str
    col_label: str
    col_fstype: str
    col_size: str
    col_free: str
    col_usage: str
    col_mountpoint: str
    col_smart: str
    smart_unavailable: str
    no_unmounted_drives: str
    SYSTEM_MOUNTS: str
    MOUNTPOINT: str
    SOURCE: str
    OPTIONS: str
    SIZE_OPTIONS: str


@dataclass(frozen=True)
class ComputeStrings:
    cpu_card_title: str
    memory_card_title: str
    gpu_card_title: str
    sensors_card_title: str


@dataclass(frozen=True)
class DevicesStrings:
    battery_card_title: str
    usb_card_title: str
    pci_card_title: str


@dataclass(frozen=True)
class NetworkStrings:
    interfaces_card_title: str
    routing_card_title: str
    shares_card_title: str
    gateway_label: str
    dns_label: str
    no_shares: str


@dataclass(frozen=True)
class ServicesStrings:
    systemd_card_title: str
    failed_units_title: str
    no_failed_units: str
    running_services_title: str
    no_running_services: str
    running_label: str
    failed_label: str


@dataclass(frozen=True)
class EnvironmentStrings:
    runtime_card_title: str
    env_card_title: str
    KEY_VARIABLES: str
    PATH_ENTRIES: str
    ALL_VARIABLES: str
    VARIABLE: str
    VALUE: str
    path_missing: str


@dataclass(frozen=True)
class PlacesStrings:
    places_card_title: str
    col_name: str
    col_path: str
    col_free: str
    missing_dir: str


@dataclass(frozen=True)
class ModalStrings:
    action_menu_title: str
    help_title: str
    unit_status_title: str
    close_hint: str
    act_mount: str
    act_unmount: str
    act_power_off: str
    act_open_fm: str
    act_open_shell: str
    act_copy_uuid: str
    act_copy_path: str
    act_copy_value: str
    act_toggle_hidden: str
    act_refresh: str
    act_quit: str
    confirm_title: str
    confirm_yes: str
    confirm_no: str
    confirm_unmount: str
    confirm_power_off: str


@dataclass(frozen=True)
class StatusMessages:
    copied: str
    mount_success: str
    unmount_success: str
    power_off_success: str
    action_failed: str
    tool_missing: str
    unmount_protected: str
    config_warning: str


@dataclass(frozen=True)
class CommonStrings:
    host_label: str
    os_label: str
    kernel_label: str
    user_label: str
    cpu_label: str
    cores_label: str
    freq_label: str
    governor_label: str
    load_label: str
    memory_label: str
    cached_label: str
    swap_label: str
    gpu_label: str
    vram_label: str
    driver_label: str
    temp_label: str
    util_label: str
    gateway_label: str
    vpn_badge: str
    free_label: str
    used_label: str
    mount_label: str
    unmounted_label: str
    mounted_badge: str
    state_label: str
    mac_label: str
    ipv4_label: str
    ipv6_label: str
    speed_label: str
    traffic_label: str
    desktop_label: str
    shell_label: str
    editor_label: str
    terminal_label: str
    python_label: str
    systemd_state_label: str
    col_interface: str
    col_source: str
    col_fstype: str
    col_slot: str
    col_usb_id: str
    col_bus_dev: str
    col_unit: str
    col_status: str
    no_gpus: str
    no_sensors: str
    no_batteries: str
    no_pci: str
    no_usb: str
    no_interfaces: str
    help_shortcuts_title: str
    help_diagnostics_title: str
    help_shortcuts: tuple[tuple[str, str], ...]
    act_copy_unit: str
    system_mounts_shown: str
    system_mounts_hidden: str
    refreshed: str
    view_not_ready: str
    no_data: str


@dataclass(frozen=True)
class Strings:
    app_title: str
    sidebar: SidebarStrings
    footer: FooterStrings
    overview: OverviewStrings
    storage: StorageStrings
    compute: ComputeStrings
    devices: DevicesStrings
    network: NetworkStrings
    services: ServicesStrings
    environment: EnvironmentStrings
    places: PlacesStrings
    modals: ModalStrings
    status: StatusMessages
    common: CommonStrings


EN = Strings(
    app_title="homebase",
    sidebar=SidebarStrings(
        overview="1 Overview",
        compute="2 Compute",
        storage="3 Storage",
        network="4 Network",
        devices="5 Devices",
        services="6 Services",
        environment="7 Environment",
        places="8 Places",
        overview_short="1 Ovr",
        compute_short="2 Cmp",
        storage_short="3 Str",
        network_short="4 Net",
        devices_short="5 Dev",
        services_short="6 Svc",
        environment_short="7 Env",
        places_short="8 Plc",
    ),
    footer=FooterStrings(
        global_hints="[F10] Menu  [?] Help  [q] Quit",
        menu_hints="[1-8] Category  [Tab/→] Focus Items  [r] Refresh",
        partition_unmounted_hints="[m] Mount  [o] Open  [c] Copy UUID",
        partition_mounted_hints="[u] Unmount  [o] Open  [P] Power-off  [c] Copy UUID",
        place_hints="[Enter/o] Open  [s] Shell  [c] Copy Path",
        network_share_hints="[m] Mount  [u] Unmount  [o] Open  [c] Copy Path",
        service_hints="[Enter] Status & Logs  [c] Copy Unit Name",
    ),
    overview=OverviewStrings(
        host_card_title="System Identity",
        drives_card_title="Drives & Attached Devices",
        resources_card_title="Resource Snapshot",
        network_card_title="Network Status",
        uptime_label="Uptime",
        session_label="Session",
        unmounted_badge="[Unmounted]",
        no_active_network="No active network interfaces",
    ),
    storage=StorageStrings(
        mounted_section_title="Block Devices & Partitions",
        unmounted_section_title="Connected Unmounted Volumes",
        col_device="Device",
        col_label="Label",
        col_fstype="FS Type",
        col_size="Size",
        col_free="Free",
        col_usage="Usage",
        col_mountpoint="Mountpoint",
        col_smart="SMART",
        smart_unavailable="N/A",
        no_unmounted_drives="All connected volumes are mounted.",
        SYSTEM_MOUNTS="System & Virtual Mounts",
        MOUNTPOINT="Mountpoint",
        SOURCE="Source",
        OPTIONS="Options",
        SIZE_OPTIONS="Size / Options",
    ),
    compute=ComputeStrings(
        cpu_card_title="Processor (CPU)",
        memory_card_title="Memory & Swap",
        gpu_card_title="Graphics (GPU)",
        sensors_card_title="Temperatures & Fans",
    ),
    devices=DevicesStrings(
        battery_card_title="Power & Battery",
        usb_card_title="USB Devices",
        pci_card_title="PCIe Controllers & Cards",
    ),
    network=NetworkStrings(
        interfaces_card_title="Network Interfaces",
        routing_card_title="Routing & DNS",
        shares_card_title="Network Shares (SMB / NFS / SSHFS)",
        gateway_label="Default Gateway",
        dns_label="DNS Servers",
        no_shares="No mounted or configured network shares found.",
    ),
    services=ServicesStrings(
        systemd_card_title="Systemd Service Summary",
        failed_units_title="Failed Units",
        no_failed_units="All systemd units are healthy (0 failed).",
        running_services_title="Running Services",
        no_running_services="No running systemd services detected.",
        running_label="Running",
        failed_label="Failed",
    ),
    environment=EnvironmentStrings(
        runtime_card_title="System & Runtime",
        env_card_title="Environment & Tooling",
        KEY_VARIABLES="Key Environment Variables",
        PATH_ENTRIES="PATH Entries",
        ALL_VARIABLES="All Environment Variables",
        VARIABLE="Variable",
        VALUE="Value",
        path_missing="[Missing]",
    ),
    places=PlacesStrings(
        places_card_title="Quick Access Places",
        col_name="Name",
        col_path="Path",
        col_free="Free Space",
        missing_dir="[Missing]",
    ),
    modals=ModalStrings(
        action_menu_title="Actions",
        help_title="Keyboard Shortcuts & Help",
        unit_status_title="Unit Status: {unit}",
        close_hint="[Esc] Close",
        act_mount="Mount volume",
        act_unmount="Unmount volume",
        act_power_off="Safely power off drive",
        act_open_fm="Open in file manager",
        act_open_shell="Open subshell here",
        act_copy_uuid="Copy UUID to clipboard",
        act_copy_path="Copy path to clipboard",
        act_copy_value="Copy value to clipboard",
        act_toggle_hidden="Toggle system mounts visibility",
        act_refresh="Force refresh now",
        act_quit="Quit homebase",
        confirm_title="Confirm action",
        confirm_yes="Yes, proceed",
        confirm_no="No, cancel",
        confirm_unmount="Unmount {target}?",
        confirm_power_off="Safely power off {target}?",
    ),
    status=StatusMessages(
        copied="✓ Copied: {value}",
        mount_success="✓ Mounted: {target}",
        unmount_success="✓ Unmounted: {target}",
        power_off_success="✓ Safely powered off: {device}",
        action_failed="✗ Failed ({action}): {reason}",
        tool_missing="✗ Missing system tool: {tool}",
        unmount_protected="✗ {target} is a protected mountpoint; unmount is disabled",
        config_warning="⚠ Config: {message}",
    ),
    common=CommonStrings(
        host_label="Host",
        os_label="OS",
        kernel_label="Kernel",
        user_label="User",
        cpu_label="CPU",
        cores_label="Cores",
        freq_label="Frequency",
        governor_label="Governor",
        load_label="Load Avg",
        memory_label="Memory",
        cached_label="Cached",
        swap_label="Swap",
        gpu_label="GPU",
        vram_label="VRAM",
        driver_label="Driver",
        temp_label="Temp",
        util_label="Utilization",
        gateway_label="Gateway",
        vpn_badge="[VPN]",
        free_label="free",
        used_label="used",
        mount_label="Mount",
        unmounted_label="Unmounted",
        mounted_badge="[Mounted]",
        state_label="State",
        mac_label="MAC",
        ipv4_label="IPv4",
        ipv6_label="IPv6",
        speed_label="Speed",
        traffic_label="Traffic (RX/TX)",
        desktop_label="Desktop",
        shell_label="Shell",
        editor_label="Editor",
        terminal_label="Terminal",
        python_label="Python",
        systemd_state_label="System State",
        col_interface="Interface",
        col_source="Source",
        col_fstype="Type",
        col_slot="Slot",
        col_usb_id="USB ID",
        col_bus_dev="Bus/Dev",
        col_unit="Unit",
        col_status="Status",
        no_gpus="No GPUs detected.",
        no_sensors="No hardware sensors detected.",
        no_batteries="No batteries detected (desktop / AC power).",
        no_pci="No PCIe devices reported.",
        no_usb="No USB devices reported.",
        no_interfaces="No network interfaces detected.",
        help_shortcuts_title="Keyboard Shortcuts",
        help_diagnostics_title="Detected System Tools",
        help_shortcuts=(
            ("1 - 8", "Jump directly to category 1..8"),
            ("Up / Down, j / k", "Move cursor in sidebar or active view"),
            ("Tab, Right / l", "Focus main content panel"),
            ("Shift+Tab, Left / h", "Return focus to sidebar"),
            ("Enter / o", "Open mount/place in file manager, or view unit logs (Services)"),
            ("s", "Open interactive subshell at selected path"),
            ("m / u", "Mount / Unmount selected partition or network share"),
            ("P (Shift+P)", "Safely power off selected drive (udisksctl)"),
            ("c", "Copy primary identifier (UUID, IP, unit, path, value)"),
            (". (Dot)", "Toggle visibility of system mounts (/boot, tmpfs, loop)"),
            ("r / F5", "Force refresh active view now"),
            ("F10 / Space / :", "Open context-sensitive Actions menu"),
            ("? / F1", "Open Keyboard Shortcuts & Help"),
            ("Esc", "Close modal or return focus to sidebar"),
            ("q / Ctrl+C", "Quit homebase"),
        ),
        act_copy_unit="Copy unit name to clipboard",
        system_mounts_shown="✓ System mounts shown",
        system_mounts_hidden="✓ System mounts hidden",
        refreshed="✓ Refreshed",
        view_not_ready="View not implemented yet.",
        no_data="No data available.",
    ),
)

LOCALES: dict[str, Strings] = {
    "en": EN,
}


def get_strings(lang: str = "en") -> Strings:
    """Return the immutable string bundle for the requested language code."""
    return LOCALES.get(lang.lower(), EN)
