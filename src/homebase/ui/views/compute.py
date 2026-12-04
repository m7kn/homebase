"""Compute view (category 2): CPU, memory, GPUs, and hardware sensors."""

from collections.abc import Callable

import urwid

from homebase.config import AppConfig
from homebase.core import compute
from homebase.models import ComputeInfo, CpuInfo, ProcessInfo
from homebase.strings import Strings
from homebase.ui.views.base import BaseView, ViewCallbacks
from homebase.ui.widgets import (
    Card,
    KeyValueRow,
    SelectableRow,
    UsageBar,
    format_bytes,
    format_temp,
    normalize_shortcut,
)


class ComputeView(BaseView):
    """Detailed compute resources, sensors, and GPU metrics view."""

    def __init__(
        self,
        strings: Strings,
        callbacks: ViewCallbacks,
        config: AppConfig | None = None,
    ) -> None:
        super().__init__(strings, callbacks, config)
        self._data: ComputeInfo | None = None

    def _fmt(self, value: int | None) -> str:
        return format_bytes(value, unit_system=self._config.compute.unit_system)

    def _bar(self, percent: float, *, kind: str) -> UsageBar:
        cfg = self._config.compute
        warn = cfg.cpu_warn if kind == "cpu" else cfg.ram_warn
        crit = cfg.cpu_crit if kind == "cpu" else cfg.ram_crit
        return UsageBar(percent, warn=warn, crit=crit)

    def refresh(self, *, force_static: bool = False, show_system_mounts: bool = False) -> None:
        self._data = compute.get_compute_data(
            force_static=force_static, config=self._config.compute
        )
        self._rebuild()

    def _build_cpu_card(self, data: ComputeInfo) -> Card:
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
        if cpu.power_profile or cpu.available_profiles:
            widgets.append(
                SelectableRow(
                    KeyValueRow(
                        s.compute.power_profile_label,
                        cpu.power_profile or "—",
                    ),
                    payload=cpu,
                    hint_kind="none",
                )
            )
        if cpu.available_profiles:
            widgets.append(
                KeyValueRow(
                    s.compute.available_profiles_label,
                    ", ".join(cpu.available_profiles),
                )
            )
        else:
            widgets.append(
                KeyValueRow(
                    s.compute.available_profiles_label,
                    s.compute.no_power_profiles,
                    value_attr="muted",
                )
            )
        widgets.append(
            urwid.Columns(
                [
                    ("fixed", 16, urwid.Text(("key", s.common.util_label))),
                    ("weight", 1, self._bar(cpu.usage_percent, kind="cpu")),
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
        return Card(s.compute.cpu_card_title, widgets)

    def _build_memory_card(self, data: ComputeInfo) -> Card:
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
                    ("weight", 1, self._bar(mem_pct, kind="ram")),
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
            KeyValueRow(
                s.common.cached_label,
                f"{self._fmt(mem.cached_bytes)}  ({s.common.free_label}: {self._fmt(mem.available_bytes)})",
            ),
        ]
        if mem.swap_total_bytes > 0:
            widgets.append(
                urwid.Columns(
                    [
                        ("fixed", 16, urwid.Text(("key", s.common.swap_label))),
                        ("weight", 1, self._bar(swap_pct, kind="ram")),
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
        return Card(s.compute.memory_card_title, widgets)

    def _build_gpu_card(self, data: ComputeInfo) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.gpus:
            widgets.append(urwid.Text(("muted", s.common.no_gpus)))
            return Card(s.compute.gpu_card_title, widgets)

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
                            (
                                "weight",
                                1,
                                UsageBar(
                                    vram_pct,
                                    warn=self._config.compute.ram_warn,
                                    crit=self._config.compute.ram_crit,
                                ),
                            ),
                            (
                                "fixed",
                                28,
                                urwid.Text(
                                    f" {vram_pct:5.1f}%  {self._fmt(gpu.vram_used_bytes)} / {self._fmt(gpu.vram_total_bytes)}"
                                ),
                            ),
                        ],
                        dividechars=1,
                    )
                )
            extra: list[str] = []
            if gpu.temp_celsius is not None:
                extra.append(
                    f"{s.common.temp_label}: "
                    f"{format_temp(gpu.temp_celsius, temp_unit=self._config.compute.temp_unit)}"
                )
            if gpu.utilization_percent is not None:
                extra.append(f"{s.common.util_label}: {gpu.utilization_percent:.0f}%")
            if extra:
                widgets.append(KeyValueRow(s.common.col_status, "  |  ".join(extra)))

        return Card(s.compute.gpu_card_title, widgets)

    def _build_sensors_card(self, data: ComputeInfo) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.sensors:
            widgets.append(urwid.Text(("muted", s.common.no_sensors)))
            return Card(s.compute.sensors_card_title, widgets)

        cfg = self._config.compute
        for reading in data.sensors:
            if reading.unit == "°C":
                if cfg.temp_unit == "fahrenheit":
                    display = reading.value * 9.0 / 5.0 + 32.0
                    val_str = f"{display:.1f} °F"
                else:
                    val_str = f"{reading.value:.1f} °C"
                attr = (
                    "error"
                    if reading.value >= cfg.temp_crit
                    else ("warn" if reading.value >= cfg.temp_warn else "ok")
                )
            else:
                val_str = f"{int(reading.value)} {reading.unit}"
                attr = "value"
            widgets.append(
                KeyValueRow(f"{reading.chip}/{reading.label}", val_str, label_width=28, value_attr=attr)
            )
        return Card(s.compute.sensors_card_title, widgets)

    def _build_process_table(
        self,
        title: str,
        processes: tuple[ProcessInfo, ...],
    ) -> list[urwid.Widget]:
        s = self._strings
        widgets: list[urwid.Widget] = [
            urwid.Text(("header", title)),
            urwid.Columns(
                [
                    ("fixed", 8, urwid.Text(("header", s.common.col_pid), wrap="clip")),
                    ("weight", 2, urwid.Text(("header", s.common.col_name), wrap="clip")),
                    ("fixed", 9, urwid.Text(("header", s.compute.col_cpu), align="right", wrap="clip")),
                    ("fixed", 12, urwid.Text(("header", s.compute.col_memory), align="right", wrap="clip")),
                ],
                dividechars=1,
            ),
        ]
        for process in processes:
            row = urwid.Columns(
                [
                    ("fixed", 8, urwid.Text(str(process.pid), wrap="clip")),
                    ("weight", 2, urwid.Text(process.name, wrap="clip")),
                    ("fixed", 9, urwid.Text(f"{process.cpu_percent:5.1f}%", align="right", wrap="clip")),
                    ("fixed", 12, urwid.Text(self._fmt(process.rss_bytes), align="right", wrap="clip")),
                ],
                dividechars=1,
            )
            widgets.append(SelectableRow(row, payload=process, hint_kind="none"))
        return widgets

    def _build_top_processes_card(self, data: ComputeInfo) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.top_cpu_processes and not data.top_memory_processes:
            widgets.append(urwid.Text(("muted", s.compute.no_processes)))
            return Card(s.compute.top_processes_card_title, widgets)

        widgets.extend(
            self._build_process_table(s.compute.top_cpu_label, data.top_cpu_processes)
        )
        widgets.append(urwid.Divider("─"))
        widgets.extend(
            self._build_process_table(s.compute.top_memory_label, data.top_memory_processes)
        )
        return Card(s.compute.top_processes_card_title, widgets)

    def _rebuild(self) -> None:
        if self._data is None:
            self._replace_items([])
            return
        cards: list[urwid.Widget] = [
            self._build_cpu_card(self._data),
            self._build_memory_card(self._data),
            self._build_gpu_card(self._data),
            self._build_sensors_card(self._data),
        ]
        if self._config.compute.show_top_processes:
            cards.append(self._build_top_processes_card(self._data))
        self._replace_items(cards)

    def _set_power_profile(self, profile: str) -> None:
        self._callbacks.show_status(
            self._strings.status.working_target.format(
                action=self._strings.modals.act_set_power_profile,
                target=profile,
            )
        )
        self._callbacks.redraw()
        success, message = compute.set_power_profile(profile)
        if success:
            self._callbacks.show_status(
                self._strings.status.power_profile_set.format(profile=profile)
            )
            self._callbacks.refresh_active(force_static=False)
        else:
            self._callbacks.show_status(
                self._strings.status.action_failed.format(
                    action=self._strings.modals.act_set_power_profile,
                    reason=message,
                ),
                is_error=True,
            )
        self._callbacks.redraw()

    def handle_key(self, key: str) -> bool:
        key = normalize_shortcut(key)
        row = self.get_focused_row()
        if row is None:
            return False
        if isinstance(row.payload, CpuInfo):
            if key == "c" and row.payload.power_profile:
                self._callbacks.copy_text(row.payload.power_profile)
                return True
            return False
        if key != "c":
            return False
        if not isinstance(row.payload, str):
            return False
        self._callbacks.copy_text(row.payload)
        return True

    def get_context_actions(self) -> list[tuple[str, str, Callable[[], None]]]:
        row = self.get_focused_row()
        if row is None:
            return []
        if isinstance(row.payload, CpuInfo):
            cpu = row.payload
            return [
                (
                    self._strings.modals.act_set_power_profile + f": {profile}",
                    "",
                    lambda p=profile: self._set_power_profile(p),
                )
                for profile in cpu.available_profiles
            ]
        if isinstance(row.payload, str) and row.payload:
            value = row.payload
            return [(self._strings.modals.act_copy_value, "c", lambda: self._callbacks.copy_text(value))]
        return []
