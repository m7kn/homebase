# Feature Implementation Specification (`v0.4.0`)

## Architectural Rules & Constraints

All new features **MUST** follow the existing `homebase` architecture:

1. **Zero New Python Dependencies:** Only use Python `>= 3.12` standard library modules (`os`, `stat`, `pathlib`, `subprocess`, `shutil`, `re`, `json`, `time`, etc.) and `urwid`.
2. **Strict Layer Separation:**
   - `src/homebase/core/`: Data collection, parsing, `/proc` & `/sys` reads, and CLI/filesystem actions. Never import `urwid` here.
   - `src/homebase/models.py`: Typed `@dataclass(slots=True)` definitions for all new entities.
   - `src/homebase/ui/`: `urwid` views, tables, keybindings, timers, and modals.
   - `src/homebase/strings.py`: All user-facing English UI labels, column headers, footer hints, help entries, and error messages.
   - `src/homebase/config.py`: Typed config dataclasses, defaults, validation, comment-preserving updater, and TOML template generation.
3. **Graceful Degradation:** Every external CLI tool (`systemctl`, `crontab`, `pacman`, `dpkg-query`, `rpm`, `flatpak`, `$EDITOR`) must be checked via `shutil.which()` or safe path checks with fallbacks when missing or unreadable.
4. **Nuitka Compatibility:** Avoid dynamic `importlib` module discovery; keep all imports static and explicit.

---

## 1. Per-View Auto-Refresh & Live Config File Watcher

### 1.1 Per-View Refresh Intervals (`config.py` & `ui/app.py`)

Currently, views can feel static unless manually refreshed with `r` / `F5`, or only rely on a single global `general.refresh_interval`.

- **Config (`[refresh]` section in `config.py`):**
  - Keep `general.refresh_interval` as a fallback / global override (`0.0` = use per-view defaults; `> 0.0` = override all views unless customized, or fall back to `[refresh]` per-view values).
  - Add a `[refresh]` config section with sensible, non-intrusive per-view defaults (in seconds; `0.0` disables auto-refresh for that view):
    - `overview = 3.0`
    - `compute = 2.0`
    - `storage = 10.0`
    - `network = 5.0`
    - `devices = 5.0`
    - `services = 5.0`
    - `environment = 0.0`
    - `places = 10.0`
    - `config = 0.0`
  - Add `pause_refresh_when_unfocused_or_modal: bool = True` so background timers never disrupt open modals (`F10`, `t`, `,`, log viewer) or active `/` filter input.
- **UI Loop Timer (`ui/app.py`):**
  - Schedule an `urwid` alarm (`loop.set_alarm_in(...)`) tied **only to the currently active category view** (`1`–`9`).
  - When switching categories (`1`–`9`), immediately cancel the previous view's alarm, load/refresh the newly activated view if needed, and schedule its own configured interval.
  - Preserve scroll/focus position (`ListBox` focus index) across automatic refreshes so the user's cursor does not jump back to the top.
  - Display a subtle indicator in the header or footer when auto-refresh is active for the current view (e.g. `Auto: 2s`).

### 1.2 Automatic `config.toml` Change Detection & Hot-Reload (`config.py` & `ui/app.py`)

- **Core / Config (`config.py`):**
  - Track the resolved `config.toml` file's `st_mtime_ns` and `st_size` whenever loaded or saved by `homebase` itself (updating the stored signature on internal saves so self-writes don't trigger redundant reload notifications).
  - Implement `has_config_changed(path: Path, last_sig: tuple[int, int] | None) -> bool`.
- **UI Loop Watcher (`ui/app.py`):**
  - Run a lightweight periodic check (e.g. every `1.5s` via `loop.set_alarm_in`) on `config_path.stat()`.
  - When an external modification is detected:
    1. Reload and validate `config.toml` (falling back safely with a footer warning if the user saved invalid TOML syntax mid-edit).
    2. Re-register the active `urwid` palette if `[theme]` changed.
    3. Apply updated `mouse_support`, footer hints, sidebar width, refresh intervals, and active view data.
    4. Show a brief confirmation in the footer (`Config reloaded`).

---

## 2. New Category: `9 Config` (System & User Configurations)

Add `9 Config` as the 9th sidebar item (`key = "9"`, name = `"Config"`, category id = `"config"`), covering the machine's active system parameters, `/etc` configuration files, and user dotfiles/XDG configs.

### 2.1 Core Collector (`core/sysconfig.py`)

