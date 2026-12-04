# homebase

A lightweight, keyboard-driven terminal system dashboard (TUI) for Linux built with `urwid`.

`homebase` provides a calm, structured "This PC" style overview of your system resources, storage devices, network interfaces and shares, connected peripherals, systemd services, runtime environment, and quick-access places.

## Features

- **1. Overview** – System identity with reboot-required detection, interactive drives/partitions list, CPU/RAM/Swap/GPU resource snapshot, and active network status.
- **2. Compute** – CPU details & frequencies, governor, `power-profiles-daemon` active/available profiles with on-demand switching, memory/swap, GPU & VRAM (`nvidia-smi` / AMD DRM sysfs), and hwmon temperature/fan sensors.
- **3. Storage** – Hierarchical block device tree (`lsblk` + `findmnt` + `udisksctl` SMART), Btrfs subvolume/compression notes, ZFS pool health (`zpool status -x`), unmounted volume discovery, system/virtual mount toggle, passwordless D-Bus `udisksctl` mount / unmount / safe power-off (with interactive Polkit auth fallback), and UUID clipboard copy.
- **4. Network** – Interfaces (state, MAC, IPv4/IPv6, link speed, RX/TX, VPN detection), default gateway & DNS, SMB/NFS/SSHFS shares (`findmnt` + `/etc/fstab`), a listening TCP/UDP ports table (`ss` with `/proc/net/*` fallback), on-demand connectivity diagnostics (`n`), and WireGuard/Tailscale peer status.
- **5. Devices** – Batteries, USB peripherals, PCIe controllers/cards (`lsusb` + `lspci`), Bluetooth controllers/devices with connect/disconnect/power/remove actions, and the default audio output/volume (`wpctl` with `pactl` fallback).
- **6. Services** – `systemd` system and user unit views (`U` to toggle), failed units list, running services, a scrollable `systemctl status` log viewer, and Docker/Podman container overview with logs and start/stop/restart actions.
- **7. Environment** – OS/kernel identity, uptime, desktop/Wayland session, shell, editor, terminal, Python version, key system/XDG/display/developer variables, `PATH` entries with existence checks, and a masked table of all environment variables.
- **8. Places** – Home, root, XDG user directories, mount directories, and custom TOML bookmarks with free-space reporting, on-demand background directory sizing (`d`), rootless `.iso` loop mounting, configurable file manager launch, and subshell spawn.
- **9. Config** – Active system parameters plus curated system and user configuration files, with read-only previews and `$EDITOR` launch.
- **10. Settings** – Browse and edit every `config.toml` option in place: booleans, enums, colors, numbers, strings, lists, custom bookmarks, refresh intervals, and theme presets. Changes persist immediately and apply live.
- **Global** – Incremental `/` filtering, `g`/`G` list jumps, a live-preview theme picker (`t`), `,` / `F2` to open Settings, and diagnostic report export (`e` or `--export json|md`) with sensitive-value masking.

## Requirements

- **Prebuilt binary (`Linux x86_64`):** No Python installation required.
- **Running from source:** Python `>= 3.12` and `urwid >= 2.6.0`.
- **Standard Linux CLI utilities:** `lsblk`, `findmnt`, `ip`.
- **Optional utilities (graceful fallback when absent):** `udisksctl` (`udisks2`), `lspci` (`pciutils`), `lsusb` (`usbutils`), `smartctl`, `nvidia-smi`, `sensors`, `systemctl`, `bluetoothctl`, `rfkill` sysfs, `powerprofilesctl`, `wpctl` / `pactl`, `zpool`, `ss`, `tailscale`, `wg`, `docker` / `podman`, `wl-copy` / `xclip` / `xsel`, `xdg-open`, and terminal file managers (`yazi`, `ranger`, `lf`, `mc`, `nnn`, `vifm`).

## Installation & Running

### Quick Install (Prebuilt Linux `x86_64` Binary)

Download and install the latest release binary to `~/.local/bin/homebase` (with SHA-256 verification) using `install.sh`:

```bash
curl -fsSL https://raw.githubusercontent.com/m7kn/homebase/main/install.sh | bash
```

Install a specific version or install system-wide to `/usr/local/bin`:

```bash
curl -fsSL https://raw.githubusercontent.com/m7kn/homebase/main/install.sh | bash -s -- --version v0.2.0 --system
```

To uninstall:

```bash
curl -fsSL https://raw.githubusercontent.com/m7kn/homebase/main/install.sh | bash -s -- --uninstall
```

