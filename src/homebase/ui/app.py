"""Main urwid application controller, focus management, timers, and screen suspension."""

from collections.abc import Callable
from dataclasses import replace
import os
from pathlib import Path
import sys
import threading
from typing import Any

import urwid

from homebase.config import (
    AppConfig,
    VALID_THEMES,
    VALID_VIEWS,
    config_signature,
    load_config,
    resolve_config_path,
    save_theme_preset,
    update_config_values,
    update_custom_places,
    validate_config_file,
    view_id_for_name,
    write_default_config,
)
from homebase.core import actions, export, runner, services, storage
from homebase.models import ActionResult, BlockDevice
from homebase.strings import get_strings
from homebase.ui.footer import Footer
from homebase.ui.modals import (
    ModalDialog,
    build_action_menu_modal,
    build_confirm_modal,
    build_help_modal,
    build_text_modal,
    build_theme_picker_modal,
    build_unit_status_modal,
    wrap_modal_overlay,
)
from homebase.ui.sidebar import (
    COMPACT_THRESHOLD_COLS,
    SIDEBAR_COMPACT_WIDTH,
    Sidebar,
)
from homebase.ui.theme import get_palette, theme_overrides
from homebase.ui.widgets import normalize_shortcut
from homebase.ui.views import (
    BaseView,
    ComputeView,
    ConfigView,
    DevicesView,
    EnvironmentView,
    NetworkView,
    OverviewView,
    PlacesView,
    ServicesView,
    SettingsView,
    StorageView,
    ViewCallbacks,
)

_CONFIG_WATCH_INTERVAL = 1.5
_REFRESH_FIELD_BY_VIEW = {
    "config": "sysconfig",
    "settings": "settings",
}


def _reset_keyboard_protocol() -> None:
    """Pop any lingering Kitty/CSI-u keyboard protocol mode before input handling."""
    sys.stdout.write("\x1b[<u")
    sys.stdout.flush()


def _create_screen() -> urwid.display.raw.Screen:
    """Create a screen with enough colors to render the high-color palettes."""
    screen = urwid.display.raw.Screen()
    truecolor = screen.colors == 2**24 or os.environ.get("COLORTERM", "").lower() in {
        "truecolor",
        "24bit",
    }
    screen.set_terminal_properties(colors=2**24 if truecolor else 256)
    return screen


class _ResponsiveColumns(urwid.Columns):
    """Columns container that updates sidebar width and notifies on focus switches."""

    def __init__(
        self,
        widget_list: list[tuple[Any, ...]],
        on_width_check: Callable[[int], None],
        on_focus_change: Callable[[], None],
    ) -> None:
        self._on_width_check = on_width_check
        self._on_focus_change = on_focus_change
        super().__init__(widget_list)

    def render(self, size: tuple[int, int], focus: bool = False) -> urwid.Canvas:
        if size:
            self._on_width_check(size[0])
        return super().render(size, focus=focus)

    def keypress(self, size: tuple[int, int], key: str) -> str | None:
        prev_pos = self.focus_position
        unhandled = super().keypress(size, key)
        if self.focus_position != prev_pos:
            self._on_focus_change()
        return unhandled