- **Section A — Active System Parameters:**
  - **Timezone:** Resolve `/etc/localtime` symlink target (e.g. `Europe/Budapest`) or read `/etc/timezone`.
  - **Locale & Keymap:** Parse `LANG` / `LC_*` from `/etc/locale.conf` and `KEYMAP` from `/etc/vconsole.conf`.
  - **Boot & Kernel:** Read `/proc/cmdline` and detect bootloader config (`/boot/loader/loader.conf` or `/etc/default/grub`).
  - **Key `sysctl` Parameters:** Read directly from `/proc/sys/` (no subprocess needed):
    - `vm.swappiness` (`/proc/sys/vm/swappiness`)
    - `fs.inotify.max_user_watches` (`/proc/sys/fs/inotify/max_user_watches`)
    - `net.ipv4.ip_forward` (`/proc/sys/net/ipv4/ip_forward`)
    - `kernel.sysrq` (`/proc/sys/kernel/sysrq`)
  - **Package Manager Summary:** Count installed packages from local databases without network calls (`pacman`: directories in `/var/lib/pacman/local`; `dpkg`: `Status: install ok installed` entries in `/var/lib/dpkg/status`; `rpm` / `flatpak` if available).
- **Section B — Curated System Config Files (`/etc`):**
  - Check existence, file size, last modified timestamp, and read permission (`os.access(path, os.R_OK)`) for common system configs (only listing files that exist on the host):
    - Core & Network: `/etc/fstab`, `/etc/hosts`, `/etc/resolv.conf`, `/etc/nsswitch.conf`, `/etc/hostname`, `/etc/os-release`
    - Distro / Boot: `/etc/pacman.conf`, `/etc/mkinitcpio.conf`, `/etc/apt/sources.list`, `/etc/dnf/dnf.conf`, `/etc/default/grub`
    - Services: `/etc/ssh/sshd_config`, `/etc/systemd/journald.conf`, `/etc/systemd/logind.conf`
- **Section C — Curated User Configs (`~/.config` & Dotfiles):**
  - Check existence, size, and mtime for common user configuration files (never listing private SSH/GPG keys):
    - Homebase & Shell: `~/.config/homebase/config.toml`, `~/.zshrc`, `~/.bashrc`, `~/.config/fish/config.fish`, `~/.gitconfig`, `~/.ssh/config`
    - WM / Compositor / Bar / Terminal: `~/.config/niri/config.kdl`, `~/.config/hypr/hyprland.conf`, `~/.config/sway/config`, `~/.config/waybar/config`, `~/.config/waybar/config.jsonc`, `~/.config/kitty/kitty.conf`, `~/.config/alacritty/alacritty.toml`, `~/.config/zellij/config.kdl`
    - Editors: `~/.config/nvim/init.lua`, `~/.config/helix/config.toml`, `~/.config/zed/settings.json`
  - Append any user-specified paths from `config.sysconfig.extra_paths` (supporting `~` expansion).

### 2.2 Config & Models (`config.py` & `models.py`)

- **Config (`[sysconfig]`):**
  - `extra_paths: list[str] = []` (e.g. `["/etc/sysctl.d/99-custom.conf", "~/.tmux.conf"]`)
  - `max_preview_bytes: int = 65536`
- **Models (`models.py`):**
  - `SystemParamEntry(key: str, value: str, source: str)`
  - `ConfigFileEntry(name: str, path: str, scope: Literal["system", "user"], size_bytes: int | None, modified: str, readable: bool)`
  - `SysConfigSnapshot(params: list[SystemParamEntry], system_files: list[ConfigFileEntry], user_files: list[ConfigFileEntry])`

### 2.3 UI View (`ui/views/sysconfig.py`)

- Render three clean blocks: **Active System Parameters**, **System Configurations (`/etc`)**, and **User Configurations (`~/.config`)**.
- **Keybindings & Actions:**
  - `Enter`: Open the selected file in the existing scrollable read-only viewer modal (showing a clean permission notice if unreadable, and applying `mask_sensitive` patterns to secret-looking lines).
  - `o` or `F10 -> Edit in $EDITOR`: Suspend the `urwid` screen cleanly and open the file in `$EDITOR` (falling back to `nano` / `vi`); auto-reload on return.
  - `F10 -> Open Containing Folder`: Launch the configured file manager on `Path(file.path).parent`.
  - `c`: Copy the full file path (or parameter value) to the clipboard.
  - `/`: Filter entries in real time.

