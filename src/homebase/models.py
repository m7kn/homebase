"""Immutable data models shared between core collectors and UI views."""

from dataclasses import dataclass, field
from typing import Literal


@dataclass(frozen=True)
class HostInfo:
    hostname: str
    os_name: str
    kernel: str
    uptime_seconds: int
    user: str
    session_type: str


@dataclass(frozen=True)
class BlockDevice:
    name: str
    kname: str
    pkname: str | None
    dev_type: str               # "disk", "part", "crypt", "lvm", "rom"
    label: str | None
    uuid: str | None
    fstype: str | None
    size_bytes: int
    used_bytes: int | None
    avail_bytes: int | None
    use_percent: float | None
    mountpoint: str | None
    hotplug: bool
    removable: bool
    read_only: bool
    transport: str | None       # "nvme", "sata", "usb", etc.
    model: str | None
    smart_status: str           # "OK", "WARN", "FAILING", "Disabled", "N/A", "—"
    btrfs_subvolume: str | None = None
    btrfs_compress: str | None = None
    io_scheduler: str | None = None
    trim_supported: bool | None = None
    children: tuple["BlockDevice", ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class SystemMount:
    mountpoint: str
    source: str
    fstype: str
    options: str
    size: str = "—"


@dataclass(frozen=True)
class StorageData:
    devices: tuple[BlockDevice, ...]
    unmounted_partitions: tuple[BlockDevice, ...]
    system_mounts: list[SystemMount] = field(default_factory=list)
    zfs_status: str | None = None


@dataclass(frozen=True)
class CpuInfo:
    model: str
    physical_cores: int
    logical_cores: int
    current_mhz: float | None
    min_mhz: float | None
    max_mhz: float | None
    governor: str | None
    usage_percent: float
    load_avg: tuple[float, float, float]
    power_profile: str | None = None
    available_profiles: tuple[str, ...] = ()


@dataclass(frozen=True)
class MemoryInfo:
    total_bytes: int
    available_bytes: int
    used_bytes: int
    cached_bytes: int
    swap_total_bytes: int
    swap_used_bytes: int


@dataclass(frozen=True)
class GpuInfo:
    name: str
    driver: str | None
    vram_used_bytes: int | None
    vram_total_bytes: int | None
    temp_celsius: float | None
    utilization_percent: float | None


@dataclass(frozen=True)
class SensorReading:
    chip: str
    label: str
    value: float
    unit: str                   # "°C" or "RPM"


@dataclass(frozen=True)
class BatteryInfo:
    name: str
    capacity_percent: int
    status: str                 # "Charging", "Discharging", "Full", "Unknown"


@dataclass(frozen=True)
class PciDevice:
    slot: str
    device_class: str
    vendor: str
    device: str


@dataclass(frozen=True)
class UsbDevice:
    bus: str
    device: str
    usb_id: str
    description: str


@dataclass(slots=True)
class BluetoothController:
    interface: str
    address: str
    alias: str
    powered: bool
    soft_blocked: bool = False
    hard_blocked: bool = False


@dataclass(slots=True)
class BluetoothDevice:
    mac: str
    name: str
    category: str
    connected: bool
    paired: bool
    trusted: bool
    battery_percent: int | None = None
    rssi: int | None = None


@dataclass(slots=True)
class AudioOutput:
    name: str
    volume_percent: int | None = None
    muted: bool = False
    backend: str = ""


@dataclass(slots=True)
class ProcessInfo:
    pid: int
    name: str
    cpu_percent: float
    rss_bytes: int


@dataclass(frozen=True)
class ComputeInfo:
    cpu: CpuInfo
    memory: MemoryInfo
    gpus: tuple[GpuInfo, ...]
    sensors: tuple[SensorReading, ...]
    top_cpu_processes: tuple[ProcessInfo, ...] = ()
    top_memory_processes: tuple[ProcessInfo, ...] = ()


@dataclass(frozen=True)
class DevicesInfo:
    batteries: tuple[BatteryInfo, ...]
    pci_devices: tuple[PciDevice, ...]
    usb_devices: tuple[UsbDevice, ...]
    bluetooth_controllers: tuple[BluetoothController, ...] = ()
    bluetooth_devices: tuple[BluetoothDevice, ...] = ()
    audio_output: AudioOutput | None = None


@dataclass(frozen=True)
class NetworkInterface:
    name: str
    state: str                  # "UP", "DOWN", "UNKNOWN"
    mac: str | None
    ipv4_addrs: tuple[str, ...]
    ipv6_addrs: tuple[str, ...]
    speed_mbps: int | None
    rx_bytes: int
    tx_bytes: int
    is_vpn: bool


@dataclass(frozen=True)
class NetworkShare:
    source: str
    mountpoint: str
    fstype: str                 # "cifs", "nfs", "nfs4", "fuse.sshfs"
    is_mounted: bool


@dataclass(slots=True)
class ListeningPort:
    protocol: str
    bind_address: str
    port: int
    process: str
    pid: int | None = None


@dataclass(slots=True)
class ConnectivityReport:
    gateway: str | None = None
    gateway_ok: bool = False
    dns_ok: bool = False
    resolved_addresses: tuple[str, ...] = ()
    public_ipv4: str | None = None
    public_ipv6: str | None = None
    messages: tuple[str, ...] = ()


@dataclass(slots=True)
class VpnStatus:
    backend: str
    state: str
    self_ip: str | None = None
    exit_node: str | None = None
    peers_online: int = 0
    peers_total: int = 0
    interfaces: tuple[str, ...] = ()


@dataclass(frozen=True)
class NetworkData:
    interfaces: tuple[NetworkInterface, ...]
    default_gateway: str | None
    dns_servers: tuple[str, ...]
    shares: tuple[NetworkShare, ...]
    listening_ports: tuple[ListeningPort, ...] = ()
    vpn: VpnStatus | None = None


@dataclass(frozen=True)
class SystemdUnit:
    name: str
    load_state: str
    active_state: str
    sub_state: str
    description: str


@dataclass(slots=True)
class ContainerInfo:
    id: str
    name: str
    image: str
    state: str
    status: str
    ports: str
    runtime: str


@dataclass(slots=True)
class ScheduledTimer:
    unit: str
    next_run: str
    last_run: str
    activates: str
    scope: str = "system"


@dataclass(slots=True)
class CronEntry:
    schedule: str
    command: str
    source: str


@dataclass(slots=True)
class ScheduledTasks:
    timers: tuple[ScheduledTimer, ...] = ()
    cron: tuple[CronEntry, ...] = ()
    scope: str = "system"


@dataclass(frozen=True)
class ServicesInfo:
    system_state: str
    failed_units: tuple[SystemdUnit, ...]
    running_services: tuple[SystemdUnit, ...]
    scope: str = "system"
    containers: tuple[ContainerInfo, ...] = ()
    container_runtime: str | None = None
    scheduled: ScheduledTasks | None = None


@dataclass(frozen=True)
class EnvironmentInfo:
    os_name: str
    kernel: str
    uptime_seconds: int
    desktop: str
    session_type: str
    shell: str
    editor: str
    terminal: str
    python_version: str
    key_variables: list[tuple[str, str]]
    path_entries: list[tuple[str, bool]]
    all_variables: list[tuple[str, str]]


@dataclass(frozen=True)
class PlaceItem:
    name: str
    path: str
    exists: bool
    avail_bytes: int | None
    total_bytes: int | None
    is_trash: bool = False
    trash_items: int | None = None
    trash_bytes: int | None = None


@dataclass(slots=True)
class SystemParamEntry:
    key: str
    value: str
    source: str


@dataclass(slots=True)
class ConfigFileEntry:
    name: str
    path: str
    scope: Literal["system", "user"]
    size_bytes: int | None
    modified: str
    readable: bool


@dataclass(slots=True)
class SysConfigSnapshot:
    params: tuple[SystemParamEntry, ...]
    system_files: tuple[ConfigFileEntry, ...]
    user_files: tuple[ConfigFileEntry, ...]


@dataclass(frozen=True)
class OverviewData:
    host: HostInfo
    drives: tuple[BlockDevice, ...]
    cpu: CpuInfo
    memory: MemoryInfo
    gpus: tuple[GpuInfo, ...]
    interfaces: tuple[NetworkInterface, ...]
    default_gateway: str | None
    reboot_required: bool = False
    reboot_reason: str | None = None


@dataclass(frozen=True)
class ActionResult:
    success: bool
    message: str
    needs_auth: bool = False
