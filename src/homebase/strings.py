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
    config: str
    settings: str
    # Compact labels for narrow terminals (width < 90 columns)
    overview_short: str
    compute_short: str
    storage_short: str
    network_short: str
    devices_short: str
    services_short: str
    environment_short: str
    places_short: str
    config_short: str
    settings_short: str


@dataclass(frozen=True)
class FooterStrings:
    global_hints: str
    menu_hints: str
    partition_unmounted_hints: str
    partition_mounted_hints: str
    place_hints: str
    trash_hints: str
    network_hints: str
    network_share_hints: str
    service_hints: str
    scheduled_hints: str
    bluetooth_hints: str
    listening_port_hints: str
    container_hints: str
    environment_hints: str
    config_hints: str
    settings_hints: str
    auto_refresh_label: str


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
    reboot_label: str
    reboot_required_badge: str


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
    zfs_status_title: str
    subvolume_label: str
    io_card_title: str
    col_scheduler: str
    col_trim: str
    trim_supported: str
    trim_unsupported: str
    trim_unknown: str
    io_no_devices: str


@dataclass(frozen=True)
class ComputeStrings:
    cpu_card_title: str
    memory_card_title: str
    gpu_card_title: str
    sensors_card_title: str
    power_profile_label: str
    available_profiles_label: str
    no_power_profiles: str
    top_processes_card_title: str
    top_cpu_label: str
    top_memory_label: str
    no_processes: str
    col_cpu: str
    col_memory: str


@dataclass(frozen=True)
class DevicesStrings:
    battery_card_title: str
    usb_card_title: str
    pci_card_title: str
    bluetooth_card_title: str
    audio_card_title: str
    no_bluetooth: str
    no_bluetooth_devices: str
    no_audio_output: str
    bluetooth_off: str
    bluetooth_on: str
    bluetooth_blocked: str
    audio_muted: str
    bt_connected: str
    bt_paired: str
    bt_trusted: str
    bt_available: str
    bt_rssi: str


@dataclass(frozen=True)
class NetworkStrings:
    interfaces_card_title: str
    routing_card_title: str
    shares_card_title: str
    gateway_label: str
    dns_label: str
    no_shares: str
    listening_ports_card_title: str
    vpn_card_title: str
    no_listening_ports: str
    no_vpn: str
    diagnostics_title: str
    col_protocol: str
    col_bind: str
    col_port: str
    col_process: str
    col_pid: str
    vpn_state_label: str
    vpn_self_label: str
    vpn_exit_label: str
    vpn_peers_label: str
    vpn_interfaces_label: str
    diag_gateway_reachable: str
    diag_dns_resolution: str
    diag_resolved: str
    diag_public_ipv4: str
    diag_public_ipv6: str
    yes: str
    no: str
    ok: str
    failed: str


@dataclass(frozen=True)
class ServicesStrings:
    systemd_card_title: str
    failed_units_title: str
    no_failed_units: str
    running_services_title: str
    no_running_services: str
    running_label: str
    failed_label: str
    user_units_label: str
    system_units_label: str
    scope_label: str
    containers_card_title: str
    container_logs_title: str
    no_containers: str
    no_container_runtime: str
    col_container_name: str
    col_container_image: str
    col_container_state: str
    col_container_ports: str
    scheduled_card_title: str
    timers_title: str
    cron_title: str
    no_timers: str
    no_cron: str
    col_next_run: str
    col_last_run: str
    col_activates: str
    col_schedule: str
    col_command: str
    col_scope: str
    timers_mode_label: str
    units_mode_label: str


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
    col_size: str
    col_items: str
    missing_dir: str
    size_not_calculated: str
    trash_name: str
    trash_empty: str
    trash_items: str
    trash_size: str


@dataclass(frozen=True)
class SysConfigStrings:
    params_card_title: str
    system_files_card_title: str
    user_files_card_title: str
    col_key: str
    col_value: str
    col_source: str
    col_name: str
    col_path: str
    col_scope: str
    col_size: str
    col_modified: str
    col_readable: str
    scope_system: str
    scope_user: str
    readable_yes: str
    readable_no: str
    no_params: str
    no_files: str
    preview_title: str
    preview_unreadable: str
    preview_truncated: str
    preview_sensitive: str
    param_preview_title: str


