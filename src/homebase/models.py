"""Immutable data models shared between core collectors and UI views."""

from dataclasses import dataclass, field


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


@dataclass(frozen=True)
class ComputeInfo:
    cpu: CpuInfo
    memory: MemoryInfo
    gpus: tuple[GpuInfo, ...]
    sensors: tuple[SensorReading, ...]


@dataclass(frozen=True)
class DevicesInfo:
    batteries: tuple[BatteryInfo, ...]
    pci_devices: tuple[PciDevice, ...]
    usb_devices: tuple[UsbDevice, ...]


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


@dataclass(frozen=True)
class NetworkData:
    interfaces: tuple[NetworkInterface, ...]
    default_gateway: str | None
    dns_servers: tuple[str, ...]
    shares: tuple[NetworkShare, ...]


@dataclass(frozen=True)
class SystemdUnit:
    name: str
    load_state: str
    active_state: str
    sub_state: str
    description: str


@dataclass(frozen=True)
class ServicesInfo:
    system_state: str
    failed_units: tuple[SystemdUnit, ...]
    running_services: tuple[SystemdUnit, ...]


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


@dataclass(frozen=True)
class OverviewData:
    host: HostInfo
    drives: tuple[BlockDevice, ...]
    cpu: CpuInfo
    memory: MemoryInfo
    gpus: tuple[GpuInfo, ...]
    interfaces: tuple[NetworkInterface, ...]
    default_gateway: str | None


@dataclass(frozen=True)
class ActionResult:
    success: bool
    message: str
    needs_auth: bool = False
