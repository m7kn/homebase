"""Overview view (category 1): System identity, drives, resources, and network."""

from collections.abc import Callable

import urwid

from homebase.config import AppConfig
from homebase.core import system_info
from homebase.models import BlockDevice, OverviewData
from homebase.strings import Strings
from homebase.ui.views.base import (
    BaseView,
    ViewCallbacks,
    get_block_device_actions,
    handle_block_device_key,
)
from homebase.ui.widgets import (
    Card,
    KeyValueRow,
    SelectableRow,
    UsageBar,
    format_bytes,
    format_temp,
    format_uptime,
)


def _collect_interactive_drives(devices: tuple[BlockDevice, ...]) -> list[tuple[BlockDevice, bool]]:
    """Flatten disks/partitions for the overview drives card: (device, is_child)."""
    rows: list[tuple[BlockDevice, bool]] = []
    for dev in devices:
        if dev.children:
            for child in dev.children:
                if child.children:
                    rows.append((child, False))
                    for grand in child.children:
                        rows.append((grand, True))
                elif child.fstype != "swap" and child.mountpoint != "[SWAP]":
                    rows.append((child, False))
        elif dev.mountpoint or dev.fstype:
            rows.append((dev, False))
    return rows


class OverviewView(BaseView):
    """Default landing dashboard view."""

    def __init__(
        self,
        strings: Strings,
        callbacks: ViewCallbacks,
        config: AppConfig | None = None,
    ) -> None:
        super().__init__(strings, callbacks, config)
        self._data: OverviewData | None = None

    def refresh(self, *, force_static: bool = False, show_system_mounts: bool = False) -> None:
        self._data = system_info.get_overview_data(
            config=self._config,
            show_system_mounts=show_system_mounts,
            force_static=force_static,
        )
        self._rebuild()

    def _build_host_card(self, data: OverviewData) -> Card:
        s = self._strings
        host = data.host
        rows: list[urwid.Widget] = [
            KeyValueRow(s.common.host_label, host.hostname),
            KeyValueRow(s.common.os_label, host.os_name),
            KeyValueRow(s.common.kernel_label, host.kernel),
            KeyValueRow(s.overview.uptime_label, format_uptime(host.uptime_seconds)),
            KeyValueRow(s.common.user_label, host.user),
            KeyValueRow(s.overview.session_label, host.session_type),
        ]
        if data.reboot_required:
            rows.append(
                KeyValueRow(
                    s.overview.reboot_label,
                    data.reboot_reason or s.overview.reboot_required_badge,
                    value_attr="warn",
                )
            )
        return Card(s.overview.host_card_title, rows)

    def _build_drives_card(self, data: OverviewData) -> Card:
        s = self._strings
        drive_rows = _collect_interactive_drives(data.drives)
        widgets: list[urwid.Widget] = []

        if not drive_rows:
            widgets.append(urwid.Text(("muted", s.common.no_data)))
            return Card(s.overview.drives_card_title, widgets)

        for dev, is_nested in drive_rows:
            prefix = "  └─ " if is_nested else ""
            name_label = f"{prefix}{dev.name}"
            if dev.label:
                name_label = f"{name_label} ({dev.label})"

            is_mounted = dev.mountpoint is not None
            hint_kind = "partition_mounted" if is_mounted else "partition_unmounted"

            if is_mounted:
                pct = dev.use_percent if dev.use_percent is not None else 0.0
                usage_widget: urwid.Widget = urwid.Columns(
                    [
                        (
                            "weight",
                            1,
                            UsageBar(
                                pct,
                                warn=self._config.storage.usage_warn,
                                crit=self._config.storage.usage_crit,
                            ),
                        ),
                        ("fixed", 7, urwid.Text(f" {pct:5.1f}%")),
                    ]
                )
                size_str = (
                    f"{self._fmt(dev.used_bytes)} / {self._fmt(dev.size_bytes)}"
                )
                mount_str = dev.mountpoint or "—"
                mount_attr = "value"
            else:
                usage_widget = urwid.Text(("warn", s.overview.unmounted_badge))
                size_str = self._fmt(dev.size_bytes)
                mount_str = "—"
                mount_attr = "muted"

            row_cols = urwid.Columns(
                [
                    ("weight", 2, urwid.Text(name_label, wrap="clip")),
                    ("fixed", 8, urwid.Text(("muted", dev.fstype or "—"), wrap="clip")),
                    ("weight", 2, usage_widget),
                    ("fixed", 21, urwid.Text(size_str, align="right", wrap="clip")),
                    ("weight", 2, urwid.Text((mount_attr, mount_str), wrap="clip")),
                ],
                dividechars=1,
            )
            widgets.append(SelectableRow(row_cols, payload=dev, hint_kind=hint_kind))

        return Card(s.overview.drives_card_title, widgets)

    def _fmt(self, value: int | None) -> str:
        return format_bytes(value, unit_system=self._config.compute.unit_system)

    def _build_resources_card(self, data: OverviewData) -> Card:
        s = self._strings
        cpu = data.cpu
        mem = data.memory

        mem_pct = (mem.used_bytes / mem.total_bytes * 100.0) if mem.total_bytes > 0 else 0.0
        swap_pct = (
            (mem.swap_used_bytes / mem.swap_total_bytes * 100.0)
            if mem.swap_total_bytes > 0
            else 0.0
        )

        widgets: list[urwid.Widget] = [
            KeyValueRow(
                s.common.cpu_label,
                f"{cpu.model} ({cpu.physical_cores}P/{cpu.logical_cores}L)",
            ),
            urwid.Columns(
                [
                    ("fixed", 16, urwid.Text(("key", s.common.util_label))),
                    (
                        "weight",
                        1,
                        UsageBar(
                            cpu.usage_percent,
                            warn=self._config.compute.cpu_warn,
                            crit=self._config.compute.cpu_crit,
                        ),
                    ),
                    ("fixed", 8, urwid.Text(f" {cpu.usage_percent:5.1f}%")),
                ],
                dividechars=1,
            ),
            KeyValueRow(
                s.common.load_label,
                f"{cpu.load_avg[0]:.2f}  {cpu.load_avg[1]:.2f}  {cpu.load_avg[2]:.2f}",
            ),
            urwid.Columns(
                [
                    ("fixed", 16, urwid.Text(("key", s.common.memory_label))),
                    (
                        "weight",
                        1,
                        UsageBar(
                            mem_pct,
                            warn=self._config.compute.ram_warn,
                            crit=self._config.compute.ram_crit,
                        ),
                    ),
                    (
                        "fixed",
                        28,
                        urwid.Text(
                            f" {mem_pct:5.1f}%  {self._fmt(mem.used_bytes)} / {self._fmt(mem.total_bytes)}"
                        ),
                    ),
                ],
                dividechars=1,
            ),
        ]

        if mem.swap_total_bytes > 0:
            widgets.append(
                urwid.Columns(
                    [
                        ("fixed", 16, urwid.Text(("key", s.common.swap_label))),
                        (
                            "weight",
                            1,
                            UsageBar(
                                swap_pct,
                                warn=self._config.compute.ram_warn,
                                crit=self._config.compute.ram_crit,
                            ),
                        ),
                        (
                            "fixed",
                            28,
                            urwid.Text(
                                f" {swap_pct:5.1f}%  {self._fmt(mem.swap_used_bytes)} / {self._fmt(mem.swap_total_bytes)}"
                            ),
                        ),
                    ],
                    dividechars=1,
                )
            )

        for gpu in data.gpus:
            parts = [gpu.name]
            if gpu.vram_used_bytes is not None and gpu.vram_total_bytes is not None:
                parts.append(
                    f"{s.common.vram_label}: {self._fmt(gpu.vram_used_bytes)} / {self._fmt(gpu.vram_total_bytes)}"
                )
            if gpu.temp_celsius is not None:
                parts.append(format_temp(gpu.temp_celsius, temp_unit=self._config.compute.temp_unit))
            widgets.append(KeyValueRow(s.common.gpu_label, "  |  ".join(parts)))

        return Card(s.overview.resources_card_title, widgets)

    def _build_network_card(self, data: OverviewData) -> Card:
        s = self._strings
        active = [iface for iface in data.interfaces if iface.state == "UP"]
        widgets: list[urwid.Widget] = []

        if not active:
            widgets.append(urwid.Text(("muted", s.overview.no_active_network)))
        else:
            for iface in active:
                addrs = list(iface.ipv4_addrs) + list(iface.ipv6_addrs[:1])
                addr_str = ", ".join(addrs) if addrs else "—"
                label = f"{iface.name} {s.common.vpn_badge}" if iface.is_vpn else iface.name
                widgets.append(KeyValueRow(label, addr_str, value_attr="ok"))

        if data.default_gateway:
            widgets.append(KeyValueRow(s.common.gateway_label, data.default_gateway))

        return Card(s.overview.network_card_title, widgets)

    def _rebuild(self) -> None:
        if self._data is None:
            self._replace_items([])
            return
        cards: list[urwid.Widget] = [
            self._build_host_card(self._data),
            self._build_drives_card(self._data),
            self._build_resources_card(self._data),
            self._build_network_card(self._data),
        ]
        self._replace_items(cards)

    def handle_key(self, key: str) -> bool:
        row = self.get_focused_row()
        if row is not None and isinstance(row.payload, BlockDevice):
            return handle_block_device_key(row.payload, key, self._callbacks, self._strings)
        return False

    def get_context_actions(self) -> list[tuple[str, str, Callable[[], None]]]:
        row = self.get_focused_row()
        if row is not None and isinstance(row.payload, BlockDevice):
            return get_block_device_actions(row.payload, self._callbacks, self._strings)
        return []
