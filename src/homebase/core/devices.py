"""Connected device collector (batteries, PCIe, USB, Bluetooth, and audio)."""

from pathlib import Path
import re
import shlex

from homebase.config import DevicesConfig
from homebase.core.runner import check_tool, run_command
from homebase.models import (
    ActionResult,
    AudioOutput,
    BatteryInfo,
    BluetoothController,
    BluetoothDevice,
    DevicesInfo,
    PciDevice,
    UsbDevice,
)

_PCI_CACHE: tuple[PciDevice, ...] | None = None
_USB_CACHE: tuple[UsbDevice, ...] | None = None
_BATTERY_LINE = re.compile(r"Battery Percentage:\s*(?:0x([0-9A-Fa-f]+)|(\d+))")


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


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None


def _parse_yes_no(value: str | None) -> bool:
    return bool(value and value.strip().lower() == "yes")


def _rfkill_blocks() -> tuple[bool, bool]:
    """Return (soft_blocked, hard_blocked) for the first Bluetooth rfkill switch."""
    root = Path("/sys/class/rfkill")
    if not root.is_dir():
        return False, False
    for entry in sorted(root.glob("rfkill*")):
        if _read_text(entry / "type") != "bluetooth":
            continue
        soft = _read_text(entry / "soft") == "1"
        hard = _read_text(entry / "hard") == "1"
        return soft, hard
    return False, False


def _bluetooth_adapters() -> tuple[str, ...]:
    root = Path("/sys/class/bluetooth")
    if not root.is_dir():
        return ()
    return tuple(sorted(entry.name for entry in root.glob("hci*")))


def get_bluetooth_controllers() -> tuple[BluetoothController, ...]:
    """Collect Bluetooth adapters from sysfs and ``bluetoothctl show``."""
    adapters = _bluetooth_adapters()
    soft_blocked, hard_blocked = _rfkill_blocks()
    if not adapters:
        return ()

    show = run_command(["bluetoothctl", "show"])
    address = ""
    alias = ""
    powered = False
    if show.ok:
        for line in show.stdout.splitlines():
            stripped = line.strip()
            if stripped.startswith("Controller "):
                parts = stripped.split()
                if len(parts) >= 2:
                    address = parts[1]
                continue
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip()
            if key == "Alias":
                alias = value
            elif key == "Name" and not alias:
                alias = value
            elif key == "Powered":
                powered = _parse_yes_no(value)

    controllers: list[BluetoothController] = []
    for index, adapter in enumerate(adapters):
        controllers.append(
            BluetoothController(
                interface=adapter,
                address=address if index == 0 and address else "—",
                alias=alias if index == 0 and alias else adapter,
                powered=powered if index == 0 else False,
                soft_blocked=soft_blocked,
                hard_blocked=hard_blocked,
            )
        )
    return tuple(controllers)


def _bluetooth_category(icon: str) -> str:
    value = icon.lower()
    if "audio" in value or "headset" in value or "headphone" in value:
        return "Audio"
    if "mouse" in value:
        return "Mouse"
    if "keyboard" in value:
        return "Keyboard"
    if "phone" in value:
        return "Phone"
    if "game" in value or "joystick" in value or "controller" in value:
        return "Controller"
    return "Device"


def _battery_from_sysfs(mac: str) -> int | None:
    root = Path("/sys/class/power_supply")
    if not root.is_dir():
        return None
    target = mac.replace(":", "").lower()
    for capacity in sorted(root.glob("hid-*battery/capacity")):
        name = capacity.parent.name.lower().replace("-", "").replace("_", "")
        if target and target in name:
            try:
                return max(0, min(100, int(capacity.read_text(encoding="utf-8").strip())))
            except (OSError, ValueError):
                return None
    return None


def _parse_bluetooth_device(mac: str, name: str) -> BluetoothDevice:
    info = run_command(["bluetoothctl", "info", mac])
    connected = False
    paired = False
    trusted = False
    icon = ""
    rssi: int | None = None
    battery: int | None = None

    if info.ok:
        for line in info.stdout.splitlines():
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip()
            if key == "Name" and value:
                name = value
            elif key == "Alias" and value:
                name = value
            elif key == "Connected":
                connected = _parse_yes_no(value)
            elif key == "Paired":
                paired = _parse_yes_no(value)
            elif key == "Trusted":
                trusted = _parse_yes_no(value)
            elif key == "Icon":
                icon = value
            elif key == "RSSI":
                try:
                    rssi = int(value)
                except ValueError:
                    pass
            elif key == "Battery Percentage":
                match = _BATTERY_LINE.search(line)
                if match:
                    try:
                        battery = int(match.group(1), 16) if match.group(1) else int(match.group(2))
                    except ValueError:
                        battery = None

    if battery is None:
        battery = _battery_from_sysfs(mac)

    return BluetoothDevice(
        mac=mac,
        name=name or mac,
        category=_bluetooth_category(icon),
        connected=connected,
        paired=paired,
        trusted=trusted,
        battery_percent=battery,
        rssi=rssi,
    )


