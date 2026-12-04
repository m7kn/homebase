# Feature Implementation Specification (`v0.3.0`)

## Architectural Rules & Constraints

All new features **MUST** follow the existing `homebase` architecture:

1. **Zero New Python Dependencies:** Only use Python `>= 3.12` standard library modules (`subprocess`, `pathlib`, `re`, `json`, `os`, `socket`, etc.) and `urwid`.

2. **Strict Layer Separation:**

   * `src/homebase/core/`: Data collection, parsing, `/proc` & `/sys` reads, and CLI/D-Bus actions. Never import `urwid` here.

   * `src/homebase/models.py`: Typed `@dataclass(slots=True)` definitions for all new entities.

   * `src/homebase/ui/`: `urwid` views, tables, keybindings, and modals.

   * `src/homebase/strings.py`: All user-facing English UI labels, column headers, hints, and error messages.

   * `src/homebase/config.py`: Typed config dataclasses, defaults, validation, and commented TOML template updates.

3. **Graceful Degradation:** Every external CLI tool (`bluetoothctl`, `ss`, `docker`, `podman`, `powerprofilesctl`, `wpctl`, `pactl`, `zpool`, `tailscale`, `wg`) must be checked via `shutil.which()` with safe fallbacks when missing or inactive.

4. **Nuitka Compatibility:** Avoid dynamic `importlib` module discovery; keep all imports static and explicit.

## 1. Overview (`1 Overview`)

### 1.1 Reboot Required Detection

* **Core (`core/system.py`):**

  * Check if `/run/reboot-required` or `/var/run/reboot-required` exists.

  * On rolling-release distros (e.g., Arch Linux), compare `os.uname().release` against installed kernel directories under `/usr/lib/modules/` (flag a mismatch if `/usr/lib/modules/<running-kernel>` does not exist while newer module directories exist).

* **Model (`models.py`):** Add `reboot_required: bool = False` and `reboot_reason: str | None = None` to `SystemOverview`.

* **UI (`ui/views/overview.py`):** Display a subtle warning badge/row in the System section when `reboot_required` is `True`.

## 2. Compute (`2 Compute`)

### 2.1 CPU Governor & Power Profiles

* **Core (`core/compute.py`):**

  * Read `/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor` (and `scaling_available_governors` if present).

  * If `powerprofilesctl` is available, query active profile (`powerprofilesctl get`) and available profiles (`powerprofilesctl list`).

  * Provide action `set_power_profile(profile: str) -> tuple[bool, str]` using `powerprofilesctl set <profile>`.

* **Model (`models.py`):** Extend `CpuInfo` or `ComputeSnapshot` with `governor: str | None`, `power_profile: str | None`, `available_profiles: list[str]`.

* **UI (`ui/views/compute.py`):**

  * Display active `Power Profile` and `CPU Governor` in the CPU / Power section.

  * Expose profile switching in the `F10` / `Space` context menu when `available_profiles` is non-empty.

## 3. Storage (`3 Storage`)

### 3.1 Btrfs Subvolumes & ZFS Pool Health

* **Core (`core/storage.py`):**

  * Parse `subvol=...` (and `compress=...`) from mount options for `btrfs` mounts.

  * If `zpool` is installed, run `zpool status -x` to detect ZFS pool health (`all pools are healthy` vs degraded/faulted warnings).

* **Model (`models.py`):** Add `btrfs_subvolume: str | None = None` to `MountPoint` / `PartitionInfo`, and `zfs_status: str | None = None` to `StorageSnapshot`.

* **UI (`ui/views/storage.py`):** Show Btrfs subvolume info in partition details/notes and display a ZFS status banner if ZFS pools exist.

## 4. Network (`4 Network`)

### 4.1 Listening Ports Table

* **Core (`core/network.py`):**

  * Collect listening TCP and UDP sockets via `ss -tulnpH` (fallback to `/proc/net/tcp`, `/proc/net/tcp6`, `/proc/net/udp`, `/proc/net/udp6` when `ss` is unavailable).

  * Extract protocol (`TCP`/`UDP`), local bind address (`127.0.0.1`, `0.0.0.0`, `::`), port number, process name, and PID.

* **Model (`models.py`):**

  ```python
  @dataclass(slots=True)
  class ListeningPort:
      protocol: str
      bind_address: str
      port: int
      process: str
      pid: int | None
  ```

* **Config (`[network]`):** Add `show_listening_ports: bool = True` and `hide_localhost_ports: bool = False`.