---

## 3. Application Quick-Preferences Modal (`,`)

- **Config (`config.py`):**
  - Add a comment-preserving TOML key-value updater `update_config_values(config_path: Path, updates: dict[tuple[str, str], Any]) -> tuple[bool, str]` that updates scalar keys in place while keeping comments and custom tables intact.
- **UI (`ui/modals.py` & `ui/app.py`):**
  - Bind `,` (comma) globally (and expose in `F10` menu) to open the **Preferences** modal for toggling common `homebase` settings without manually editing `config.toml`:
    - `compute.unit_system` (`binary` / `decimal`)
    - `compute.temp_unit` (`celsius` / `fahrenheit`)
    - `general.confirm_actions` (`true` / `false`)
    - `environment.mask_sensitive` (`true` / `false`)
    - `devices.hide_disconnected_bluetooth` (`true` / `false`)
    - `services.show_running` (`true` / `false`)
    - `network.hide_loopback` (`true` / `false`)
    - `network.hide_virtual` (`true` / `false`)
    - `ui.mouse_support` (`true` / `false`)
  - Toggling an option (`Space` / `Enter`) immediately saves it to `config.toml`, updates the in-memory config signature, and refreshes the active view.

---

## 4. Additional View & CLI Enhancements

### 4.1 Top Processes Snapshot (`2 Compute`)
- **Core (`core/compute.py`):** Read `/proc/[pid]/stat` and `/proc/[pid]/status` (pure Python, no external process spawning) to collect the **Top 5 CPU** and **Top 5 Memory (RSS)** processes (`pid`, `name`, `cpu_percent`, `rss_bytes`).
- **Config (`[compute]`):** Add `show_top_processes: bool = True` and `top_processes_count: int = 5`.
- **UI (`ui/views/compute.py`):** Render a compact `Top Processes` table below Sensors, updated whenever `Compute` refreshes (manually or via its `2.0s` auto-refresh timer).

### 4.2 Scheduled Tasks — Systemd Timers & Cron (`6 Services`)
- **Core (`core/services.py`):**
  - Collect `systemd` timers via `systemctl list-timers --all --no-pager --output=json` (supporting `--user` when toggled with `U`), extracting timer unit, next run time, last run time, and triggered service.
  - Parse local user crontab (`crontab -l`) and `/etc/cron.d/*` / `/etc/crontab` entries when readable.
- **UI (`ui/views/services.py`):** Bind `T` (Shift+t) to toggle between **Units / Containers** and **Scheduled Timers & Cron**.

### 4.3 Storage I/O Scheduler & Places XDG Trash (`3 Storage` & `8 Places`)
- **Storage (`core/storage.py` & `ui/views/storage.py`):**
  - Read `/sys/block/<dev>/queue/scheduler` (extracting the bracketed active scheduler, e.g. `none`, `mq-deadline`, `bfq`) and `/sys/block/<dev>/queue/discard_max_bytes` (`TRIM: Supported / Unsupported`) for physical disks, showing them in the drive details/table.
- **Places (`core/places.py` & `ui/views/places.py`):**
  - Inspect `~/.local/share/Trash/files` (or `$XDG_DATA_HOME/Trash/files`) to show item count and total size as a built-in **Trash** entry in `Places`.
  - Provide an `Empty Trash` action in `F10` when Trash is selected (always prompting for confirmation).

### 4.4 Optional Mouse Support & Shell Completions (`[ui]` & CLI)
- **Mouse Support (`config.py` & `ui/app.py`):**
  - Add `mouse_support: bool = True` under `[ui]` and pass `handle_mouse=config.ui.mouse_support` to `urwid.MainLoop` (updating dynamically on config reload).
- **Shell Completions (`__main__.py`):**
  - Add `--completions {bash,zsh,fish}` CLI flag to print ready-to-source completion scripts for all `homebase` flags (`--category`, `--export`, `--config`, `--init-config`, `--print-config`, `--check-core`, `--version`, `--help`) and exit.

### 4.5 Footer Hints & Help Modal Synchronization (`strings.py` & `ui/modals.py`)
- Update category numbers in sidebar and help text to `1–9` (including `9 Config`).
- Add `, Prefs` to global footer hints, `T Timers` to `Services` hints, and `Enter View` / `o Edit` to `Config` (`9`) hints.
- Document all new shortcuts (`9`, `,`, `T`, `o`) in the `?` / `F1` Help modal.