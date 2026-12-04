"""Quick access places, XDG directories, bookmarks, and free-space collector."""

import getpass
import os
from pathlib import Path
import shutil

from homebase.config import PlacesConfig
from homebase.core.runner import check_tool, run_command
from homebase.models import ActionResult, PlaceItem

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


def calculate_dir_size(path: Path) -> int:
    """Recursively sum file sizes without crossing filesystem mountpoints."""
    try:
        root_device = path.stat().st_dev
    except OSError:
        return 0

    total = 0
    stack: list[Path] = [path]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        if entry.is_symlink():
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            stat = entry.stat(follow_symlinks=False)
                            if stat.st_dev == root_device:
                                stack.append(Path(entry.path))
                        elif entry.is_file(follow_symlinks=False):
                            total += entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        continue
        except OSError:
            continue
    return total


def mount_iso(path: Path) -> ActionResult:
    """Mount an ISO image through udisksctl loop-setup, with Polkit fallback."""
    target = path.expanduser()
    if not target.is_file():
        return ActionResult(success=False, message=f"File not found: {target}")
    if target.suffix.lower() != ".iso":
        return ActionResult(success=False, message=f"Not an ISO image: {target}")
    if not check_tool("udisksctl"):
        return ActionResult(success=False, message="Missing system tool: udisksctl")

    res = run_command(
        ["udisksctl", "loop-setup", "-f", str(target), "--no-user-interaction"]
    )
    if not res.ok and "NotAuthorized" in res.stderr:
        res = run_command(["udisksctl", "loop-setup", "-f", str(target)])
    if not res.ok:
        return ActionResult(success=False, message=res.error or f"Failed to mount {target}")

    message = res.stdout.strip() or str(target)
    return ActionResult(success=True, message=message)


def trash_files_dir() -> Path:
    """Resolve the XDG Trash ``files`` directory."""
    data_home = os.environ.get("XDG_DATA_HOME", "").strip()
    base = Path(data_home).expanduser() if data_home else Path.home() / ".local" / "share"
    return base / "Trash" / "files"


def get_trash_info() -> tuple[int, int]:
    """Return ``(item_count, total_bytes)`` for the XDG Trash."""
    files_dir = trash_files_dir()
    if not files_dir.is_dir():
        return 0, 0
    count = 0
    total = 0
    try:
        entries = os.scandir(files_dir)
    except OSError:
        return 0, 0
    with entries:
        for entry in entries:
            count += 1
            try:
                if entry.is_symlink():
                    continue
                if entry.is_dir(follow_symlinks=False):
                    total += calculate_dir_size(Path(entry.path))
                elif entry.is_file(follow_symlinks=False):
                    total += entry.stat(follow_symlinks=False).st_size
            except OSError:
                continue
    return count, total


def empty_trash() -> ActionResult:
    """Permanently remove all XDG Trash items and their metadata."""
    files_dir = trash_files_dir()
    info_dir = files_dir.parent / "info"
    if not files_dir.is_dir():
        return ActionResult(success=True, message="0")

    removed = 0
    for directory in (files_dir, info_dir):
        if not directory.is_dir():
            continue
        try:
            entries = list(os.scandir(directory))
        except OSError:
            continue
        for entry in entries:
            try:
                if entry.is_dir(follow_symlinks=False):
                    shutil.rmtree(entry.path, ignore_errors=True)
                else:
                    os.unlink(entry.path)
            except OSError:
                continue
            if directory == files_dir:
                removed += 1
    return ActionResult(success=True, message=str(removed))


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

    trash_dir = trash_files_dir()
    if filters.show_defaults and str(trash_dir) not in seen_paths:
        trash_item = _stat_place("Trash", str(trash_dir))
        if not (filters.hide_missing and not trash_item.exists):
            count, total = get_trash_info()
            items.append(
                PlaceItem(
                    name=trash_item.name,
                    path=trash_item.path,
                    exists=trash_item.exists,
                    avail_bytes=trash_item.avail_bytes,
                    total_bytes=trash_item.total_bytes,
                    is_trash=True,
                    trash_items=count,
                    trash_bytes=total,
                )
            )

    return tuple(items)
