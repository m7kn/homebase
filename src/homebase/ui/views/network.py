"""Network view (category 4): Interfaces, routing, DNS, and network shares."""

from collections.abc import Callable

import urwid

from homebase.config import AppConfig
from homebase.core import network
from homebase.models import (
    ConnectivityReport,
    ListeningPort,
    NetworkData,
    NetworkInterface,
    NetworkShare,
    VpnStatus,
)
from homebase.strings import Strings
from homebase.ui.views.base import BaseView, ViewCallbacks
from homebase.ui.widgets import Card, KeyValueRow, SelectableRow, format_bytes, normalize_shortcut


class NetworkView(BaseView):
    """Network interfaces, gateway/DNS, and SMB/NFS/SSHFS shares view."""

    def __init__(
        self,
        strings: Strings,
        callbacks: ViewCallbacks,
        config: AppConfig | None = None,
    ) -> None:
        super().__init__(strings, callbacks, config)
        self._data: NetworkData | None = None

    def _fmt(self, value: int | None) -> str:
        return format_bytes(value, unit_system=self._config.compute.unit_system)

    def refresh(self, *, force_static: bool = False, show_system_mounts: bool = False) -> None:
        self._data = network.get_network_data(self._config.network)
        self._rebuild()

    def _build_interfaces_card(self, data: NetworkData) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.interfaces:
            widgets.append(urwid.Text(("muted", s.common.no_interfaces)))
            return Card(s.network.interfaces_card_title, widgets)

        widgets.append(
            urwid.Columns(
                [
                    ("weight", 1, urwid.Text(("header", s.common.col_interface), wrap="clip")),
                    ("fixed", 9, urwid.Text(("header", s.common.state_label), wrap="clip")),
                    ("fixed", 18, urwid.Text(("header", s.common.mac_label), wrap="clip")),
                    ("weight", 2, urwid.Text(("header", s.common.ipv4_label), wrap="clip")),
                    ("fixed", 11, urwid.Text(("header", s.common.speed_label), align="right", wrap="clip")),
                    ("fixed", 21, urwid.Text(("header", s.common.traffic_label), align="right", wrap="clip")),
                ],
                dividechars=1,
            )
        )

        for iface in data.interfaces:
            name_str = f"{iface.name} {s.common.vpn_badge}" if iface.is_vpn else iface.name
            state_attr = "ok" if iface.state == "UP" else ("error" if iface.state == "DOWN" else "muted")
            mac_str = iface.mac or "—"
            addrs = list(iface.ipv4_addrs) + list(iface.ipv6_addrs[:1])
            ip_str = ", ".join(addrs) if addrs else "—"
            speed_str = f"{iface.speed_mbps} Mbps" if iface.speed_mbps else "—"
            traffic_str = f"{self._fmt(iface.rx_bytes)} / {self._fmt(iface.tx_bytes)}"

            row = urwid.Columns(
                [
                    ("weight", 1, urwid.Text(("key", name_str), wrap="clip")),
                    ("fixed", 9, urwid.Text((state_attr, iface.state), wrap="clip")),
                    ("fixed", 18, urwid.Text(("muted", mac_str), wrap="clip")),
                    ("weight", 2, urwid.Text(ip_str, wrap="clip")),
                    ("fixed", 11, urwid.Text(("muted", speed_str), align="right", wrap="clip")),
                    ("fixed", 21, urwid.Text(traffic_str, align="right", wrap="clip")),
                ],
                dividechars=1,
            )
            widgets.append(SelectableRow(row, payload=iface, hint_kind="none"))

        return Card(s.network.interfaces_card_title, widgets)

    def _build_routing_card(self, data: NetworkData) -> Card:
        s = self._strings
        gw = data.default_gateway or "—"
        dns = ", ".join(data.dns_servers) if data.dns_servers else "—"
        widgets: list[urwid.Widget] = [
            SelectableRow(
                KeyValueRow(s.network.gateway_label, gw, label_width=18),
                payload=data.default_gateway,
            ),
            SelectableRow(
                KeyValueRow(s.network.dns_label, dns, label_width=18),
                payload=dns if data.dns_servers else None,
            ),
        ]
        return Card(s.network.routing_card_title, widgets)

    def _build_shares_card(self, data: NetworkData) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.shares:
            widgets.append(urwid.Text(("muted", s.network.no_shares)))
            return Card(s.network.shares_card_title, widgets)

        widgets.append(
            urwid.Columns(
                [
                    ("weight", 2, urwid.Text(("header", s.common.col_source), wrap="clip")),
                    ("weight", 2, urwid.Text(("header", s.storage.col_mountpoint), wrap="clip")),
                    ("fixed", 11, urwid.Text(("header", s.common.col_fstype), wrap="clip")),
                    ("fixed", 12, urwid.Text(("header", s.common.col_status), align="right", wrap="clip")),
                ],
                dividechars=1,
            )
        )
        for share in data.shares:
            status_str = s.common.mounted_badge if share.is_mounted else s.overview.unmounted_badge
            status_attr = "ok" if share.is_mounted else "warn"
            row = urwid.Columns(
                [
                    ("weight", 2, urwid.Text(share.source, wrap="clip")),
                    ("weight", 2, urwid.Text(share.mountpoint, wrap="clip")),
                    ("fixed", 11, urwid.Text(("muted", share.fstype), wrap="clip")),
                    ("fixed", 12, urwid.Text((status_attr, status_str), align="right", wrap="clip")),
                ],
                dividechars=1,
            )
            widgets.append(SelectableRow(row, payload=share, hint_kind="network_share"))

        return Card(s.network.shares_card_title, widgets)

    def _build_listening_ports_card(self, data: NetworkData) -> Card:
        s = self._strings
        widgets: list[urwid.Widget] = []
        if not data.listening_ports:
            widgets.append(urwid.Text(("muted", s.network.no_listening_ports)))
            return Card(s.network.listening_ports_card_title, widgets)

        widgets.append(
            urwid.Columns(
                [
                    ("fixed", 8, urwid.Text(("header", s.network.col_protocol), wrap="clip")),
                    ("weight", 2, urwid.Text(("header", s.network.col_bind), wrap="clip")),
                    ("fixed", 7, urwid.Text(("header", s.network.col_port), align="right", wrap="clip")),
                    ("weight", 2, urwid.Text(("header", s.network.col_process), wrap="clip")),
                    ("fixed", 7, urwid.Text(("header", s.network.col_pid), align="right", wrap="clip")),
                ],
                dividechars=1,
            )
        )
        for port in data.listening_ports:
            row = urwid.Columns(
                [
                    ("fixed", 8, urwid.Text(("key", port.protocol), wrap="clip")),
                    ("weight", 2, urwid.Text(port.bind_address, wrap="clip")),
                    ("fixed", 7, urwid.Text(str(port.port), align="right", wrap="clip")),
                    ("weight", 2, urwid.Text(port.process or "—", wrap="clip")),
                    (
                        "fixed",
                        7,
                        urwid.Text(
                            str(port.pid) if port.pid is not None else "—",
                            align="right",
                            wrap="clip",
                        ),
                    ),
                ],
                dividechars=1,
            )
            widgets.append(SelectableRow(row, payload=port, hint_kind="listening_port"))
        return Card(s.network.listening_ports_card_title, widgets)

    def _build_vpn_card(self, data: NetworkData) -> Card | None:
        if data.vpn is None:
            return None
        s = self._strings
        vpn = data.vpn
        widgets: list[urwid.Widget] = [
            KeyValueRow(s.network.vpn_state_label, f"{vpn.backend} / {vpn.state}"),
        ]
        if vpn.self_ip:
            widgets.append(KeyValueRow(s.network.vpn_self_label, vpn.self_ip))
        if vpn.exit_node:
            widgets.append(KeyValueRow(s.network.vpn_exit_label, vpn.exit_node))
        widgets.append(
            KeyValueRow(
                s.network.vpn_peers_label,
                f"{vpn.peers_online}/{vpn.peers_total}",
            )
        )
        if vpn.interfaces:
            widgets.append(
                KeyValueRow(s.network.vpn_interfaces_label, ", ".join(vpn.interfaces))
            )
        return Card(s.network.vpn_card_title, widgets)

    def _run_diagnostics(self) -> None:
        s = self._strings
        self._callbacks.show_status(s.status.connectivity_running)
        self._callbacks.redraw()
        report = network.run_connectivity_check(
            self._config.general.command_timeout,
            domain=self._config.network.connectivity_domain,
            check_public_ip=self._config.network.check_public_ip,
        )
        self._callbacks.open_text_modal(
            s.network.diagnostics_title,
            self._format_connectivity_report(report),
        )

    def _format_connectivity_report(self, report: ConnectivityReport) -> str:
        s = self._strings
        lines = [
            f"{s.network.gateway_label}: {report.gateway or '—'}",
            f"{s.network.diag_gateway_reachable}: {s.network.yes if report.gateway_ok else s.network.no}",
            f"{s.network.diag_dns_resolution}: {s.network.ok if report.dns_ok else s.network.failed}",
        ]
        if report.resolved_addresses:
            lines.append(
                f"{s.network.diag_resolved}: {', '.join(report.resolved_addresses)}"
            )
        if report.public_ipv4:
            lines.append(f"{s.network.diag_public_ipv4}: {report.public_ipv4}")
        if report.public_ipv6:
            lines.append(f"{s.network.diag_public_ipv6}: {report.public_ipv6}")
        lines.extend(report.messages)
        return "\n".join(lines)

    def _rebuild(self) -> None:
        if self._data is None:
            self._replace_items([])
            return
        cards: list[urwid.Widget] = [
            self._build_interfaces_card(self._data),
            self._build_routing_card(self._data),
            self._build_shares_card(self._data),
        ]
        if self._config.network.show_listening_ports:
            cards.append(self._build_listening_ports_card(self._data))
        vpn_card = self._build_vpn_card(self._data)
        if vpn_card is not None:
            cards.append(vpn_card)
        self._replace_items(cards)

    def _unmount_share(self, share: NetworkShare) -> None:
        s = self._strings
        res = network.unmount_share(share.mountpoint)
        if res.success:
            self._callbacks.show_status(s.status.unmount_success.format(target=share.mountpoint))
        else:
            self._callbacks.show_status(
                s.status.action_failed.format(action=s.modals.act_unmount, reason=res.message),
                is_error=True,
            )
        self._callbacks.refresh_active(force_static=False)

    def _share_action(self, share: NetworkShare, key: str) -> bool:
        s = self._strings
        key = normalize_shortcut(key)
        if key == "m":
            if share.is_mounted:
                return False
            res = network.mount_share(share.mountpoint)
            if res.success:
                self._callbacks.show_status(s.status.mount_success.format(target=share.mountpoint))
            else:
                self._callbacks.show_status(
                    s.status.action_failed.format(action=s.modals.act_mount, reason=res.message),
                    is_error=True,
                )
            self._callbacks.refresh_active(force_static=False)
            return True

        if key == "u":
            if not share.is_mounted:
                return False
            if self._callbacks.is_unmount_protected(share.mountpoint):
                self._callbacks.show_status(
                    s.status.unmount_protected.format(target=share.mountpoint),
                    is_error=True,
                )
                return True
            self._callbacks.request_confirmation(
                s.modals.confirm_unmount.format(target=share.mountpoint),
                lambda: self._unmount_share(share),
            )
            return True

        if key in ("o", "enter"):
            if not share.is_mounted:
                res = network.mount_share(share.mountpoint)
                if not res.success:
                    self._callbacks.show_status(
                        s.status.action_failed.format(action=s.modals.act_mount, reason=res.message),
                        is_error=True,
                    )
                    return True
                self._callbacks.show_status(s.status.mount_success.format(target=share.mountpoint))
            self._callbacks.open_path(share.mountpoint)
            return True

        if key == "s" and share.is_mounted:
            self._callbacks.open_shell(share.mountpoint)
            return True

        if key == "c":
            self._callbacks.copy_text(share.mountpoint or share.source)
            return True

        return False

    def _copy_value_for_payload(self, payload: object) -> str | None:
        if isinstance(payload, NetworkInterface):
            if payload.ipv4_addrs:
                return payload.ipv4_addrs[0].split("/", 1)[0]
            if payload.ipv6_addrs:
                return payload.ipv6_addrs[0].split("/", 1)[0]
            return payload.mac or payload.name
        if isinstance(payload, NetworkShare):
            return payload.mountpoint or payload.source
        if isinstance(payload, ListeningPort):
            if ":" in payload.bind_address:
                return f"[{payload.bind_address}]:{payload.port}"
            return f"{payload.bind_address}:{payload.port}"
        if isinstance(payload, str) and payload:
            return payload
        return None

    def get_focused_hint_kind(self) -> str:
        row = self.get_focused_row()
        if row is not None and row.hint_kind == "none":
            return "network"
        return row.hint_kind if row is not None else "none"

    def handle_key(self, key: str) -> bool:
        key = normalize_shortcut(key)
        if key == "n":
            self._run_diagnostics()
            return True
        row = self.get_focused_row()
        if row is None:
            return False
        if isinstance(row.payload, NetworkShare):
            return self._share_action(row.payload, key)
        if key == "c":
            val = self._copy_value_for_payload(row.payload)
            if val:
                self._callbacks.copy_text(val)
                return True
        return False

    def get_context_actions(self) -> list[tuple[str, str, Callable[[], None]]]:
        row = self.get_focused_row()
        s = self._strings
        actions_list: list[tuple[str, str, Callable[[], None]]] = [
            (s.modals.act_run_diagnostics, "n", self._run_diagnostics),
        ]
        if row is None:
            return actions_list
        if isinstance(row.payload, NetworkShare):
            share = row.payload
            if not share.is_mounted:
                actions_list.append(
                    (s.modals.act_mount, "m", lambda: self._share_action(share, "m"))
                )
            else:
                if not self._callbacks.is_unmount_protected(share.mountpoint):
                    actions_list.append(
                        (s.modals.act_unmount, "u", lambda: self._share_action(share, "u"))
                    )
                actions_list.append(
                    (s.modals.act_open_shell, "s", lambda: self._share_action(share, "s"))
                )
            actions_list.append(
                (s.modals.act_open_fm, "o", lambda: self._share_action(share, "o"))
            )
            actions_list.append(
                (s.modals.act_copy_path, "c", lambda: self._share_action(share, "c"))
            )
            return actions_list

        val = self._copy_value_for_payload(row.payload)
        if val:
            actions_list.append(
                (s.modals.act_copy_value, "c", lambda: self._callbacks.copy_text(val))
            )
        return actions_list
