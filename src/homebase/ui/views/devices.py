"""Devices view (category 5): batteries, PCIe controllers, and USB peripherals."""

from collections.abc import Callable

import urwid

from homebase.config import AppConfig
from homebase.core import devices
from homebase.models import DevicesInfo, PciDevice, UsbDevice
from homebase.strings import Strings
from homebase.ui.views.base import BaseView, ViewCallbacks
from homebase.ui.widgets import Card, SelectableRow, UsageBar, normalize_shortcut


class DevicesView(BaseView):
    """Connected peripherals, bus devices, and battery status view."""

    def __init__(
        self,
        strings: Strings,
        callbacks: ViewCallbacks,
        config: AppConfig | None = None,
    ) -> None:
        super().__init__(strings, callbacks, config)
        self._data: DevicesInfo | None = None

    def refresh(self, *, force_static: bool = False, show_system_mounts: bool = False) -> None:
        self._data = devices.get_devices_data(force_static=force_static)
        self._rebuild()

    def _build_battery_card(self, data: DevicesInfo) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.batteries:
            widgets.append(urwid.Text(("muted", s.common.no_batteries)))
            return Card(s.devices.battery_card_title, widgets)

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
        return Card(s.devices.battery_card_title, widgets)

    def _build_usb_card(self, data: DevicesInfo) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.usb_devices:
            widgets.append(urwid.Text(("muted", s.common.no_usb)))
            return Card(s.devices.usb_card_title, widgets)

        widgets.append(
            urwid.Columns(
                [
                    ("fixed", 12, urwid.Text(("header", s.common.col_usb_id))),
                    ("fixed", 9, urwid.Text(("header", s.common.col_bus_dev))),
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
        return Card(s.devices.usb_card_title, widgets)

    def _build_pci_card(self, data: DevicesInfo) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.pci_devices:
            widgets.append(urwid.Text(("muted", s.common.no_pci)))
            return Card(s.devices.pci_card_title, widgets)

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
        return Card(s.devices.pci_card_title, widgets)

    def _rebuild(self) -> None:
        if self._data is None:
            self._replace_items([])
            return
        cards: list[urwid.Widget] = [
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