class HomebaseApp(ViewCallbacks):
    """Top-level TUI application controller."""

    def __init__(
        self,
        config: AppConfig,
        *,
        initial_category: int | None = None,
        warning: str | None = None,
        config_path: str | Path | None = None,
    ) -> None:
        self.config = config
        self.warning = warning
        self.strings = get_strings("en")
        self._config_path = (
            Path(config_path).expanduser()
            if config_path is not None
            else resolve_config_path()
        )
        self.show_system_mounts = False
        self.sidebar_width = max(8, config.ui.sidebar_width)
        self.loop: urwid.MainLoop | None = None
        self._view_refresh_alarm: Any = None
        self._config_watch_alarm: Any = None
        self._config_sig = config_signature(self._config_path)
        self._active_category = max(
            1,
            min(
                10,
                initial_category
                if initial_category is not None
                else view_id_for_name(config.general.default_view),
            ),
        )

        self.sidebar = Sidebar(
            self.strings,
            initial_category=self._active_category,
            on_select=self._on_category_selected,
            full_width=self.sidebar_width,
        )
        self.footer = Footer(self.strings, show_hints=config.ui.show_footer_hints)
        self.views: dict[int, BaseView] = self._create_views()
        self._loaded_views: set[int] = set()

        self._content_holder = urwid.WidgetPlaceholder(self.views[self._active_category])
        self._columns = _ResponsiveColumns(
            [
                ("fixed", self.sidebar_width, self.sidebar),
                ("weight", 1, self._content_holder),
            ],
            on_width_check=self._apply_responsive_width,
            on_focus_change=self._update_footer_hints,
        )
        self._frame = urwid.Frame(
            body=urwid.AttrMap(self._columns, "body"),
            footer=self.footer,
        )
        self._frame_body = urwid.AttrMap(self._frame, "body")
        self._active_modal: ModalDialog | None = None
        self._root_holder = urwid.WidgetPlaceholder(self._frame_body)
        self.root_widget: urwid.Widget = self._root_holder

        self._activate_category(self._active_category, refresh=True, force_static=True)
        self._update_footer_hints()
        if self.warning:
            self.footer.show_warning(
                self.strings.status.config_warning.format(message=self.warning)
            )

    def _create_views(self) -> dict[int, BaseView]:
        return {
            1: OverviewView(self.strings, self, config=self.config),
            2: ComputeView(self.strings, self, config=self.config),
            3: StorageView(self.strings, self, config=self.config),
            4: NetworkView(self.strings, self, config=self.config),
            5: DevicesView(self.strings, self, config=self.config),
            6: ServicesView(self.strings, self, config=self.config),
            7: EnvironmentView(self.strings, self, config=self.config),
            8: PlacesView(self.strings, self, config=self.config),
            9: ConfigView(self.strings, self, config=self.config),
            10: SettingsView(self.strings, self, config=self.config),
        }

    @property
    def active_view(self) -> BaseView:
        return self.views[self._active_category]

    def _apply_responsive_width(self, cols: int) -> None:
        compact = cols < COMPACT_THRESHOLD_COLS
        if self.sidebar.set_compact(compact):
            width = SIDEBAR_COMPACT_WIDTH if compact else self.sidebar_width
            self._columns.contents[0] = (
                self.sidebar,
                self._columns.options("given", width),
            )

    def _on_category_selected(self, category_id: int) -> None:
        self._activate_category(category_id, refresh=True, force_static=False)

    def _activate_category(
        self,
        category_id: int,
        *,
        refresh: bool = True,
        force_static: bool = False,
    ) -> None:
        old_view = self.views.get(self._active_category)
        if old_view is not None:
            old_view.deactivate_filter(clear=True)
        self._cancel_view_refresh()
        self._active_category = max(1, min(10, category_id))
        view = self.views[self._active_category]
        self._content_holder.original_widget = view
        if refresh:
            is_first = self._active_category not in self._loaded_views
            self._safe_refresh_view(view, force_static=force_static or is_first)
            self._loaded_views.add(self._active_category)
        self._update_footer_hints()
        self._schedule_view_refresh()

    def _safe_refresh_view(self, view: BaseView, *, force_static: bool) -> None:
        try:
            view.refresh(
                force_static=force_static,
                show_system_mounts=self.show_system_mounts,
            )
        except Exception as exc:
            self.show_status(
                self.strings.status.action_failed.format(
                    action=self.strings.modals.act_refresh,
                    reason=str(exc),
                ),
                is_error=True,
            )

    def _update_footer_hints(self) -> None:
        f = self.strings.footer
        if self._columns.focus_position == 0:
            self.footer.set_hints(f.menu_hints)
            self.footer.set_auto_refresh(self._view_refresh_interval())
            if self._view_refresh_alarm is None and not self._should_pause_refresh():
                self._schedule_view_refresh()
            return

        hint_kind = self.active_view.get_focused_hint_kind()
        hint_map = {
            "partition_unmounted": f.partition_unmounted_hints,
            "partition_mounted": f.partition_mounted_hints,
            "place": f.place_hints,
            "trash": f.trash_hints,
            "network": f.network_hints,
            "network_share": f.network_share_hints,
            "service": f.service_hints,
            "scheduled": f.scheduled_hints,
            "bluetooth": f.bluetooth_hints,
            "listening_port": f.listening_port_hints,
            "container": f.container_hints,
            "environment": f.environment_hints,
            "config": f.config_hints,
            "config_file": f.config_hints,
            "config_param": f.config_hints,
            "setting": f.settings_hints,
        }
        allow_unmount = True
        row = self.active_view.get_focused_row()
        payload = getattr(row, "payload", None)
        if isinstance(payload, BlockDevice):
            allow_unmount = not storage.is_protected_mountpoint(
                payload.mountpoint, self.config.storage
            )
        elif hasattr(payload, "mountpoint") and isinstance(
            getattr(payload, "mountpoint", None), str
        ):
            allow_unmount = not storage.is_protected_mountpoint(
                payload.mountpoint, self.config.storage
            )
        self.footer.set_hints(
            hint_map.get(hint_kind, f.menu_hints),
            allow_power_off=self._focused_power_off_allowed(),
            allow_unmount=allow_unmount,
        )
        self.footer.set_auto_refresh(self._view_refresh_interval())
        if self._view_refresh_alarm is None and not self._should_pause_refresh():
            self._schedule_view_refresh()

    def _focused_power_off_allowed(self) -> bool:
        row = self.active_view.get_focused_row()
        dev = getattr(row, "payload", None)
        if isinstance(dev, BlockDevice):
            return storage.can_power_off(dev)
        return True

    def is_unmount_protected(self, mountpoint: str | None) -> bool:
        return storage.is_protected_mountpoint(mountpoint, self.config.storage)

    def request_confirmation(
        self,
        question: str,
        on_confirm: Callable[[], None],
        *,
        always: bool = False,
    ) -> None:
        """Ask for confirmation when enabled; otherwise run the action immediately."""
        if not always and not self.config.general.confirm_actions:
            on_confirm()
            return
        dialog = build_confirm_modal(
            self.strings,
            question,
            on_confirm=lambda: self._confirmed(on_confirm),
            on_close=self.close_modal,
        )
        self._show_modal(dialog)

    def _confirmed(self, on_confirm: Callable[[], None]) -> None:
        self.close_modal()
        on_confirm()

    # --- ViewCallbacks ---

    def show_status(self, message: str, *, is_error: bool = False) -> None:
        self.footer.show_status(message, is_error=is_error, loop=self.loop)

    def redraw(self) -> None:
        if self.loop is not None:
            self.loop.draw_screen()

    def run_background(
        self,
        work: Callable[[], Any],
        on_complete: Callable[[Any], None],
        *,
        message: str,
    ) -> None:
        """Run blocking work in a worker thread and resume on the UI thread."""
        self.show_status(message)
        if self.loop is None:
            on_complete(work())
            return

        holder: dict[str, Any] = {}
        write_fd_holder: list[int | None] = [None]

        def worker() -> None:
            try:
                holder["result"] = work()
            except Exception as exc:  # defensive: background work must not crash the UI
                holder["error"] = exc
            finally:
                write_fd = write_fd_holder[0]
                if write_fd is not None:
                    try:
                        os.write(write_fd, b"x")
                    except OSError:
                        pass

        def watcher(_data: bytes) -> bool:
            write_fd = write_fd_holder[0]
            if write_fd is not None:
                try:
                    os.close(write_fd)
                except OSError:
                    pass
                write_fd_holder[0] = None
            if "error" in holder:
                self.show_status(
                    self.strings.status.action_failed.format(
                        action=self.strings.modals.act_refresh,
                        reason=str(holder["error"]),
                    ),
                    is_error=True,
                )
            else:
                on_complete(holder.get("result"))
            self.redraw()
            return False

        write_fd_holder[0] = self.loop.watch_pipe(watcher)
        threading.Thread(target=worker, daemon=True).start()

    def open_text_modal(self, title: str, text: str) -> None:
        dialog = build_text_modal(self.strings, title, text, on_close=self.close_modal)
        self._show_modal(dialog)

    def copy_text(self, value: str) -> None:
        res = actions.copy_to_clipboard(value)
        if res.success:
            self.show_status(self.strings.status.copied.format(value=value))
        else:
            self.show_status(
                self.strings.status.action_failed.format(
                    action=self.strings.modals.act_copy_value,
                    reason=res.message,
                ),
                is_error=True,
            )

    def open_path(self, path: str) -> None:
        action_label = self.strings.modals.act_open_fm
        if actions.uses_terminal_file_manager(self.config):
            self._run_suspended(
                lambda: actions.launch_file_manager(path, self.config),
                action_label=action_label,
            )
            return
        try:
            res = actions.launch_file_manager(path, self.config)
        except (FileNotFoundError, OSError) as exc:
            res = ActionResult(success=False, message=str(exc))
        if self.loop is not None:
            self.loop.draw_screen()
        if not res.success:
            self.show_status(
                self.strings.status.action_failed.format(
                    action=action_label,
                    reason=res.message,
                ),
                is_error=True,
            )

    def open_shell(self, path: str) -> None:
        self._run_suspended(
            lambda: actions.launch_shell(path, self.config),
            action_label=self.strings.modals.act_open_shell,
        )

    def edit_file(self, path: str) -> None:
        self.show_status(
            self.strings.status.edit_started.format(target=path)
        )
        self.redraw()
        self._run_suspended(
            lambda: actions.launch_editor(path),
            action_label=self.strings.modals.act_edit_editor,
        )

    def empty_trash(self) -> None:
        self.refresh_active(force_static=False)

    def _run_suspended(self, runner_fn: Callable[[], Any], *, action_label: str) -> None:
        if self.loop is None:
            return
        self.loop.screen.stop()
        try:
            res = runner_fn()
        finally:
            self.loop.screen.start()
            _reset_keyboard_protocol()
            self.loop.draw_screen()
        self.refresh_active(force_static=True)
        self.loop.draw_screen()
        if hasattr(res, "success") and not res.success:
            self.show_status(
                self.strings.status.action_failed.format(
                    action=action_label,
                    reason=res.message,
                ),
                is_error=True,
            )

    def perform_storage_action(self, action: str, kname: str) -> ActionResult:
        """Run a mount/unmount, retrying interactively when Polkit auth is required."""
        if action == "mount":
            fn = storage.mount_device
            success_template = self.strings.status.mount_success
            failure_action = self.strings.modals.act_mount
        elif action == "unmount":
            fn = storage.unmount_device
            success_template = self.strings.status.unmount_success
            failure_action = self.strings.modals.act_unmount
        else:
            return ActionResult(success=False, message=f"Unknown storage action: {action}")

        res = fn(kname)
        if not res.success and res.needs_auth:
            res = self._retry_storage_action(fn, kname)

        self.refresh_active(force_static=False)
        if res.success:
            self.show_status(success_template.format(target=res.message))
        else:
            self.show_status(
                self.strings.status.action_failed.format(
                    action=failure_action,
                    reason=res.message,
                ),
                is_error=True,
            )
        if self.loop is not None:
            self.loop.draw_screen()
        return res

    def _retry_storage_action(
        self,
        fn: Callable[..., ActionResult],
        kname: str,
    ) -> ActionResult:
        if self.loop is None:
            return fn(kname, interactive=True)
        self.loop.screen.stop()
        try:
            return fn(kname, interactive=True)
        finally:
            self.loop.screen.start()
            _reset_keyboard_protocol()
            self.loop.draw_screen()

    def refresh_active(self, *, force_static: bool = False) -> None:
        self._safe_refresh_view(self.active_view, force_static=force_static)
        self._loaded_views.add(self._active_category)
        self._update_footer_hints()

    # --- Modals ---

    def _show_modal(self, dialog: ModalDialog) -> None:
        self._cancel_view_refresh()
        self._active_modal = dialog
        self._root_holder.original_widget = urwid.AttrMap(
            wrap_modal_overlay(dialog, self._frame),
            "body",
        )

    def close_modal(self) -> None:
        self._active_modal = None
        self._root_holder.original_widget = self._frame_body
        self._update_footer_hints()
        self._schedule_view_refresh()

    def open_action_menu(self) -> None:
        ctx_actions = self.active_view.get_context_actions() if self._columns.focus_position == 1 else []
        dialog = build_action_menu_modal(
            self.strings,
            context_actions=ctx_actions,
            allow_power_off=self._focused_power_off_allowed(),
            on_select_category=lambda cid: self.sidebar.select_category(cid, notify=True),
            on_toggle_hidden=self._toggle_system_mounts,
            on_refresh=self._manual_refresh,
            on_open_help=self.open_help_modal,
            on_theme=self.open_theme_modal,
            on_export=self._export_report,
            on_quit=self._quit_app,
            on_close=self.close_modal,
        )
        self._show_modal(dialog)

    def open_theme_modal(self) -> None:
        dialog = build_theme_picker_modal(
            self.strings,
            VALID_THEMES,
            self.config.theme.preset,
            on_preview=self._preview_theme,
            on_commit=self._commit_theme,
        )
        self._show_modal(dialog)

    def _set_active_theme(self, preset: str) -> None:
        if preset not in VALID_THEMES:
            return
        self.config = replace(
            self.config,
            theme=replace(self.config.theme, preset=preset),
        )
        if self.loop is not None:
            palette = get_palette(
                preset,
                overrides=theme_overrides(self.config.theme),
            )
            self.loop.screen.register_palette(palette)

    def _preview_theme(self, preset: str) -> None:
        self._set_active_theme(preset)
        if self.loop is not None:
            self.loop.draw_screen()

    def _commit_theme(self, preset: str) -> None:
        self._set_active_theme(preset)
        self.close_modal()
        ok, message = save_theme_preset(self._config_path, preset)
        if ok:
            self._config_sig = config_signature(self._config_path)
            self.show_status(self.strings.status.theme_saved.format(preset=preset))
        else:
            self.show_status(
                self.strings.status.theme_save_failed.format(reason=message),
                is_error=True,
            )
        self.redraw()

    def _display_setting_value(self, value: Any) -> str:
        if value is None:
            return self.strings.settings.value_default
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, (list, tuple)):
            if not value:
                return self.strings.settings.list_empty
            if all(hasattr(item, "name") and hasattr(item, "path") for item in value):
                return ", ".join(f"{item.name}={item.path}" for item in value)
            return ", ".join(str(item) for item in value)
        if isinstance(value, float):
            return f"{value:g}"
        return str(value)

    def apply_setting(
        self,
        section: str,
        key: str,
        value: Any,
        *,
        display: str | None = None,
    ) -> bool:
        """Persist one setting, update the active config, and apply side effects."""
        section_obj = getattr(self.config, section, None)
        if section_obj is None:
            self.show_status(
                self.strings.status.settings_save_failed.format(
                    reason=f"unknown section {section!r}"
                ),
                is_error=True,
            )
            self.redraw()
            return False
        try:
            updated_section = replace(section_obj, **{key: value})
            updated_config = replace(self.config, **{section: updated_section})
        except TypeError as exc:
            self.show_status(
                self.strings.status.settings_save_failed.format(reason=str(exc)),
                is_error=True,
            )
            self.redraw()
            return False

        if section == "places" and key == "custom":
            ok, message = update_custom_places(self._config_path, list(value))
        else:
            ok, message = update_config_values(
                self._config_path,
                {(section, key): value},
            )
        if not ok:
            self.show_status(
                self.strings.status.settings_save_failed.format(reason=message),
                is_error=True,
            )
            self.redraw()
            return False

        self.config = updated_config
        self._config_sig = config_signature(self._config_path)
        self._apply_config_side_effects()
        self._safe_refresh_view(self.active_view, force_static=False)
        self._loaded_views.add(self._active_category)
        shown = display if display is not None else self._display_setting_value(value)
        self.show_status(
            self.strings.status.settings_saved.format(
                key=f"{section}.{key}",
                value=shown,
            )
        )
        self.redraw()
        return True

    def open_config_editor(self) -> None:
        self.edit_file(str(self._config_path))

    def reload_config(self) -> None:
        """Reload config.toml from disk and apply every live side effect."""
        new_config, warning = load_config(self._config_path)
        self.config = new_config
        self._config_sig = config_signature(self._config_path)
        self._apply_config_side_effects()
        self._safe_refresh_view(self.active_view, force_static=False)
        self._loaded_views.add(self._active_category)
        if warning:
            self.show_status(
                self.strings.status.config_reload_failed.format(reason=warning),
                is_error=True,
            )
        else:
            self.show_status(self.strings.settings.reloaded)
        self.redraw()

    def reset_config_defaults(self) -> None:
        def _reset() -> None:
            try:
                write_default_config(self._config_path, force=True)
            except OSError as exc:
                self.show_status(
                    self.strings.status.settings_save_failed.format(reason=str(exc)),
                    is_error=True,
                )
                self.redraw()
                return
            self.reload_config()
            self.show_status(self.strings.settings.reset_done)
            self.redraw()

        self.request_confirmation(
            self.strings.settings.confirm_reset,
            _reset,
            always=True,
        )

    def _apply_mouse_support(self) -> None:
        if self.loop is None:
            return
        enabled = bool(self.config.ui.mouse_support)
        self.loop.handle_mouse = enabled
        try:
            self.loop.screen.set_mouse_tracking(enabled)
        except Exception:
            pass

    def _apply_sidebar_width(self) -> None:
        self.sidebar_width = max(8, self.config.ui.sidebar_width)
        if self.sidebar.is_compact:
            width = SIDEBAR_COMPACT_WIDTH
        else:
            width = self.sidebar_width
        try:
            self._columns.contents[0] = (
                self.sidebar,
                self._columns.options("given", width),
            )
        except (AttributeError, TypeError):
            pass

    def _apply_config_side_effects(self) -> None:
        runner.set_default_timeout(self.config.general.command_timeout)
        if self.loop is not None:
            palette = get_palette(
                self.config.theme.preset,
                overrides=theme_overrides(self.config.theme),
            )
            self.loop.screen.register_palette(palette)
        self._apply_mouse_support()
        self._apply_sidebar_width()
        self.footer.set_show_hints(self.config.ui.show_footer_hints)
        for view in self.views.values():
            view.set_config(self.config)
        self._update_footer_hints()
        self._schedule_view_refresh()
        self.redraw()

    def open_help_modal(self) -> None:
        diag = actions.get_tool_diagnostics(self.config)
        dialog = build_help_modal(
            self.strings,
            diag,
            on_close=self.close_modal,
            on_category=lambda cid: self.sidebar.select_category(cid, notify=True),
        )
        self._show_modal(dialog)

    def open_unit_modal(self, unit_name: str, scope: str = "system") -> None:
        status_text = services.get_unit_status(unit_name, scope)
        dialog = build_unit_status_modal(
            self.strings,
            unit_name,
            status_text,
            on_close=self.close_modal,
        )
        self._show_modal(dialog)

    def on_view_focus_changed(self) -> None:
        self._update_footer_hints()

    # --- Input & Event Loop ---

    def _quit_app(self) -> None:
        raise urwid.ExitMainLoop()

    def _export_report(self) -> None:
        target = Path.home() / "homebase-report.md"
        self.show_status(self.strings.modals.act_export_report)
        self.redraw()
        try:
            report = export.render_report_markdown(export.collect_report(self.config))
            target.write_text(report, encoding="utf-8")
        except OSError as exc:
            self.show_status(
                self.strings.status.report_failed.format(reason=str(exc)),
                is_error=True,
            )
            return
        except Exception as exc:  # defensive: export must not crash the TUI
            self.show_status(
                self.strings.status.report_failed.format(reason=str(exc)),
                is_error=True,
            )
            return
        self.show_status(self.strings.status.report_saved.format(target=target))
        self.redraw()

    def _manual_refresh(self) -> None:
        self.refresh_active(force_static=True)
        self._schedule_view_refresh()
        self.show_status(self.strings.common.refreshed)

    def _toggle_system_mounts(self) -> None:
        self.show_system_mounts = not self.show_system_mounts
        self._safe_refresh_view(self.views[3], force_static=False)
        self._loaded_views.add(3)
        self._update_footer_hints()
        msg = (
            self.strings.common.system_mounts_shown
            if self.show_system_mounts
            else self.strings.common.system_mounts_hidden
        )
        self.show_status(msg)

    def focus_content(self) -> None:
        self._columns.focus_position = 1
        self._update_footer_hints()

    def focus_sidebar(self) -> None:
        self._columns.focus_position = 0
        self._update_footer_hints()

    def handle_unhandled_input(self, key: str) -> bool | None:
        raw_key = key
        key = normalize_shortcut(key)
        if key == "window resize":
            if self.loop is not None:
                cols, _ = self.loop.screen.get_cols_rows()
                self._apply_responsive_width(cols)
            return True

        if self._active_modal is not None:
            return None

        if key in ("q", "ctrl c"):
            self._quit_app()

        if key in ("f10", " ", ":"):
            if (
                key == " "
                and self._columns.focus_position == 1
                and getattr(self.active_view, "handles_space_key", False)
                and self.active_view.handle_key(" ")
            ):
                return True
            self.open_action_menu()
            return True

        if key in ("?", "f1"):
            self.open_help_modal()
            return True

        if key == "/":
            if self._columns.focus_position == 0:
                self.focus_content()
            self._cancel_view_refresh()
            self.active_view.activate_filter()
            return True

        if key in ("0", ",", "f2") and not self._text_input_active():
            self.sidebar.select_category(10, notify=True)
            return True

        if key == "t" and raw_key != "T":
            if (
                self._columns.focus_position == 1
                and self.active_view.filter_bar_active
            ):
                return None
            self.open_theme_modal()
            return True

        if key == "e":
            self._export_report()
            return True

        if key in ("1", "2", "3", "4", "5", "6", "7", "8", "9"):
            self.sidebar.select_category(int(key), notify=True)
            return True

        if key in ("tab", "right", "l") and self._columns.focus_position == 0:
            self.focus_content()
            return True

        if (
            key == "esc"
            and self._columns.focus_position == 1
            and self.active_view.filter_query
        ):
            self.active_view.deactivate_filter(clear=True)
            self._schedule_view_refresh()
            return True

        if key in ("shift tab", "left", "h", "esc") and self._columns.focus_position == 1:
            if (
                key == "left"
                and getattr(self.active_view, "handles_horizontal_keys", False)
                and self.active_view.handle_key(key)
            ):
                return True
            self.focus_sidebar()
            return True

        if key == "enter" and self._columns.focus_position == 0:
            self.focus_content()
            return True

        if key in ("r", "f5"):
            self._manual_refresh()
            return True

        if key == ".":
            self._toggle_system_mounts()
            return True

        if self._columns.focus_position == 1:
            if self.active_view.handle_key(key):
                return True

        return None

    def _view_name(self) -> str:
        index = max(1, min(len(VALID_VIEWS), self._active_category))
        return VALID_VIEWS[index - 1]

    def _view_refresh_interval(self) -> float:
        override = self.config.general.refresh_interval
        if override > 0:
            return override
        name = self._view_name()
        field = _REFRESH_FIELD_BY_VIEW.get(name, name)
        try:
            return float(getattr(self.config.refresh, field, 0.0))
        except (TypeError, ValueError):
            return 0.0

    def _text_input_active(self) -> bool:
        if (
            self._columns.focus_position == 1
            and self.active_view.filter_bar_active
        ):
            return True
        return bool(getattr(self.active_view, "input_active", False))

    def _should_pause_refresh(self) -> bool:
        if not self.config.refresh.pause_refresh_when_unfocused_or_modal:
            return False
        if self._active_modal is not None:
            return True
        if self.active_view.filter_bar_active:
            return True
        return bool(getattr(self.active_view, "input_active", False))

    def _cancel_view_refresh(self) -> None:
        if self.loop is not None and self._view_refresh_alarm is not None:
            try:
                self.loop.remove_alarm(self._view_refresh_alarm)
            except Exception:
                pass
        self._view_refresh_alarm = None
        self.footer.set_auto_refresh(None)

    def _schedule_view_refresh(self) -> None:
        self._cancel_view_refresh()
        if self.loop is None:
            return
        if self._should_pause_refresh():
            self.footer.set_auto_refresh(None)
            return
        interval = self._view_refresh_interval()
        if interval <= 0:
            self.footer.set_auto_refresh(None)
            return
        self.footer.set_auto_refresh(interval)
        self._view_refresh_alarm = self.loop.set_alarm_in(
            interval,
            self._on_view_refresh_timer,
        )

    def _on_view_refresh_timer(self, _loop: urwid.MainLoop, _user_data: Any) -> None:
        self._view_refresh_alarm = None
        if not self._should_pause_refresh():
            self.refresh_active(force_static=False)
        self._schedule_view_refresh()

    def _schedule_config_watch(self) -> None:
        if self.loop is None:
            return
        if self._config_watch_alarm is not None:
            try:
                self.loop.remove_alarm(self._config_watch_alarm)
            except Exception:
                pass
        self._config_watch_alarm = self.loop.set_alarm_in(
            _CONFIG_WATCH_INTERVAL,
            self._on_config_watch_timer,
        )

    def _on_config_watch_timer(self, _loop: urwid.MainLoop, _user_data: Any) -> None:
        self._config_watch_alarm = None
        self._check_config_changes()
        self._schedule_config_watch()

    def _check_config_changes(self) -> None:
        current = config_signature(self._config_path)
        if current is None or current == self._config_sig:
            return
        error = validate_config_file(self._config_path)
        if error is not None:
            self._config_sig = current
            self.show_status(
                self.strings.status.config_reload_failed.format(reason=error),
                is_error=True,
            )
            return

        new_config, warning = load_config(self._config_path)
        self._config_sig = current
        self.config = new_config
        self._apply_config_side_effects()
        self._safe_refresh_view(self.active_view, force_static=False)
        self._loaded_views.add(self._active_category)
        if warning:
            self.show_status(
                self.strings.status.config_reload_failed.format(reason=warning),
                is_error=True,
            )
        else:
            self.show_status(self.strings.status.config_reloaded)
        self.redraw()

    def run(self) -> int:
        """Start the urwid MainLoop and return process exit code."""
        palette = get_palette(
            self.config.theme.preset,
            overrides=theme_overrides(self.config.theme),
        )
        self.loop = urwid.MainLoop(
            self.root_widget,
            palette=palette,
            screen=_create_screen(),
            unhandled_input=self.handle_unhandled_input,
            handle_mouse=self.config.ui.mouse_support,
        )
        cols, _ = self.loop.screen.get_cols_rows()
        self._apply_responsive_width(cols)
        self._apply_mouse_support()
        self._schedule_view_refresh()
        self._schedule_config_watch()

        _reset_keyboard_protocol()
        try:
            self.loop.run()
        except KeyboardInterrupt:
            pass
        finally:
            for alarm_name in (
                "_view_refresh_alarm",
                "_config_watch_alarm",
            ):
                handle = getattr(self, alarm_name, None)
                if handle is None:
                    continue
                try:
                    self.loop.remove_alarm(handle)
                except Exception:
                    pass
                setattr(self, alarm_name, None)
        return 0


def run_app(
    config: AppConfig,
    *,
    initial_category: int | None = None,
    warning: str | None = None,
    config_path: str | Path | None = None,
) -> int:
    """Create and run the homebase urwid TUI application."""
    app = HomebaseApp(
        config,
        initial_category=initial_category,
        warning=warning,
        config_path=config_path,
    )
    return app.run()