def get_bluetooth_devices(
    config: DevicesConfig | None = None,
) -> tuple[BluetoothDevice, ...]:
    """Collect known Bluetooth devices and their connection/battery state."""
    filters = config if config is not None else DevicesConfig()
    res = run_command(["bluetoothctl", "devices"])
    if not res.ok:
        return ()

    devices: list[BluetoothDevice] = []
    for line in res.stdout.splitlines():
        parts = line.strip().split(None, 2)
        if len(parts) < 2 or parts[0] != "Device":
            continue
        mac = parts[1]
        name = parts[2] if len(parts) > 2 else mac
        device = _parse_bluetooth_device(mac, name)
        if filters.hide_disconnected_bluetooth and not (device.connected or device.paired):
            continue
        devices.append(device)
    return tuple(sorted(devices, key=lambda item: (not item.connected, item.name.lower())))


def bluetooth_toggle_device(mac: str, *, connect: bool) -> ActionResult:
    """Connect or disconnect a Bluetooth device via bluetoothctl."""
    if not check_tool("bluetoothctl"):
        return ActionResult(success=False, message="Missing system tool: bluetoothctl")
    action = "connect" if connect else "disconnect"
    res = run_command(["bluetoothctl", action, mac])
    if res.ok:
        return ActionResult(success=True, message=mac)
    return ActionResult(success=False, message=res.error or f"Failed to {action} {mac}")


def bluetooth_set_power(powered: bool) -> ActionResult:
    """Power the Bluetooth controller on or off via bluetoothctl."""
    if not check_tool("bluetoothctl"):
        return ActionResult(success=False, message="Missing system tool: bluetoothctl")
    state = "on" if powered else "off"
    res = run_command(["bluetoothctl", "power", state])
    if res.ok:
        return ActionResult(success=True, message=state)
    return ActionResult(success=False, message=res.error or f"Failed to power Bluetooth {state}")


def bluetooth_remove_device(mac: str) -> ActionResult:
    """Remove a paired Bluetooth device via bluetoothctl."""
    if not check_tool("bluetoothctl"):
        return ActionResult(success=False, message="Missing system tool: bluetoothctl")
    res = run_command(["bluetoothctl", "remove", mac])
    if res.ok:
        return ActionResult(success=True, message=mac)
    return ActionResult(success=False, message=res.error or f"Failed to remove {mac}")


def _wpctl_audio_output() -> AudioOutput | None:
    volume_res = run_command(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"])
    if not volume_res.ok:
        return None
    text = volume_res.stdout.strip()
    percent: int | None = None
    match = re.search(r"Volume:\s*([0-9]*\.?[0-9]+)", text)
    if match:
        try:
            percent = int(round(float(match.group(1)) * 100))
        except ValueError:
            percent = None
    muted = "MUTED" in text.upper()

    name = "Default output"
    inspect = run_command(["wpctl", "inspect", "@DEFAULT_AUDIO_SINK@"])
    if inspect.ok:
        for line in inspect.stdout.splitlines():
            key, _, value = line.partition("=")
            key = key.strip()
            if key in ("node.description", "node.nick", "node.name") and value.strip():
                name = value.strip().strip('"')
                if key == "node.description":
                    break
    return AudioOutput(name=name, volume_percent=percent, muted=muted, backend="wpctl")


def _pactl_audio_output() -> AudioOutput | None:
    info = run_command(["pactl", "info"])
    if not info.ok:
        return None
    sink = ""
    for line in info.stdout.splitlines():
        key, _, value = line.partition(":")
        if key.strip() == "Default Sink":
            sink = value.strip()
            break
    if not sink:
        return None

    percent: int | None = None
    volume = run_command(["pactl", "get-sink-volume", "@DEFAULT_SINK@"])
    if volume.ok:
        match = re.search(r"(\d+)%", volume.stdout)
        if match:
            percent = int(match.group(1))

    muted = False
    mute = run_command(["pactl", "get-sink-mute", "@DEFAULT_SINK@"])
    if mute.ok:
        muted = "yes" in mute.stdout.lower()

    return AudioOutput(name=sink, volume_percent=percent, muted=muted, backend="pactl")


def get_audio_output() -> AudioOutput | None:
    """Return the default audio sink, preferring wpctl with a pactl fallback."""
    if check_tool("wpctl"):
        output = _wpctl_audio_output()
        if output is not None:
            return output
    if check_tool("pactl"):
        return _pactl_audio_output()
    return None


def get_devices_data(
    *,
    force_static: bool = False,
    config: DevicesConfig | None = None,
) -> DevicesInfo:
    """Collect batteries, PCIe, USB, Bluetooth, and default audio output."""
    return DevicesInfo(
        batteries=get_batteries(),
        pci_devices=get_pci_devices(force_refresh=force_static),
        usb_devices=get_usb_devices(force_refresh=force_static),
        bluetooth_controllers=get_bluetooth_controllers(),
        bluetooth_devices=get_bluetooth_devices(config),
        audio_output=get_audio_output(),
    )
