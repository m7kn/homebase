"""Hardware view (category 3): CPU, memory, GPUs, sensors, batteries, USB, PCIe."""

from collections.abc import Callable

import urwid

from homebase.core import hardware
from homebase.models import HardwareData, PciDevice, UsbDevice
from homebase.strings import Strings
from homebase.ui.views.base import BaseView, ViewCallbacks
from homebase.ui.widgets import Card, KeyValueRow, SelectableRow, UsageBar, format_bytes, normalize_shortcut


class HardwareView(BaseView):
    """Detailed hardware topology, sensors, power, and bus devices view."""

    def __init__(self, strings: Strings, callbacks: ViewCallbacks) -> None:
        super().__init__(strings, callbacks)
        self._data: HardwareData | None = None

    def refresh(self, *, force_static: bool = False, show_system_mounts: bool = False) -> None:
        self._data = hardware.get_hardware_data(force_static=force_static)
        self._rebuild()

    def _build_cpu_card(self, data: HardwareData) -> Card:
        s = self._strings
        cpu = data.cpu
        freq_parts: list[str] = []
        if cpu.current_mhz is not None:
            freq_parts.append(f"{cpu.current_mhz:.0f} MHz")
        if cpu.min_mhz is not None and cpu.max_mhz is not None:
            freq_parts.append(f"[{cpu.min_mhz:.0f} - {cpu.max_mhz:.0f} MHz]")

        widgets: list[urwid.Widget] = [
            SelectableRow(KeyValueRow(s.common.cpu_label, cpu.model), payload=cpu.model),
            KeyValueRow(s.common.cores_label, f"{cpu.physical_cores}P / {cpu.logical_cores}L"),
        ]
        if freq_parts:
            widgets.append(KeyValueRow(s.common.freq_label, " ".join(freq_parts)))
        if cpu.governor:
            widgets.append(KeyValueRow(s.common.governor_label, cpu.governor))
        widgets.append(
            urwid.Columns(
                [
                    ("fixed", 16, urwid.Text(("key", s.common.util_label))),
                    ("weight", 1, UsageBar(cpu.usage_percent)),
                    ("fixed", 8, urwid.Text(f" {cpu.usage_percent:5.1f}%")),
                ],
                dividechars=1,
            )
        )
        widgets.append(
            KeyValueRow(
                s.common.load_label,
                f"{cpu.load_avg[0]:.2f}  {cpu.load_avg[1]:.2f}  {cpu.load_avg[2]:.2f}",
            )
        )
        return Card(s.hardware.cpu_card_title, widgets)

    def _build_memory_card(self, data: HardwareData) -> Card:
        s = self._strings
        mem = data.memory
        mem_pct = (mem.used_bytes / mem.total_bytes * 100.0) if mem.total_bytes > 0 else 0.0
        swap_pct = (
            (mem.swap_used_bytes / mem.swap_total_bytes * 100.0)
            if mem.swap_total_bytes > 0
            else 0.0
        )

        widgets: list[urwid.Widget] = [
            urwid.Columns(
                [
                    ("fixed", 16, urwid.Text(("key", s.common.memory_label))),
                    ("weight", 1, UsageBar(mem_pct)),
                    (
                        "fixed",
                        28,
                        urwid.Text(
                            f" {mem_pct:5.1f}%  {format_bytes(mem.used_bytes)} / {format_bytes(mem.total_bytes)}"
                        ),
                    ),
                ],
                dividechars=1,
            ),
            KeyValueRow(
                s.common.cached_label,
                f"{format_bytes(mem.cached_bytes)}  ({s.common.free_label}: {format_bytes(mem.available_bytes)})",
            ),
        ]
        if mem.swap_total_bytes > 0:
            widgets.append(
                urwid.Columns(
                    [
                        ("fixed", 16, urwid.Text(("key", s.common.swap_label))),
                        ("weight", 1, UsageBar(swap_pct)),
                        (
                            "fixed",
                            28,
                            urwid.Text(
                                f" {swap_pct:5.1f}%  {format_bytes(mem.swap_used_bytes)} / {format_bytes(mem.swap_total_bytes)}"
                            ),
                        ),
                    ],
                    dividechars=1,
                )
            )
        return Card(s.hardware.memory_card_title, widgets)

    def _build_gpu_card(self, data: HardwareData) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.gpus:
            widgets.append(urwid.Text(("muted", s.common.no_gpus)))
            return Card(s.hardware.gpu_card_title, widgets)

        for idx, gpu in enumerate(data.gpus):
            if idx > 0:
                widgets.append(urwid.Divider("─"))
            widgets.append(SelectableRow(KeyValueRow(s.common.gpu_label, gpu.name), payload=gpu.name))
            if gpu.driver:
                widgets.append(KeyValueRow(s.common.driver_label, gpu.driver))
            if gpu.vram_used_bytes is not None and gpu.vram_total_bytes is not None:
                vram_pct = (
                    gpu.vram_used_bytes / gpu.vram_total_bytes * 100.0
                    if gpu.vram_total_bytes > 0
                    else 0.0
                )
                widgets.append(
                    urwid.Columns(
                        [
                            ("fixed", 16, urwid.Text(("key", s.common.vram_label))),
                            ("weight", 1, UsageBar(vram_pct)),
                            (
                                "fixed",
                                28,
                                urwid.Text(
                                    f" {vram_pct:5.1f}%  {format_bytes(gpu.vram_used_bytes)} / {format_bytes(gpu.vram_total_bytes)}"
                                ),
                            ),
                        ],
                        dividechars=1,
                    )
                )
            extra: list[str] = []
            if gpu.temp_celsius is not None:
                extra.append(f"{s.common.temp_label}: {gpu.temp_celsius:.0f}°C")
            if gpu.utilization_percent is not None:
                extra.append(f"{s.common.util_label}: {gpu.utilization_percent:.0f}%")
            if extra:
                widgets.append(KeyValueRow(s.common.col_status, "  |  ".join(extra)))

        return Card(s.hardware.gpu_card_title, widgets)

    def _build_sensors_card(self, data: HardwareData) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.sensors:
            widgets.append(urwid.Text(("muted", s.common.no_sensors)))
            return Card(s.hardware.sensors_card_title, widgets)

        for reading in data.sensors:
            if reading.unit == "°C":
                val_str = f"{reading.value:.1f} {reading.unit}"
                attr = "error" if reading.value >= 85.0 else ("warn" if reading.value >= 70.0 else "ok")
            else:
                val_str = f"{int(reading.value)} {reading.unit}"
                attr = "value"
            widgets.append(
                KeyValueRow(f"{reading.chip}/{reading.label}", val_str, label_width=28, value_attr=attr)
            )
        return Card(s.hardware.sensors_card_title, widgets)

    def _build_battery_card(self, data: HardwareData) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.batteries:
            widgets.append(urwid.Text(("muted", s.common.no_batteries)))
            return Card(s.hardware.battery_card_title, widgets)

        for bat in data.batteries:
            widgets.append(
                urwid.Columns(
                    [
                        ("fixed", 16, urwid.Text(("key", bat.name))),
                        ("weight", 1, UsageBar(float(bat.capacity_percent))),
                        ("fixed", 20, urwid.Text(f" {bat.capacity_percent:3d}% ({bat.status})")),
                    ],
                    dividechars=1,
                )
            )
        return Card(s.hardware.battery_card_title, widgets)

    def _build_usb_card(self, data: HardwareData) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.usb_devices:
            widgets.append(urwid.Text(("muted", s.common.no_usb)))
            return Card(s.hardware.usb_card_title, widgets)

        widgets.append(
            urwid.Columns(
                [
                    ("fixed", 12, urwid.Text(("header", s.common.col_usb_id))),
                    ("fixed", 9, urwid.Text(("header", "Bus/Dev"))),
                    ("weight", 1, urwid.Text(("header", s.common.col_status))),
                ],
                dividechars=1,
            )
        )
        for usb in data.usb_devices:
            row = urwid.Columns(
                [
                    ("fixed", 12, urwid.Text(("key", usb.usb_id), wrap="clip")),
                    ("fixed", 9, urwid.Text(("muted", f"{usb.bus}:{usb.device}"), wrap="clip")),
                    ("weight", 1, urwid.Text(usb.description, wrap="clip")),
                ],
                dividechars=1,
            )
            widgets.append(SelectableRow(row, payload=usb))
        return Card(s.hardware.usb_card_title, widgets)

    def _build_pci_card(self, data: HardwareData) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.pci_devices:
            widgets.append(urwid.Text(("muted", s.common.no_pci)))
            return Card(s.hardware.pci_card_title, widgets)

        widgets.append(
            urwid.Columns(
                [
                    ("fixed", 10, urwid.Text(("header", s.common.col_slot))),
                    ("weight", 1, urwid.Text(("header", s.common.col_fstype))),
                    ("weight", 2, urwid.Text(("header", s.common.col_status))),
                ],
                dividechars=1,
            )
        )
        for pci in data.pci_devices:
            desc = f"{pci.vendor} {pci.device}".strip()
            row = urwid.Columns(
                [
                    ("fixed", 10, urwid.Text(("key", pci.slot), wrap="clip")),
                    ("weight", 1, urwid.Text(("muted", pci.device_class), wrap="clip")),
                    ("weight", 2, urwid.Text(desc, wrap="clip")),
                ],
                dividechars=1,
            )
            widgets.append(SelectableRow(row, payload=pci))
        return Card(s.hardware.pci_card_title, widgets)

    def _rebuild(self) -> None:
        if self._data is None:
            self._replace_items([])
            return
        cards: list[urwid.Widget] = [
            self._build_cpu_card(self._data),
            self._build_memory_card(self._data),
            self._build_gpu_card(self._data),
            self._build_sensors_card(self._data),
            self._build_battery_card(self._data),
            self._build_usb_card(self._data),
            self._build_pci_card(self._data),
        ]
        self._replace_items(cards)

    def _copy_payload(self, payload: object) -> str | None:
        if isinstance(payload, str):
            return payload
        if isinstance(payload, UsbDevice):
            return f"{payload.usb_id} {payload.description}".strip()
        if isinstance(payload, PciDevice):
            return f"{payload.slot} {payload.vendor} {payload.device}".strip()
        return None

    def handle_key(self, key: str) -> bool:
        key = normalize_shortcut(key)
        if key != "c":
            return False
        row = self.get_focused_row()
        if row is None:
            return False
        text = self._copy_payload(row.payload)
        if text:
            self._callbacks.copy_text(text)
            return True
        return False

    def get_context_actions(self) -> list[tuple[str, str, Callable[[], None]]]:
        row = self.get_focused_row()
        if row is not None:
            text = self._copy_payload(row.payload)
            if text:
                return [(self._strings.modals.act_copy_value, "c", lambda: self._callbacks.copy_text(text))]
        return []
