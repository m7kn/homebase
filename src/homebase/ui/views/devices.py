"""Devices view (category 5): batteries, PCIe controllers, and USB peripherals."""

from collections.abc import Callable

import urwid

from homebase.config import AppConfig
from homebase.core import devices
from homebase.models import (
    AudioOutput,
    BluetoothController,
    BluetoothDevice,
    DevicesInfo,
    PciDevice,
    UsbDevice,
)
from homebase.strings import Strings
from homebase.ui.views.base import BaseView, ViewCallbacks
from homebase.ui.widgets import Card, KeyValueRow, SelectableRow, UsageBar, normalize_shortcut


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
        self._data = devices.get_devices_data(
            force_static=force_static,
            config=self._config.devices,
        )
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

    def _build_audio_card(self, data: DevicesInfo) -> Card:
        s = self._strings
        output = data.audio_output
        if output is None:
            return Card(
                s.devices.audio_card_title,
                [urwid.Text(("muted", s.devices.no_audio_output))],
            )
        volume = f"{output.volume_percent}%" if output.volume_percent is not None else "—"
        if output.muted:
            volume = f"{volume} ({s.devices.audio_muted})"
        return Card(
            s.devices.audio_card_title,
            [
                SelectableRow(
                    KeyValueRow(s.common.col_name, output.name, label_width=18),
                    payload=output.name,
                ),
                KeyValueRow(s.common.volume_label, volume, label_width=18),
            ],
        )

    def _controller_summary(self, controllers: tuple[BluetoothController, ...]) -> str:
        s = self._strings
        if not controllers:
            return s.devices.no_bluetooth
        parts: list[str] = []
        for controller in controllers:
            state = s.devices.bluetooth_on if controller.powered else s.devices.bluetooth_off
            if controller.soft_blocked or controller.hard_blocked:
                state = f"{state}, {s.devices.bluetooth_blocked}"
            parts.append(f"{controller.alias} ({controller.interface}, {state})")
        return "  |  ".join(parts)

    def _build_bluetooth_card(self, data: DevicesInfo) -> Card:
        s = self._strings
        title = f"{s.devices.bluetooth_card_title} — {self._controller_summary(data.bluetooth_controllers)}"
        widgets: list[urwid.Widget] = []
        if not data.bluetooth_devices:
            widgets.append(urwid.Text(("muted", s.devices.no_bluetooth_devices)))
            return Card(title, widgets)

        widgets.append(
            urwid.Columns(
                [
                    ("weight", 2, urwid.Text(("header", s.common.col_device), wrap="clip")),
                    ("fixed", 12, urwid.Text(("header", s.common.col_type), wrap="clip")),
                    ("fixed", 19, urwid.Text(("header", s.common.mac_label), wrap="clip")),
                    ("fixed", 9, urwid.Text(("header", s.common.col_battery), align="right", wrap="clip")),
                    ("weight", 2, urwid.Text(("header", s.common.col_status), wrap="clip")),
                ],
                dividechars=1,
            )
        )
        for device in data.bluetooth_devices:
            status_parts: list[str] = []
            if device.connected:
                status_parts.append(s.devices.bt_connected)
            elif device.paired:
                status_parts.append(s.devices.bt_paired)
            if device.trusted:
                status_parts.append(s.devices.bt_trusted)
            if device.rssi is not None:
                status_parts.append(s.devices.bt_rssi.format(value=device.rssi))
            status = ", ".join(status_parts) or s.devices.bt_available
            status_attr = "ok" if device.connected else "muted"
            battery = (
                f"{device.battery_percent}%"
                if device.battery_percent is not None
                else "—"
            )
            row = urwid.Columns(
                [
                    ("weight", 2, urwid.Text(device.name, wrap="clip")),
                    ("fixed", 12, urwid.Text(("muted", device.category), wrap="clip")),
                    ("fixed", 19, urwid.Text(("muted", device.mac), wrap="clip")),
                    ("fixed", 9, urwid.Text(battery, align="right", wrap="clip")),
                    ("weight", 2, urwid.Text((status_attr, status), wrap="clip")),
                ],
                dividechars=1,
            )
            widgets.append(SelectableRow(row, payload=device, hint_kind="bluetooth"))
        return Card(title, widgets)

    def _toggle_bluetooth(self, device: BluetoothDevice) -> None:
        s = self._strings
        connect = not device.connected
        action_label = s.modals.act_connect if connect else s.modals.act_disconnect
        self._callbacks.show_status(
            s.status.working_target.format(action=action_label, target=device.name)
        )
        self._callbacks.redraw()
        res = devices.bluetooth_toggle_device(device.mac, connect=connect)
        if res.success:
            template = (
                s.status.bluetooth_connected if connect else s.status.bluetooth_disconnected
            )
            self._callbacks.show_status(template.format(target=device.name))
        else:
            self._callbacks.show_status(
                s.status.action_failed.format(action=action_label, reason=res.message),
                is_error=True,
            )
        self._callbacks.refresh_active(force_static=False)
        self._callbacks.redraw()

    def _set_bluetooth_power(self, controller: BluetoothController, powered: bool) -> None:
        s = self._strings
        action_label = (
            s.modals.act_bluetooth_on if powered else s.modals.act_bluetooth_off
        )
        self._callbacks.show_status(s.status.working.format(action=action_label))
        self._callbacks.redraw()
        res = devices.bluetooth_set_power(powered)
        if res.success:
            template = (
                s.status.bluetooth_powered_on
                if powered
                else s.status.bluetooth_powered_off
            )
            self._callbacks.show_status(template)
        else:
            self._callbacks.show_status(
                s.status.action_failed.format(action=action_label, reason=res.message),
                is_error=True,
            )
        self._callbacks.refresh_active(force_static=False)
        self._callbacks.redraw()

    def _remove_bluetooth(self, device: BluetoothDevice) -> None:
        s = self._strings
        res = devices.bluetooth_remove_device(device.mac)
        if res.success:
            self._callbacks.show_status(
                s.status.bluetooth_device_removed.format(target=device.name)
            )
        else:
            self._callbacks.show_status(
                s.status.action_failed.format(
                    action=s.modals.act_remove_device,
                    reason=res.message,
                ),
                is_error=True,
            )
        self._callbacks.refresh_active(force_static=False)

    def _rebuild(self) -> None:
        if self._data is None:
            self._replace_items([])
            return
        cards: list[urwid.Widget] = [
            self._build_audio_card(self._data),
            self._build_bluetooth_card(self._data),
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
        if isinstance(payload, BluetoothDevice):
            return payload.mac
        if isinstance(payload, AudioOutput):
            return payload.name
        return None

    def _focused_controller(self) -> BluetoothController | None:
        if self._data is None or not self._data.bluetooth_controllers:
            return None
        return self._data.bluetooth_controllers[0]

    def handle_key(self, key: str) -> bool:
        key = normalize_shortcut(key)
        row = self.get_focused_row()
        if row is not None and isinstance(row.payload, BluetoothDevice):
            if key in ("enter", "o"):
                self._toggle_bluetooth(row.payload)
                return True
            if key == "c":
                self._callbacks.copy_text(row.payload.mac)
                return True
        if key != "c":
            return False
        if row is None:
            return False
        text = self._copy_payload(row.payload)
        if text:
            self._callbacks.copy_text(text)
            return True
        return False

    def get_context_actions(self) -> list[tuple[str, str, Callable[[], None]]]:
        row = self.get_focused_row()
        s = self._strings
        actions_list: list[tuple[str, str, Callable[[], None]]] = []
        if row is not None and isinstance(row.payload, BluetoothDevice):
            device = row.payload
            if device.connected:
                actions_list.append(
                    (
                        s.modals.act_disconnect,
                        "Enter",
                        lambda d=device: self._toggle_bluetooth(d),
                    )
                )
            else:
                actions_list.append(
                    (
                        s.modals.act_connect,
                        "Enter",
                        lambda d=device: self._toggle_bluetooth(d),
                    )
                )
            actions_list.append(
                (
                    s.modals.act_copy_value,
                    "c",
                    lambda d=device: self._callbacks.copy_text(d.mac),
                )
            )
            actions_list.append(
                (
                    s.modals.act_remove_device,
                    "",
                    lambda d=device: self._callbacks.request_confirmation(
                        s.modals.confirm_remove_device.format(target=d.name),
                        lambda: self._remove_bluetooth(d),
                    ),
                )
            )

        controller = self._focused_controller()
        if controller is not None:
            actions_list.append(
                (
                    s.modals.act_bluetooth_on if not controller.powered else s.modals.act_bluetooth_off,
                    "",
                    lambda c=controller: self._set_bluetooth_power(c, not c.powered),
                )
            )

        if row is not None:
            text = self._copy_payload(row.payload)
            if text:
                actions_list.append(
                    (s.modals.act_copy_value, "c", lambda: self._callbacks.copy_text(text))
                )
        return actions_list