* **UI (`ui/views/network.py`):** Render a `Listening Ports` table below Shares; allow copying `bind_address:port` with `c`.

### 4.2 On-Demand Connectivity Diagnostics (`n`)

* **Core (`core/network.py`):**

  * Implement `run_connectivity_check(timeout: float) -> ConnectivityReport` triggered only on demand (never blocking initial view render):

    1. Ping or TCP probe default gateway.

    2. Resolve a test domain via `socket.getaddrinfo`.

    3. Query public IPv4/IPv6 (optional/configurable).

* **UI (`ui/views/network.py`):** Bind `n` (and `F10` menu entry) to run diagnostics with footer progress feedback, displaying results in a modal or status card.

### 4.3 WireGuard / Tailscale Peer Status

* **Core (`core/network.py`):**

  * If `tailscale` is available, parse `tailscale status --json` for backend state, self IP, active exit node, and connected peer count.

  * If `wg` is available and permitted, read interface/peer summary.

* **UI (`ui/views/network.py`):** Display a compact VPN status block when WireGuard or Tailscale interfaces are active.

## 5. Devices (`5 Devices`)

### 5.1 Bluetooth Controller & Devices (`bluetoothctl` + `/sys`)

* **Core (`core/devices.py`):**

  * Detect adapters in `/sys/class/bluetooth/hci*` and check `/sys/class/rfkill/rfkill*/` (`type == "bluetooth"`) for `soft` and `hard` blocks.

  * Parse `bluetoothctl show` for controller `interface`, `address`, `alias`, and `powered`.

  * Parse `bluetoothctl devices` and `bluetoothctl info <MAC>` for `connected`, `paired`, `trusted`, `icon` (mapped to `Audio`, `Mouse`, `Keyboard`, `Phone`, `Controller`, `Device`), `rssi`, and `Battery Percentage`.

  * Fallback battery reader: check `/sys/class/power_supply/hid-<mac>-battery/capacity` if BlueZ does not report battery percentage.

  * Actions: `bluetooth_toggle_device(mac, connect: bool)`, `bluetooth_set_power(powered: bool)`, `bluetooth_remove_device(mac)`.

* **Models (`models.py`):**

  ```python
  @dataclass(slots=True)
  class BluetoothController:
      interface: str
      address: str
      alias: str
      powered: bool
      soft_blocked: bool = False
      hard_blocked: bool = False

  @dataclass(slots=True)
  class BluetoothDevice:
      mac: str
      name: str
      category: str
      connected: bool
      paired: bool
      trusted: bool
      battery_percent: int | None = None
      rssi: int | None = None
  ```

* **Config (`[devices]`):** Add `[devices]` section with `hide_disconnected_bluetooth: bool = False`.

* **UI (`ui/views/devices.py`):**

  * Render `Bluetooth` table (`Device` | `Type` | `MAC` | `Battery` | `Status`) with controller state in the section header.

  * Keybindings on Bluetooth rows: `Enter` / `o` to connect/disconnect (update footer status and redraw screen before blocking `bluetoothctl connect`), `c` to copy MAC address, `F10` menu for `Connect`/`Disconnect`, `Turn Bluetooth On/Off`, and `Remove Device` (respecting `confirm_actions`).

### 5.2 Default Audio Output & Volume

* **Core (`core/devices.py`):**

  * Query default sink name, volume percentage, and mute state via `wpctl get-volume @DEFAULT_AUDIO_SINK@` / `wpctl inspect @DEFAULT_AUDIO_SINK@` (fallback to `pactl`).

* **UI (`ui/views/devices.py`):** Display active audio output device and volume level in the Devices summary.

## 6. Services (`6 Services`)

### 6.1 Systemd User Units Toggle (`U`)

* **Core (`core/services.py`):**

  * Support `scope: Literal["system", "user"] = "system"` in `collect_services(scope)` and `get_unit_status(unit, scope)` by passing `--user` to `systemctl` when `scope == "user"`.

* **UI (`ui/views/services.py`):**

  * Bind `U` (Shift+u) to toggle between `System Units` and `User Units`, updating the header indicator and reloading the list.

### 6.2 Container Runtime Overview (Docker / Podman)

* **Core (`core/services.py` or `core/containers.py`):**

  * Check `docker` or `podman` via `shutil.which()`.

  * Run `<runtime> ps -a --format json` to list containers (`id`, `name`, `image`, `state`, `status`, `ports`).

  * Support `get_container_logs(name, tail=100)` and `container_action(name, action: Literal["start", "stop", "restart"])`.