*(You can also download `homebase-linux-x86_64` and `homebase-linux-x86_64.sha256` directly from the [GitHub Releases](https://github.com/<OWNER>/homebase/releases) page and install manually with `install -Dm755 homebase-linux-x86_64 ~/.local/bin/homebase`.)*

### Install from Source

```bash
pip install -e .
homebase
```

Or using `uv`:

```bash
uv run homebase
```

Or run directly without installing:

```bash
PYTHONPATH=src python3 -m homebase
```

### CLI Options

- `--version` – Show version and exit
- `--config PATH` – Load a custom TOML configuration file
- `--init-config` – Create `config.toml` from the default template (`--force` to overwrite)
- `--print-config` – Print the default TOML template to stdout and exit
- `--category {1..10}` – Start directly on category `1–10`
- `--check-core` – Run all core collectors and print a system summary
- `--export {json,md}` – Print a full diagnostic report to stdout and exit

## Keyboard Shortcuts

| Key | Action |
| :--- | :--- |
| `1` – `9`, `0` | Jump directly to category (`9` = Config, `0` = Settings) |
| `,` / `F2` | Open Category 10 (Settings) |
| `Up` / `Down` or `j` / `k` | Navigate sidebar or items |
| `g` / `G` | Jump to top / bottom of the active list |
| `/` | Incremental list filter (`Esc` clears, `Enter` locks and returns to the list) |
| `Tab` / `Right` / `l` | Focus main content panel |
| `Shift+Tab` / `Left` / `h` | Return focus to sidebar |
| `Enter` / `o` | Open in file manager, connect/disconnect Bluetooth, or view unit/container logs |
| `s` | Open interactive subshell in selected path |
| `m` / `u` | Mount / Unmount selected partition or share |
| `P` | Safely power off removable drive (`udisksctl power-off`) |
| `c` | Copy primary identifier (UUID, IP, MAC, unit, path, value) |
| `d` | Calculate the selected place's directory size in the background |
| `t` | Open the live-preview theme picker |
| `n` | Run on-demand network connectivity diagnostics (Network) |
| `U` | Toggle system / user `systemd` units (Services) |
| `e` | Export a diagnostic Markdown report to `~/homebase-report.md` |
| `.` | Toggle system & virtual mounts visibility (`tmpfs`, `proc`, `sysfs`, etc.) |
| `r` / `F5` | Force refresh active view |
| `F10` / `Space` / `:` | Open context-sensitive Actions menu |
| `?` / `F1` | Open Help & tool diagnostics |
| `Esc` | Close modal, clear an active filter, or return focus to sidebar |
| `q` / `Ctrl+C` | Quit |

## Configuration (`~/.config/homebase/config.toml`)

Configuration is optional and fully typed. On the first start, if the resolved
config file does not exist yet, `homebase` automatically writes a commented
default `config.toml` and loads it. If that file cannot be created (for example
due to permissions), `homebase` still starts with the detected defaults and
shows a short warning in the footer. If an existing file is unreadable or
malformed, `homebase` starts with safe defaults and shows a short warning.
Partial files are supported: any omitted key keeps its default.

The generated `[storage]` section is populated with an automatically detected
file manager: terminal file managers (`yazi`, `ranger`, `lf`, `nnn`, `mc`,
`vifm`) are preferred, then graphical ones (`strata`, `dolphin`, `thunar`,
`nautilus`, `nemo`, `pcmanfm-qt`, `pcmanfm`, `caja`, `krusader`). When none is
found, `file_manager` stays empty and `xdg-open` is used.

### Config path resolution

1. `--config PATH`
2. `HOMEBASE_CONFIG` environment variable
3. `$XDG_CONFIG_HOME/homebase/config.toml`
4. `~/.config/homebase/config.toml`

### CLI helpers

- First start – automatically writes the default template to the resolved config path if it does not exist
- `--init-config` – write the commented default template (refuses to overwrite unless `--force` is passed)
- `--print-config` – print the default template to stdout and exit
- `--config PATH` – load a specific config file
- `--version` – print the version

### Sections

- `[general]` – `default_view` (all 10 category names), global `refresh_interval` override (0 = use per-category values), `command_timeout`, `confirm_actions`
- `[ui]` – `sidebar_width`, `show_footer_hints`, `mouse_support`
- `[refresh]` – per-category intervals for `overview`, `compute`, `storage`, `network`, `devices`, `services`, `environment`, `places`, `sysconfig` (category 9 Config), and `settings` (category 10 Settings); `0` = manual only
- `[theme]` – `preset` (`dark` / `solarized` / `light` / `catppuccin` / `tokyo-night` / `nord` / `gruvbox` / `dracula`) plus optional `border`, `accent`, `ok`, `warn`, `err`, `muted`, `selected_bg`, `selected_fg` overrides
- `[compute]` – `unit_system` (`binary` GiB/MiB or `decimal` GB/MB), `temp_unit` (`celsius` / `fahrenheit`), and `cpu_*`, `ram_*`, `temp_*` warn/crit thresholds
- `[storage]` – loop/zram hiding, `excluded_fstypes`, `excluded_mountpoints`, `protected_mountpoints`, `usage_warn` / `usage_crit`, `file_manager` (empty = `xdg-open`, otherwise auto-detected terminal or graphical manager, e.g. `"yazi"` or `"thunar"`), and `file_manager_terminal` (`false` = graphical, launched silently in the background; `true` = terminal file manager such as `yazi`, `ranger`, `lf`, `mc`, `nnn`, `vifm`, run in the current terminal)
- `[network]` – `hide_loopback`, `hide_virtual` (`veth*`, `docker*`, `virbr*`, `br-*`), `show_listening_ports`, `hide_localhost_ports`, `check_public_ip`, `connectivity_domain`
- `[devices]` – `hide_disconnected_bluetooth`
- `[services]` – `show_running`, `pinned_units`, `ignored_failed_units`
- `[environment]` – `extra_key_variables`, `mask_sensitive`, `sensitive_patterns`, `unmasked_whitelist`
- `[places]` – `show_defaults`, `hide_missing`, and `[[places.custom]]` bookmarks
- `[sysconfig]` – `extra_paths` and `max_preview_bytes` for the Config view

### Example

```toml
[general]
default_view = "overview"
refresh_interval = 0.0
command_timeout = 2.0
confirm_actions = false

[ui]
sidebar_width = 22
show_footer_hints = true
mouse_support = true

[refresh]
overview = 3.0
compute = 2.0
storage = 10.0
network = 5.0
devices = 5.0
services = 5.0
environment = 0.0
places = 10.0
sysconfig = 0.0      # Category 9 Config
settings = 0.0       # Category 10 Settings
pause_refresh_when_unfocused_or_modal = true

[theme]
preset = "dark"
# accent = "light cyan"
# selected_bg = "light gray"
# selected_fg = "black"

[compute]
unit_system = "binary"      # "binary" (GiB) | "decimal" (GB)
temp_unit = "celsius"       # "celsius" | "fahrenheit"
cpu_warn = 70.0
cpu_crit = 90.0
ram_warn = 75.0
ram_crit = 90.0
temp_warn = 70.0
temp_crit = 85.0

[storage]
hide_loop_devices = true
hide_zram = false
excluded_fstypes = ["squashfs"]
excluded_mountpoints = []
protected_mountpoints = ["/", "/boot", "/efi", "/home"]
usage_warn = 75.0
usage_crit = 90.0
file_manager = ""           # empty = xdg-open, or e.g. "thunar" / "dolphin" / "strata"
file_manager_terminal = false  # false = graphical (background), true = yazi / ranger / lf / mc / nnn

[network]
hide_loopback = false
hide_virtual = false
show_listening_ports = true
hide_localhost_ports = false
check_public_ip = false
connectivity_domain = "example.com"

[devices]
hide_disconnected_bluetooth = false

[services]
show_running = true
pinned_units = []
ignored_failed_units = []

[environment]
extra_key_variables = []
mask_sensitive = true
sensitive_patterns = ["KEY", "SECRET", "TOKEN", "PASSWORD", "PASS", "AUTH", "CREDENTIAL"]
unmasked_whitelist = ["SSH_AUTH_SOCK", "DBUS_SESSION_BUS_ADDRESS", "GPG_TTY"]

[places]
show_defaults = true
hide_missing = false

# [[places.custom]]
# name = "Projects"
# path = "~/projects"

[sysconfig]
extra_paths = []
max_preview_bytes = 65536
```

On first start `homebase` writes this template automatically (with the detected
file manager filled in). You can also generate the full commented template with
`homebase --print-config` or create a starter file with `homebase --init-config`.

## Building a Standalone Binary with Nuitka

Build a single self-contained Linux `x86_64` binary (including `urwid` submodules and package metadata):

```bash
PYTHONPATH=src uv run python -m nuitka \
  --mode=onefile \
  --include-package=homebase \
  --include-package=urwid \
  --include-distribution-metadata=homebase \
  --remove-output \
  --output-filename=homebase-linux-x86_64 \
  src/homebase/__main__.py
```

Install the locally built binary with `./install.sh --local` (or `install -Dm755 homebase-linux-x86_64 ~/.local/bin/homebase`).