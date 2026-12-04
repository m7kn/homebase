# homebase

A lightweight, keyboard-driven terminal system dashboard (TUI) for Linux built with `urwid`.

`homebase` provides a calm, structured "This PC" style overview of your system resources, storage devices, network interfaces and shares, connected peripherals, systemd services, runtime environment, and quick-access places.

## Features

- **1. Overview** – System identity, interactive drives/partitions list, CPU/RAM/Swap/GPU resource snapshot, and active network status.
- **2. Compute** – CPU details & frequencies, memory/swap, GPU & VRAM (`nvidia-smi` / AMD DRM sysfs), and hwmon temperature/fan sensors.
- **3. Storage** – Hierarchical block device tree (`lsblk` + `findmnt` + `udisksctl` SMART), unmounted volume discovery, system/virtual mount toggle, passwordless D-Bus `udisksctl` mount / unmount / safe power-off (with interactive Polkit auth fallback), and UUID clipboard copy.
- **4. Network** – Interfaces (state, MAC, IPv4/IPv6, link speed, RX/TX, VPN detection), default gateway & DNS, and SMB/NFS/SSHFS shares (`findmnt` + `/etc/fstab`).
- **5. Devices** – Batteries, USB peripherals, and PCIe controllers/cards (`lsusb` + `lspci`).
- **6. Services** – `systemd` system state, failed units list, running services, and a scrollable `systemctl status` log viewer.
- **7. Environment** – OS/kernel identity, uptime, desktop/Wayland session, shell, editor, terminal, Python version, key system/XDG/display/developer variables, `PATH` entries with existence checks, and a masked table of all environment variables.
- **8. Places** – Home, root, XDG user directories, mount directories, and custom TOML bookmarks with free-space reporting, configurable file manager launch, and subshell spawn.

## Requirements

- **Prebuilt binary (`Linux x86_64`):** No Python installation required.
- **Running from source:** Python `>= 3.12` and `urwid >= 2.6.0`.
- **Standard Linux CLI utilities:** `lsblk`, `findmnt`, `ip`.
- **Optional utilities (graceful fallback when absent):** `udisksctl` (`udisks2`), `lspci` (`pciutils`), `lsusb` (`usbutils`), `smartctl`, `nvidia-smi`, `sensors`, `systemctl`, `wl-copy` / `xclip` / `xsel`, `xdg-open`, and terminal file managers (`yazi`, `ranger`, `lf`, `mc`, `nnn`, `vifm`).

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
| `P` | Safely power off removable drive (`udisksctl power-off`) |
| `c` | Copy primary identifier (UUID, IP, unit name, path) |
| `.` | Toggle system & virtual mounts visibility (`tmpfs`, `proc`, `sysfs`, etc.) |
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
- `--version` – print the version

### Sections

- `[general]` – `default_view`, `refresh_interval` (0 = manual only), `command_timeout`, `confirm_actions`
- `[ui]` – `sidebar_width`, `show_footer_hints`
- `[theme]` – `preset` (`dark` / `solarized` / `light`) plus optional `border`, `accent`, `ok`, `warn`, `err`, `muted`, `selected_bg`, `selected_fg` overrides
- `[compute]` – `unit_system` (`binary` GiB/MiB or `decimal` GB/MB), `temp_unit` (`celsius` / `fahrenheit`), and `cpu_*`, `ram_*`, `temp_*` warn/crit thresholds
- `[storage]` – loop/zram hiding, `excluded_fstypes`, `excluded_mountpoints`, `protected_mountpoints`, `usage_warn` / `usage_crit`, `file_manager` (empty = `xdg-open`, otherwise auto-detected terminal or graphical manager, e.g. `"yazi"` or `"thunar"`), and `file_manager_terminal` (`false` = graphical, launched silently in the background; `true` = terminal file manager such as `yazi`, `ranger`, `lf`, `mc`, `nnn`, `vifm`, run in the current terminal)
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