* **UI (`ui/views/services.py`):**

  * Render a `Containers` table when a container runtime is detected.

  * `Enter` / `o` opens the existing scrollable log viewer modal with container logs; `F10` offers `Start`, `Stop`, and `Restart`.

## 8. Places (`8 Places`)

### 8.1 On-Demand Directory Size (`d`) & Rootless `.iso` Mount

* **Core (`core/places.py`):**

  * Implement `calculate_dir_size(path: Path) -> int` using `os.scandir` recursion (skipping cross-device mountpoints) triggered on demand.

  * Support rootless `.iso` mounting via `udisksctl loop-setup -f <path> --no-user-interaction` (with Polkit fallback).

* **UI (`ui/views/places.py`):**

  * Bind `d` to compute and display the size of the currently selected place in the table/footer.

  * Expose `.iso` mount option in `F10` context menu when a path points to an `.iso` file.

## Global UX & CLI Enhancements

### G.1 Instant Live-Preview Theme Picker Modal (`t`)

* **Config (`config.py`):**

  * Provide a helper `save_theme_preset(config_path: Path, preset: str) -> tuple[bool, str]` that updates the `preset = "..."` line in `[theme]` inside the user's `config.toml` (preserving comments and other settings, or creating the file if missing).

* **UI (`ui/theme.py` & `ui/app.py`):**

  * Bind `t` globally (and expose in `F10` Actions menu) to open a centered **Theme Picker** modal listing all available theme presets (`dark`, `solarized`, `light`, plus any additional presets defined in `ui/theme.py`).

  * **Instant Live Apply on Navigation:** Do **not** require `Enter` to preview or apply a theme. As soon as the user moves the selection cursor (`Up` / `Down` / `j` / `k`) in the theme list, immediately register the newly highlighted palette on `loop.screen` (`loop.screen.register_palette(...)`) and re-render the entire TUI so the background application and modal reflect the theme in real time.

  * **Confirm / Persist vs. Revert:**

    * Pressing `Enter` or `Esc` closes the modal keeping the currently highlighted theme active, and persists `preset = "<selected>"` to `config.toml` (showing a brief confirmation or warning in the footer if saving fails).

    * Optional: pressing `Ctrl+Z` or selecting a `Revert` action restores the original theme that was active before opening the modal.

### G.2 Incremental List Filtering (`/`)

* **UI (`ui/widgets.py` & `ui/app.py`):**

  * Add a reusable filter bar widget triggered by `/` in list-heavy views (`Services`, `Environment`, `Devices`, `Network` ports).

  * Filter displayed rows case-insensitively as the user types; `Esc` clears the filter and restores focus, `Enter` locks the filter and moves focus back to the filtered list.

  * Support `g` (jump to top) and `G` (jump to bottom) in list navigation.

### G.3 Diagnostic Report Export (`--export` & `e`)

* **Core (`core/export.py`):**

  * Serialize collected snapshots across all 8 views into `json` or `markdown` format.

  * Strictly honor `config.environment.mask_sensitive` so masked secrets are never leaked in exported reports.

* **CLI (`__main__.py`) & UI (`ui/app.py`):**

  * Add `--export {json,md}` CLI flag to print the full report to stdout and exit.

  * Bind `e` in the TUI (or via `F10` Actions menu) to copy the Markdown report to the clipboard or save it to `~/homebase-report.md`.

### G.4 Footer Shortcut Hints & Help Modal Synchronization

* **Strings & UI (`strings.py`, `ui/app.py`, and individual views):**

  * Update the global and per-view footer hint strings (`show_footer_hints = true`) so that newly added keybindings are clearly surfaced to the user rather than remaining hidden:

    * **Global / List views:** Include `/` (`Filter`), `t` (`Theme`), `e` (`Export`), and `?` (`Help`).

    * **Network (`4`):** Include `n` (`Net Test`) and `/` (`Filter`).

    * **Devices (`5`):** Include `Enter`/`o` (`Connect/Disconnect`) and `/` (`Filter`).

    * **Services (`6`):** Include `U` (`System/User`) and `/` (`Filter`).

    * **Environment (`7`):** Include `/` (`Filter`).

    * **Places (`8`):** Include `d` (`Dir Size`).

  * Ensure the `?` / `F1` Help modal also documents all new `v0.3.0` keybindings (`/`, `g`/`G`, `t`, `e`, `n`, `U`, `d`).