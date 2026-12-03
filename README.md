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
- **8. Places** – Home, root, XDG user directories, mount directories, and custom TOML bookmarks with free-space reporting, terminal file manager launch, and subshell spawn.

## Requirements

- Python `>= 3.12`
- `urwid >= 2.6.0`
- Standard Linux CLI utilities (`lsblk`, `findmnt`, `ip`)
- Optional utilities with graceful fallback: `udisksctl`, `lspci`, `lsusb`, `smartctl`, `nvidia-smi`, `sensors`, `systemctl`, `wl-copy` / `xclip` / `xsel`, and terminal file managers (`yazi`, `lf`, `ranger`, `mc`)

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

```toml
[general]
language = "en"
refresh_interval = 3.0
default_category = 1
show_system_mounts = false
theme = "default"               # "default" | "solarized" | "monochrome"

[external_tools]
file_manager = ""               # Empty = auto-detect: yazi -> lf -> ranger -> mc -> $SHELL
shell = ""                      # Empty = $SHELL or /bin/bash

[[places]]
name = "Projects"
path = "~/projects"
```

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
