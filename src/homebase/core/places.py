"""Quick access places, XDG directories, bookmarks, and free-space collector."""

import getpass
import os
from pathlib import Path

from homebase.config import PlacesConfig
from homebase.core.runner import check_tool, run_command
from homebase.models import PlaceItem

_XDG_KEYS = (
    ("Desktop", "XDG_DESKTOP_DIR", "DESKTOP"),
    ("Documents", "XDG_DOCUMENTS_DIR", "DOCUMENTS"),
    ("Downloads", "XDG_DOWNLOAD_DIR", "DOWNLOAD"),
    ("Pictures", "XDG_PICTURES_DIR", "PICTURES"),
)


def _parse_user_dirs() -> dict[str, str]:
    user_dirs_file = Path.home() / ".config" / "user-dirs.dirs"
    mapping: dict[str, str] = {}
    if not user_dirs_file.is_file():
        return mapping

    home_str = str(Path.home())
    try:
        for line in user_dirs_file.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, val = stripped.split("=", 1)
            key = key.strip()
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
                val = val[1:-1]
            val = val.replace("$HOME", home_str)
            if val:
                mapping[key] = os.path.expanduser(val)
    except OSError:
        pass
    return mapping


def _resolve_xdg_dir(user_dirs: dict[str, str], xdg_key: str, cli_name: str) -> str | None:
    if xdg_key in user_dirs:
        return user_dirs[xdg_key]
    if check_tool("xdg-user-dir"):
        res = run_command(["xdg-user-dir", cli_name])
        if res.ok and res.stdout.strip():
            return res.stdout.strip()
    return None


def _stat_place(name: str, raw_path: str) -> PlaceItem:
    expanded = os.path.abspath(os.path.expanduser(raw_path))
    exists = os.path.isdir(expanded)
    avail_bytes: int | None = None
    total_bytes: int | None = None
    if exists:
        try:
            st = os.statvfs(expanded)
            avail_bytes = st.f_bavail * st.f_frsize
            total_bytes = st.f_blocks * st.f_frsize
        except OSError:
            pass
    return PlaceItem(
        name=name,
        path=expanded,
        exists=exists,
        avail_bytes=avail_bytes,
        total_bytes=total_bytes,
    )


def get_places(config: PlacesConfig | None = None) -> tuple[PlaceItem, ...]:
    """Build quick-access places from defaults, XDG directories, and TOML bookmarks."""
    filters = config if config is not None else PlacesConfig()
    home_dir = str(Path.home())
    user = os.environ.get("USER") or ""
    if not user:
        try:
            user = getpass.getuser()
        except Exception:
            user = ""

    candidates: list[tuple[str, str]] = []
    if filters.show_defaults:
        candidates.extend([
            ("Home", home_dir),
            ("Root", "/"),
        ])

        user_dirs = _parse_user_dirs()
        for label, xdg_key, cli_name in _XDG_KEYS:
            resolved = _resolve_xdg_dir(user_dirs, xdg_key, cli_name)
            if resolved:
                candidates.append((label, resolved))

        candidates.extend([
            ("Mounts (/mnt)", "/mnt"),
            ("Media (/media)", "/media"),
        ])
        if user:
            candidates.append((f"User Media (/run/media/{user})", f"/run/media/{user}"))
        candidates.extend([
            ("System Config (/etc)", "/etc"),
            ("User Config (~/.config)", str(Path.home() / ".config")),
        ])

    for custom in filters.custom:
        candidates.append((custom.name, custom.path))

    seen_paths: set[str] = set()
    items: list[PlaceItem] = []
    for name, raw_path in candidates:
        item = _stat_place(name, raw_path)
        if item.path in seen_paths:
            continue
        seen_paths.add(item.path)
        if filters.hide_missing and not item.exists:
            continue
        items.append(item)

    return tuple(items)