@dataclass(frozen=True)
class SettingsStrings:
    title: str
    hint: str
    edit_title: str
    edit_hint: str
    invalid_value: str
    open_file_action: str
    reload_action: str
    reset_action: str
    edit_setting_action: str
    confirm_reset: str
    reset_done: str
    reloaded: str
    list_empty: str
    custom_place_format: str
    value_default: str
    type_bool: str
    type_enum: str
    type_float: str
    type_int: str
    type_string: str
    type_color: str
    type_list: str
    type_custom: str
    allowed_prefix: str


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
    act_connect: str
    act_disconnect: str
    act_bluetooth_on: str
    act_bluetooth_off: str
    act_remove_device: str
    act_start_container: str
    act_stop_container: str
    act_restart_container: str
    act_mount_iso: str
    act_export_report: str
    act_set_power_profile: str
    act_run_diagnostics: str
    theme_title: str
    theme_hint: str
    theme_presets: tuple[tuple[str, str], ...]
    act_theme: str
    confirm_remove_device: str
    confirm_container_action: str
    filter_hint: str
    act_edit_editor: str
    act_open_folder: str
    act_empty_trash: str
    act_preview_file: str
    act_view_details: str
    confirm_empty_trash: str
    file_preview_title: str
    file_unreadable_notice: str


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
    bluetooth_connected: str
    bluetooth_disconnected: str
    bluetooth_powered_on: str
    bluetooth_powered_off: str
    bluetooth_device_removed: str
    power_profile_set: str
    container_action_success: str
    connectivity_running: str
    dir_size_running: str
    dir_size_result: str
    iso_mounted: str
    report_saved: str
    report_failed: str
    theme_saved: str
    theme_save_failed: str
    working: str
    working_target: str
    missing_directory: str
    config_reloaded: str
    config_reload_failed: str
    settings_saved: str
    settings_save_failed: str
    trash_emptied: str
    trash_empty_already: str
    editor_missing: str
    edit_started: str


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
    col_name: str
    col_type: str
    col_battery: str
    col_device: str
    col_protocol: str
    col_bind: str
    col_port: str
    col_process: str
    col_pid: str
    container_runtime_label: str
    volume_label: str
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
    scheduler_label: str
    trim_label: str
    next_run_label: str
    last_run_label: str
    activates_label: str
    col_cpu: str
    col_memory: str
    col_schedule: str
    col_command: str
    col_next_run: str
    col_last_run: str
    col_activates: str
    col_scheduler: str
    col_trim: str
    col_items: str
    col_modified: str
    col_readable: str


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
    sysconfig: SysConfigStrings
    settings: SettingsStrings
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
        config="9 Config",
        settings="10 Settings",
        overview_short="1 Ovr",
        compute_short="2 Cmp",
        storage_short="3 Str",
        network_short="4 Net",
        devices_short="5 Dev",
        services_short="6 Svc",
        environment_short="7 Env",
        places_short="8 Plc",
        config_short="9 Cfg",
        settings_short="10 Set",
    ),
    footer=FooterStrings(
        global_hints="[F10] Menu  [?] Help  [/] Filter  [,/F2] Settings  [t] Theme  [e] Export  [q] Quit",
        menu_hints="[1-9,0] Category  [Tab/→] Focus Items  [r] Refresh",
        partition_unmounted_hints="[m] Mount  [o] Open  [c] Copy UUID",
        partition_mounted_hints="[u] Unmount  [o] Open  [P] Power-off  [c] Copy UUID",
        place_hints="[Enter/o] Open  [s] Shell  [c] Copy Path  [d] Size",
        trash_hints="[Enter/o] Open  [s] Shell  [c] Copy Path  [d] Size  [F10] Empty Trash",
        network_hints="[n] Test  [c] Copy",
        network_share_hints="[m] Mount  [u] Unmount  [o] Open  [s] Shell  [c] Copy  [n] Test",
        service_hints="[Enter] Status & Logs  [c] Copy Unit  [U] User/Sys  [T] Timers",
        scheduled_hints="[Enter] Details  [c] Copy  [T] Units/Containers",
        bluetooth_hints="[Enter/o] Connect/Disconnect  [c] Copy MAC  [F10] Actions",
        listening_port_hints="[c] Copy bind:port  [n] Test",
        container_hints="[Enter/o] Logs  [c] Copy name  [F10] Actions",
        environment_hints="[c] Copy Value",
        config_hints="[Enter] Preview  [o] Edit  [c] Copy Path  [F10] Actions",
        settings_hints="[Enter/Space] Toggle  [←/→] Change  [o] Config File  [F10] Actions",
        auto_refresh_label="Auto: {interval}s",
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
        reboot_label="Reboot",
        reboot_required_badge="Reboot required",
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
        zfs_status_title="ZFS Pool Health",
        subvolume_label="Subvolume",
        io_card_title="I/O Scheduler & TRIM",
        col_scheduler="Scheduler",
        col_trim="TRIM",
        trim_supported="Supported",
        trim_unsupported="Unsupported",
        trim_unknown="—",
        io_no_devices="No physical disks reported.",
    ),
    compute=ComputeStrings(
        cpu_card_title="Processor (CPU)",
        memory_card_title="Memory & Swap",
        gpu_card_title="Graphics (GPU)",
        sensors_card_title="Temperatures & Fans",
        power_profile_label="Power Profile",
        available_profiles_label="Available Profiles",
        no_power_profiles="Power profiles are not available on this system.",
        top_processes_card_title="Top Processes",
        top_cpu_label="Top CPU",
        top_memory_label="Top Memory",
        no_processes="No process data available.",
        col_cpu="CPU %",
        col_memory="Memory",
    ),
    devices=DevicesStrings(
        battery_card_title="Power & Battery",
        usb_card_title="USB Devices",
        pci_card_title="PCIe Controllers & Cards",
        bluetooth_card_title="Bluetooth",
        audio_card_title="Audio Output",
        no_bluetooth="No Bluetooth adapter detected.",
        no_bluetooth_devices="No Bluetooth devices detected.",
        no_audio_output="No default audio output detected.",
        bluetooth_off="Off",
        bluetooth_on="On",
        bluetooth_blocked="Blocked",
        audio_muted="Muted",
        bt_connected="Connected",
        bt_paired="Paired",
        bt_trusted="Trusted",
        bt_available="Available",
        bt_rssi="RSSI {value}",
    ),
    network=NetworkStrings(
        interfaces_card_title="Network Interfaces",
        routing_card_title="Routing & DNS",
        shares_card_title="Network Shares (SMB / NFS / SSHFS)",
        gateway_label="Default Gateway",
        dns_label="DNS Servers",
        no_shares="No mounted or configured network shares found.",
        listening_ports_card_title="Listening Ports",
        vpn_card_title="VPN Status",
        no_listening_ports="No listening TCP/UDP ports found.",
        no_vpn="No active WireGuard or Tailscale interface detected.",
        diagnostics_title="Connectivity Diagnostics",
        col_protocol="Protocol",
        col_bind="Bind Address",
        col_port="Port",
        col_process="Process",
        col_pid="PID",
        vpn_state_label="State",
        vpn_self_label="Self IP",
        vpn_exit_label="Exit Node",
        vpn_peers_label="Peers",
        vpn_interfaces_label="Interfaces",
        diag_gateway_reachable="Gateway reachable",
        diag_dns_resolution="DNS resolution",
        diag_resolved="Resolved",
        diag_public_ipv4="Public IPv4",
        diag_public_ipv6="Public IPv6",
        yes="yes",
        no="no",
        ok="ok",
        failed="failed",
    ),
    services=ServicesStrings(
        systemd_card_title="Systemd Service Summary",
        failed_units_title="Failed Units",
        no_failed_units="All systemd units are healthy (0 failed).",
        running_services_title="Running Services",
        no_running_services="No running systemd services detected.",
        running_label="Running",
        failed_label="Failed",
        user_units_label="User Units",
        system_units_label="System Units",
        scope_label="Scope",
        containers_card_title="Containers",
        container_logs_title="Container Logs: {name}",
        no_containers="No containers found.",
        no_container_runtime="No Docker or Podman runtime detected.",
        col_container_name="Name",
        col_container_image="Image",
        col_container_state="State",
        col_container_ports="Ports",
        scheduled_card_title="Scheduled Timers & Cron",
        timers_title="Systemd Timers",
        cron_title="Cron Jobs",
        no_timers="No systemd timers found.",
        no_cron="No cron jobs found.",
        col_next_run="Next Run",
        col_last_run="Last Run",
        col_activates="Activates",
        col_schedule="Schedule",
        col_command="Command",
        col_scope="Scope",
        timers_mode_label="Timers & Cron",
        units_mode_label="Units & Containers",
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
        col_size="Size",
        col_items="Items",
        missing_dir="[Missing]",
        size_not_calculated="—",
        trash_name="Trash",
        trash_empty="Empty Trash",
        trash_items="{count} items",
        trash_size="{size}",
    ),
    sysconfig=SysConfigStrings(
        params_card_title="Active System Parameters",
        system_files_card_title="System Configurations (/etc)",
        user_files_card_title="User Configurations (~/.config)",
        col_key="Key",
        col_value="Value",
        col_source="Source",
        col_name="Name",
        col_path="Path",
        col_scope="Scope",
        col_size="Size",
        col_modified="Modified",
        col_readable="Readable",
        scope_system="system",
        scope_user="user",
        readable_yes="yes",
        readable_no="no",
        no_params="No system parameters detected.",
        no_files="No configuration files found.",
        preview_title="Preview: {name}",
        preview_unreadable="[Unreadable] This file cannot be read with the current permissions.",
        preview_truncated="[Truncated] Preview limited to {limit} bytes.",
        preview_sensitive="[Masked] Sensitive-looking values are masked in this preview.",
        param_preview_title="Parameter: {key}",
    ),
    settings=SettingsStrings(
        title="Settings",
        hint="[Up/Down/j/k] Select  [Enter/Space] Toggle  [←/→] Change  [o] Edit config  [F10] Actions",
        edit_title="Edit setting: {key}",
        edit_hint="[Enter] Save  [Esc] Cancel",
        invalid_value="✗ Invalid value for {key}: {reason}",
        open_file_action="Edit config.toml in $EDITOR",
        reload_action="Reload config.toml",
        reset_action="Reset config.toml to defaults",
        edit_setting_action="Edit selected setting",
        confirm_reset="Reset config.toml to the documented defaults? This overwrites your settings.",
        reset_done="✓ Configuration reset to defaults",
        reloaded="✓ Configuration reloaded",
        list_empty="(empty)",
        custom_place_format="Name=Path entries separated by commas or semicolons",
        value_default="(preset default)",
        type_bool="true / false",
        type_enum="one of",
        type_float="number",
        type_int="integer",
        type_string="text",
        type_color="color name or #rrggbb (empty = preset)",
        type_list="comma-separated list",
        type_custom="Name=Path entries",
        allowed_prefix="Allowed",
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
        act_connect="Connect device",
        act_disconnect="Disconnect device",
        act_bluetooth_on="Turn Bluetooth on",
        act_bluetooth_off="Turn Bluetooth off",
        act_remove_device="Remove Bluetooth device",
        act_start_container="Start container",
        act_stop_container="Stop container",
        act_restart_container="Restart container",
        act_mount_iso="Mount ISO image",
        act_export_report="Export diagnostic report",
        act_set_power_profile="Set power profile",
        act_run_diagnostics="Run connectivity diagnostics",
        theme_title="Theme Picker",
        theme_hint="[Up/Down/j/k] Live preview  [Enter/Esc] Save & close",
        theme_presets=(
            ("dark", "Dark"),
            ("solarized", "Solarized"),
            ("light", "Light"),
            ("catppuccin", "Catppuccin Mocha"),
            ("tokyo-night", "Tokyo Night"),
            ("nord", "Nord"),
            ("gruvbox", "Gruvbox Dark"),
            ("dracula", "Dracula"),
        ),
        act_theme="Theme picker (live preview)",
        confirm_remove_device="Remove Bluetooth device {target}?",
        confirm_container_action="{action} container {target}?",
        filter_hint="[Esc] Clear filter  [Enter] Lock filter",
        act_edit_editor="Edit in $EDITOR",
        act_open_folder="Open containing folder",
        act_empty_trash="Empty Trash",
        act_preview_file="Preview file",
        act_view_details="View details",
        confirm_empty_trash="Permanently delete all items in the Trash?",
        file_preview_title="Preview: {name}",
        file_unreadable_notice="[Unreadable] This file cannot be read with the current permissions.",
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
        bluetooth_connected="✓ Connected: {target}",
        bluetooth_disconnected="✓ Disconnected: {target}",
        bluetooth_powered_on="✓ Bluetooth powered on",
        bluetooth_powered_off="✓ Bluetooth powered off",
        bluetooth_device_removed="✓ Removed Bluetooth device: {target}",
        power_profile_set="✓ Power profile set: {profile}",
        container_action_success="✓ {action}: {target}",
        connectivity_running="… Running connectivity diagnostics",
        dir_size_running="… Calculating directory size: {target}",
        dir_size_result="✓ {target}: {size}",
        iso_mounted="✓ Mounted ISO: {target}",
        report_saved="✓ Report saved: {target}",
        report_failed="✗ Report export failed: {reason}",
        theme_saved="✓ Theme saved: {preset}",
        theme_save_failed="✗ Could not save theme: {reason}",
        working="… {action}",
        working_target="… {action}: {target}",
        missing_directory="Missing directory: {target}",
        config_reloaded="✓ Config reloaded",
        config_reload_failed="⚠ Config reload failed: {reason}",
        settings_saved="✓ Saved: {key} = {value}",
        settings_save_failed="✗ Could not save setting: {reason}",
        trash_emptied="✓ Trash emptied ({count} items)",
        trash_empty_already="Trash is already empty",
        editor_missing="✗ Missing editor: {tool}",
        edit_started="… Opening editor: {target}",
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
        col_name="Name",
        col_type="Type",
        col_battery="Battery",
        col_device="Device",
        col_protocol="Protocol",
        col_bind="Bind",
        col_port="Port",
        col_process="Process",
        col_pid="PID",
        container_runtime_label="Container Runtime",
        volume_label="Volume",
        no_gpus="No GPUs detected.",
        no_sensors="No hardware sensors detected.",
        no_batteries="No batteries detected (desktop / AC power).",
        no_pci="No PCIe devices reported.",
        no_usb="No USB devices reported.",
        no_interfaces="No network interfaces detected.",
        help_shortcuts_title="Keyboard Shortcuts",
        help_diagnostics_title="Detected System Tools",
        help_shortcuts=(
            ("1 - 9, 0", "Jump directly to category 1..9 (9 = Config) or 0 = Settings"),
            ("Up / Down, j / k", "Move cursor in sidebar or active view"),
            ("g / G", "Jump to top / bottom of the active list"),
            ("/", "Filter the active list incrementally (Esc clears, Enter locks)"),
            (", / F2", "Open Category 10 (Settings) to edit every config.toml option"),
            ("t", "Open the live-preview theme picker"),
            ("Tab, Right / l", "Focus main content panel"),
            ("Shift+Tab, Left / h", "Return focus to sidebar"),
            ("Enter / o", "Open, preview a config file, or edit it in $EDITOR (Config)"),
            ("s", "Open interactive subshell at selected path"),
            ("m / u", "Mount / Unmount selected partition or network share"),
            ("P (Shift+P)", "Safely power off selected drive (udisksctl)"),
            ("c", "Copy primary identifier (UUID, IP, unit, MAC, path, value)"),
            ("d", "Calculate directory size for the selected place (Places)"),
            ("n", "Run on-demand network connectivity diagnostics (Network)"),
            ("U (Shift+u)", "Toggle system / user systemd units (Services)"),
            ("T (Shift+t)", "Toggle Units/Containers and Scheduled Timers & Cron (Services)"),
            ("e", "Export a diagnostic report to ~/homebase-report.md"),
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
        scheduler_label="I/O Scheduler",
        trim_label="TRIM",
        next_run_label="Next Run",
        last_run_label="Last Run",
        activates_label="Activates",
        col_cpu="CPU %",
        col_memory="Memory",
        col_schedule="Schedule",
        col_command="Command",
        col_next_run="Next Run",
        col_last_run="Last Run",
        col_activates="Activates",
        col_scheduler="Scheduler",
        col_trim="TRIM",
        col_items="Items",
        col_modified="Modified",
        col_readable="Readable",
    ),
)

LOCALES: dict[str, Strings] = {
    "en": EN,
}


def get_strings(lang: str = "en") -> Strings:
    """Return the immutable string bundle for the requested language code."""
    return LOCALES.get(lang.lower(), EN)
