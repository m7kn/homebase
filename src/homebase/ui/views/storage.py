"""Storage view (category 2): Hierarchical block devices, SMART, and udisksctl actions."""

from collections.abc import Callable

import urwid

from homebase.config import AppConfig
from homebase.core import storage
from homebase.models import BlockDevice, StorageData, SystemMount
from homebase.strings import Strings
from homebase.ui.views.base import (
    BaseView,
    ViewCallbacks,
    get_block_device_actions,
    handle_block_device_key,
)
from homebase.ui.widgets import Card, SelectableRow, UsageBar, format_bytes, normalize_shortcut


class StorageView(BaseView):
    """Block device tree and unmounted volume manager."""

    def __init__(
        self,
        strings: Strings,
        callbacks: ViewCallbacks,
        config: AppConfig | None = None,
    ) -> None:
        super().__init__(strings, callbacks, config)
        self._data: StorageData | None = None
        self._show_system_mounts = False

    def _fmt(self, value: int | None) -> str:
        return format_bytes(value, unit_system=self._config.compute.unit_system)

    def refresh(self, *, force_static: bool = False, show_system_mounts: bool = False) -> None:
        self._show_system_mounts = show_system_mounts
        self._data = storage.get_storage_data(
            config=self._config.storage,
            show_system_mounts=show_system_mounts,
            force_smart=force_static,
        )
        self._rebuild()

    def _make_header_row(self) -> urwid.Widget:
        st = self._strings.storage
        return urwid.Columns(
            [
                ("weight", 2, urwid.Text(("header", st.col_device), wrap="clip")),
                ("weight", 1, urwid.Text(("header", st.col_label), wrap="clip")),
                ("fixed", 8, urwid.Text(("header", st.col_fstype), wrap="clip")),
                ("fixed", 10, urwid.Text(("header", st.col_size), align="right", wrap="clip")),
                ("fixed", 10, urwid.Text(("header", st.col_free), align="right", wrap="clip")),
                ("weight", 2, urwid.Text(("header", st.col_usage), wrap="clip")),
                ("weight", 2, urwid.Text(("header", st.col_mountpoint), wrap="clip")),
                ("fixed", 8, urwid.Text(("header", st.col_smart), align="right", wrap="clip")),
            ],
            dividechars=1,
        )

    def _make_device_row(
        self,
        dev: BlockDevice,
        *,
        prefix: str = "",
    ) -> SelectableRow:
        st = self._strings.storage
        is_mounted = dev.mountpoint is not None
        hint_kind = "partition_mounted" if is_mounted else "partition_unmounted"

        dev_title = f"{prefix}{dev.name}"
        if dev.dev_type == "disk":
            meta_parts = [p for p in (dev.transport, dev.model) if p]
            if meta_parts:
                dev_title = f"{dev_title} ({', '.join(meta_parts)})"

        label_str = dev.label or "—"
        fs_str = dev.fstype or "—"
        if dev.btrfs_subvolume:
            fs_str = f"{fs_str} ({dev.btrfs_subvolume})"
        elif dev.btrfs_compress:
            fs_str = f"{fs_str} ({dev.btrfs_compress})"
        size_str = self._fmt(dev.size_bytes)
        free_str = self._fmt(dev.avail_bytes) if dev.avail_bytes is not None else "—"

        if dev.use_percent is not None:
            usage_w: urwid.Widget = urwid.Columns(
                [
                    (
                        "weight",
                        1,
                        UsageBar(
                            dev.use_percent,
                            warn=self._config.storage.usage_warn,
                            crit=self._config.storage.usage_crit,
                        ),
                    ),
                    ("fixed", 6, urwid.Text(f" {dev.use_percent:4.0f}%")),
                ]
            )
        elif dev.dev_type == "disk":
            usage_w = urwid.Text(("muted", dev.dev_type), wrap="clip")
        else:
            usage_w = urwid.Text(("muted", "—"))

        mp_str = dev.mountpoint or "—"
        smart_str = dev.smart_status if dev.smart_status != "N/A" else st.smart_unavailable
        if dev.smart_status == "OK":
            smart_attr = "ok"
        elif dev.smart_status == "WARN":
            smart_attr = "warn"
        elif dev.smart_status == "FAILING":
            smart_attr = "error"
        else:
            smart_attr = "muted"

        cols = urwid.Columns(
            [
                ("weight", 2, urwid.Text(dev_title, wrap="clip")),
                ("weight", 1, urwid.Text(label_str, wrap="clip")),
                ("fixed", 8, urwid.Text(fs_str, wrap="clip")),
                ("fixed", 10, urwid.Text(size_str, align="right", wrap="clip")),
                ("fixed", 10, urwid.Text(free_str, align="right", wrap="clip")),
                ("weight", 2, usage_w),
                ("weight", 2, urwid.Text(mp_str, wrap="clip")),
                ("fixed", 8, urwid.Text((smart_attr, smart_str), align="right", wrap="clip")),
            ],
            dividechars=1,
        )
        return SelectableRow(cols, payload=dev, hint_kind=hint_kind)

    def _append_tree_rows(
        self,
        devices: tuple[BlockDevice, ...],
        out: list[urwid.Widget],
        *,
        indent: str = "",
    ) -> None:
        total = len(devices)
        for idx, dev in enumerate(devices):
            is_last = idx == total - 1
            if indent == "" and dev.dev_type == "disk":
                prefix = ""
                child_indent = ""
            else:
                branch = "└─ " if is_last else "├─ "
                prefix = f"{indent}{branch}"
                child_indent = f"{indent}{'   ' if is_last else '│  '}"

            out.append(self._make_device_row(dev, prefix=prefix))
            if dev.children:
                self._append_tree_rows(dev.children, out, indent=child_indent)

    def _rebuild(self) -> None:
        s = self._strings
        if self._data is None:
            self._replace_items([])
            return

        tree_widgets: list[urwid.Widget] = [self._make_header_row()]
        if self._data.devices:
            self._append_tree_rows(self._data.devices, tree_widgets)
        else:
            tree_widgets.append(urwid.Text(("muted", s.common.no_data)))

        unmounted_widgets: list[urwid.Widget] = []
        if self._data.unmounted_partitions:
            unmounted_widgets.append(self._make_header_row())
            for part in self._data.unmounted_partitions:
                unmounted_widgets.append(self._make_device_row(part))
        else:
            unmounted_widgets.append(urwid.Text(("muted", s.storage.no_unmounted_drives)))

        cards: list[urwid.Widget] = [
            Card(s.storage.mounted_section_title, tree_widgets),
            Card(s.storage.unmounted_section_title, unmounted_widgets),
            self._make_io_card(),
        ]
        if self._data.zfs_status:
            healthy = "all pools are healthy" in self._data.zfs_status.lower()
            attr = "ok" if healthy else "warn"
            cards.insert(
                0,
                Card(
                    s.storage.zfs_status_title,
                    [urwid.Text((attr, self._data.zfs_status))],
                ),
            )
        if self._show_system_mounts:
            cards.append(self._make_system_mounts_card())
        self._replace_items(cards)

    def _make_system_mount_header_row(self) -> urwid.Widget:
        st = self._strings.storage
        return urwid.Columns(
            [
                ("weight", 2, urwid.Text(("header", st.MOUNTPOINT), wrap="clip")),
                ("weight", 2, urwid.Text(("header", st.SOURCE), wrap="clip")),
                ("fixed", 12, urwid.Text(("header", st.col_fstype), wrap="clip")),
                ("weight", 3, urwid.Text(("header", st.SIZE_OPTIONS), wrap="clip")),
            ],
            dividechars=1,
        )

    def _make_system_mount_row(self, mount: SystemMount) -> SelectableRow:
        if mount.size != "—":
            size_options = f"{mount.size}  ·  {mount.options}" if mount.options else mount.size
        else:
            size_options = mount.options or "—"
        cols = urwid.Columns(
            [
                ("weight", 2, urwid.Text(mount.mountpoint, wrap="clip")),
                ("weight", 2, urwid.Text(("muted", mount.source), wrap="clip")),
                ("fixed", 12, urwid.Text(mount.fstype, wrap="clip")),
                ("weight", 3, urwid.Text(("muted", size_options), wrap="clip")),
            ],
            dividechars=1,
        )
        return SelectableRow(cols, payload=mount, hint_kind="place")

    def _make_system_mounts_card(self) -> Card:
        st = self._strings.storage
        widgets: list[urwid.Widget] = [self._make_system_mount_header_row()]
        mounts = self._data.system_mounts if self._data is not None else []
        if mounts:
            for mount in mounts:
                widgets.append(self._make_system_mount_row(mount))
        else:
            widgets.append(urwid.Text(("muted", self._strings.common.no_data)))
        return Card(st.SYSTEM_MOUNTS, widgets)

    def _iter_physical_disks(self) -> list[BlockDevice]:
        disks: list[BlockDevice] = []

        def walk(devices: tuple[BlockDevice, ...]) -> None:
            for dev in devices:
                if dev.dev_type == "disk" and not dev.kname.startswith(
                    ("loop", "zram", "ram", "sr")
                ):
                    disks.append(dev)
                if dev.children:
                    walk(dev.children)

        if self._data is not None:
            walk(self._data.devices)
        return disks

    def _make_io_card(self) -> Card:
        st = self._strings.storage
        widgets: list[urwid.Widget] = [
            urwid.Columns(
                [
                    ("weight", 2, urwid.Text(("header", st.col_device), wrap="clip")),
                    ("weight", 2, urwid.Text(("header", st.col_scheduler), wrap="clip")),
                    ("weight", 2, urwid.Text(("header", st.col_trim), wrap="clip")),
                ],
                dividechars=1,
            )
        ]
        disks = self._iter_physical_disks()
        if not disks:
            widgets.append(urwid.Text(("muted", st.io_no_devices)))
            return Card(st.io_card_title, widgets)
        for disk in disks:
            if disk.trim_supported is True:
                trim_text = st.trim_supported
                trim_attr = "ok"
            elif disk.trim_supported is False:
                trim_text = st.trim_unsupported
                trim_attr = "muted"
            else:
                trim_text = st.trim_unknown
                trim_attr = "muted"
            row = urwid.Columns(
                [
                    ("weight", 2, urwid.Text(("key", disk.name), wrap="clip")),
                    ("weight", 2, urwid.Text(disk.io_scheduler or st.trim_unknown, wrap="clip")),
                    ("weight", 2, urwid.Text((trim_attr, trim_text), wrap="clip")),
                ],
                dividechars=1,
            )
            widgets.append(SelectableRow(row, payload=disk, hint_kind="none"))
        return Card(st.io_card_title, widgets)

    def handle_key(self, key: str) -> bool:
        key = normalize_shortcut(key)
        row = self.get_focused_row()
        if row is None:
            return False
        if isinstance(row.payload, BlockDevice):
            return handle_block_device_key(row.payload, key, self._callbacks, self._strings)
        if isinstance(row.payload, SystemMount):
            mount = row.payload
            if key in ("o", "enter"):
                self._callbacks.open_path(mount.mountpoint)
                return True
            if key == "s":
                self._callbacks.open_shell(mount.mountpoint)
                return True
            if key == "c":
                self._callbacks.copy_text(mount.mountpoint)
                return True
        return False

    def get_context_actions(self) -> list[tuple[str, str, Callable[[], None]]]:
        row = self.get_focused_row()
        if row is not None and isinstance(row.payload, BlockDevice):
            return get_block_device_actions(row.payload, self._callbacks, self._strings)
        if row is not None and isinstance(row.payload, SystemMount):
            mount = row.payload
            s = self._strings
            return [
                (s.modals.act_open_fm, "Enter/o", lambda: self._callbacks.open_path(mount.mountpoint)),
                (s.modals.act_open_shell, "s", lambda: self._callbacks.open_shell(mount.mountpoint)),
                (s.modals.act_copy_path, "c", lambda: self._callbacks.copy_text(mount.mountpoint)),
            ]
        return []
