# homebase

A lightweight, keyboard-driven terminal system dashboard (TUI) for Linux built with `urwid`.

`homebase` provides a calm, structured "This PC" style overview of your system resources, storage devices, network interfaces and shares, connected peripherals, systemd services, runtime environment, and quick-access places.

## Features

- **1. Overview** – System identity, interactive drives/partitions list, CPU/RAM/Swap/GPU resource snapshot, and active network status.
- **2. Compute** – CPU details & frequencies, memory/swap, GPU & VRAM (`nvidia-smi` / AMD DRM sysfs), and hwmon temperature/fan sensors.
- **3. Storage** – Hierarchical block device tree (`lsblk` + `findmnt` + `smartctl`), unmounted volume discovery, passwordless D-Bus `udisksctl` mount / unmount / safe power-off, and UUID clipboard copy.
- **4. Network** – Interfaces (state, MAC, IPv4/IPv6, link speed, RX/TX, VPN detection), default gateway & DNS, and SMB/NFS/SSHFS shares (`findmnt` + `/etc/fstab`).
- **5. Devices** – Batteries, USB peripherals, and PCIe controllers/cards (`lsusb` + `lspci`).
- **6. Services** – `systemd` system state, failed units list, running services, and a scrollable `systemctl status` log viewer.
- **7. Environment** – OS/kernel identity, uptime, desktop/Wayland session, shell, editor, terminal, Python version, key system/XDG/display/developer variables, `PATH` entries with existence checks, and a masked table of all environment variables.
- **8. Places** – Home, root, XDG user directories, mount directories, and custom TOML bookmarks with free-space reporting, configurable file manager launch, and subshell spawn.

## Requirements

- Python `>= 3.12`
- `urwid >= 2.6.0`
- Standard Linux CLI utilities (`lsblk`, `findmnt`, `ip`)
- Optional utilities with graceful fallback: `udisksctl`, `lspci`, `lsusb`, `smartctl`, `nvidia-smi`, `sensors`, `systemctl`, `wl-copy` / `xclip` / `xsel`, and terminal file managers (`yazi`, `ranger`, `lf`, `mc`, `nnn`)

## Installation & Running

```bash
pip install -e .
homebase
```

Or run directly from source:

```bash
PYTHONPATH=src python3 -m homebase
```

### CLI Options

- `--version` – Show version and exit
- `--config PATH` – Load a custom TOML configuration file
- `--init-config` – Create `config.toml` from the default template (`--force` to overwrite)
- `--print-config` – Print the default TOML template to stdout and exit
- `--category {1..8}` – Start directly on category `1–8`
- `--check-core` – Run all core collectors and print a system summary

## Keyboard Shortcuts

| Key | Action |
| :--- | :--- |
| `1` – `8` | Jump directly to category |
| `Up` / `Down` or `j` / `k` | Navigate sidebar or items |
| `Tab` / `Right` / `l` | Focus main content panel |
| `Shift+Tab` / `Left` / `h` | Return focus to sidebar |
| `Enter` / `o` | Open in file manager (or view unit logs in Services) |
| `s` | Open interactive subshell in selected path |
| `m` / `u` | Mount / Unmount selected partition or share |
| `P` | Safely power off drive (`udisksctl power-off`) |
| `c` | Copy primary identifier (UUID, IP, unit name, path) |
| `.` | Toggle system mounts visibility (`/boot`, `tmpfs`, `loop`) |
| `r` / `F5` | Force refresh active view |
| `F10` / `Space` / `:` | Open context-sensitive Actions menu |
| `?` / `F1` | Open Help & tool diagnostics |
| `Esc` | Close modal or return focus to sidebar |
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
- `--version` – print the version (falls back to `0.1.0` in one-file builds)

### Sections

- `[general]` – `default_view`, `refresh_interval` (0 = manual only), `command_timeout`, `confirm_actions`
- `[ui]` – `sidebar_width`, `show_footer_hints`
- `[theme]` – `preset` (`dark` / `solarized` / `light`) plus optional `border`, `accent`, `ok`, `warn`, `err`, `muted`, `selected_bg`, `selected_fg` overrides
- `[compute]` – `unit_system` (`binary` GiB/MiB or `decimal` GB/MB), `temp_unit` (`celsius` / `fahrenheit`), and `cpu_*`, `ram_*`, `temp_*` warn/crit thresholds
- `[storage]` – loop/zram hiding, `excluded_fstypes`, `excluded_mountpoints`, `protected_mountpoints`, `usage_warn` / `usage_crit`, `file_manager` (empty = `xdg-open`, otherwise auto-detected terminal or graphical manager, e.g. `"thunar"`), and `file_manager_terminal` (`false` = graphical, launched silently in the background; `true` = terminal file manager such as `yazi`, `ranger`, `lf`, `mc`, `nnn`, `vifm`, run in the current terminal)
- `[network]` – `hide_loopback`, `hide_virtual` (`veth*`, `docker*`, `virbr*`, `br-*`)
- `[services]` – `show_running`, `pinned_units`, `ignored_failed_units`
- `[environment]` – `extra_key_variables`, `mask_sensitive`, `sensitive_patterns`, `unmasked_whitelist`
- `[places]` – `show_defaults`, `hide_missing`, and `[[places.custom]]` bookmarks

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
```

On first start `homebase` writes this template automatically (with the detected
file manager filled in). You can also generate the full commented template with
`homebase --print-config` or create a starter file with `homebase --init-config`.

## Building a Standalone Binary with Nuitka

All eight views are explicitly imported in `src/homebase/ui/views/__init__.py` (no dynamic `importlib` loading), making `homebase` ready for Nuitka `--onefile` compilation:

```bash
PYTHONPATH=src python3 -m nuitka \
  --onefile \
  --standalone \
  --follow-imports \
  --include-package=homebase \
  --enable-plugin=anti-bloat \
  --output-filename=homebase \
  src/homebase/__main__.py
```
