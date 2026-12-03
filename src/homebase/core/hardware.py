"""Hardware topology collector (CPU, memory, GPU, sensors, batteries, PCIe, USB)."""

from pathlib import Path
import shlex

from homebase.core import system_info
from homebase.core.runner import run_command
from homebase.models import BatteryInfo, HardwareData, PciDevice, UsbDevice

_PCI_CACHE: tuple[PciDevice, ...] | None = None
_USB_CACHE: tuple[UsbDevice, ...] | None = None


def get_batteries() -> tuple[BatteryInfo, ...]:
    """Read battery capacity and charging status from sysfs power_supply."""
    ps_root = Path("/sys/class/power_supply")
    if not ps_root.is_dir():
        return ()

    batteries: list[BatteryInfo] = []
    for bat_dir in sorted(ps_root.glob("BAT*")):
        cap_file = bat_dir / "capacity"
        status_file = bat_dir / "status"
        try:
            capacity = int(cap_file.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            continue
        try:
            status = status_file.read_text(encoding="utf-8").strip() or "Unknown"
        except OSError:
            status = "Unknown"
        batteries.append(
            BatteryInfo(
                name=bat_dir.name,
                capacity_percent=max(0, min(100, capacity)),
                status=status,
            )
        )
    return tuple(batteries)


def get_pci_devices(*, force_refresh: bool = False) -> tuple[PciDevice, ...]:
    """Collect PCIe devices via `lspci -mm` using shlex token parsing."""
    global _PCI_CACHE
    if _PCI_CACHE is not None and not force_refresh:
        return _PCI_CACHE

    res = run_command(["lspci", "-mm"])
    if not res.ok or not res.stdout.strip():
        _PCI_CACHE = ()
        return _PCI_CACHE

    devices: list[PciDevice] = []
    for line in res.stdout.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        try:
            tokens = shlex.split(stripped)
        except ValueError:
            continue
        if len(tokens) >= 4:
            devices.append(
                PciDevice(
                    slot=tokens[0],
                    device_class=tokens[1],
                    vendor=tokens[2],
                    device=tokens[3],
                )
            )

    _PCI_CACHE = tuple(devices)
    return _PCI_CACHE


def get_usb_devices(*, force_refresh: bool = False) -> tuple[UsbDevice, ...]:
    """Collect connected USB devices via `lsusb`."""
    global _USB_CACHE
    if _USB_CACHE is not None and not force_refresh:
        return _USB_CACHE

    res = run_command(["lsusb"])
    if not res.ok or not res.stdout.strip():
        _USB_CACHE = ()
        return _USB_CACHE

    devices: list[UsbDevice] = []
    for line in res.stdout.splitlines():
        # Example: "Bus 001 Device 004: ID 2357:0604 TP-Link TP-Link UB500 Adapter"
        parts = line.strip().split(None, 6)
        if len(parts) >= 6 and parts[0] == "Bus" and parts[2] == "Device" and parts[4] == "ID":
            bus = parts[1]
            device = parts[3].rstrip(":")
            usb_id = parts[5]
            description = parts[6] if len(parts) > 6 else ""
            devices.append(
                UsbDevice(
                    bus=bus,
                    device=device,
                    usb_id=usb_id,
                    description=description,
                )
            )

    _USB_CACHE = tuple(devices)
    return _USB_CACHE


def get_hardware_data(*, force_static: bool = False) -> HardwareData:
    """Collect full hardware snapshot combining dynamic metrics and cached buses."""
    return HardwareData(
        cpu=system_info.get_cpu_info(),
        memory=system_info.get_memory_info(),
        gpus=system_info.get_gpu_info(force_static=force_static),
        sensors=system_info.get_sensors(),
        batteries=get_batteries(),
        pci_devices=get_pci_devices(force_refresh=force_static),
        usb_devices=get_usb_devices(force_refresh=force_static),
    )
