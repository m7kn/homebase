"""Clipboard integration and external tool detection (file manager, shell, diagnostics)."""

import os
import subprocess

from homebase.config import AppConfig
from homebase.core.runner import check_tool, run_command
from homebase.models import ActionResult

_FILE_MANAGER_CANDIDATES = ("yazi", "lf", "ranger", "mc")


def detect_clipboard_tool() -> str | None:
    """Detect available clipboard utility for Wayland or X11."""
    if os.environ.get("WAYLAND_DISPLAY") and check_tool("wl-copy"):
        return "wl-copy"
    if check_tool("xclip"):
        return "xclip"
    if check_tool("xsel"):
        return "xsel"
    return None


def copy_to_clipboard(text: str) -> ActionResult:
    """Copy text to the system clipboard using wl-copy, xclip, or xsel."""
    if not text:
        return ActionResult(success=False, message="Nothing to copy")

    tool = detect_clipboard_tool()
    if tool is None:
        return ActionResult(success=False, message="wl-copy / xclip / xsel")

    if tool == "wl-copy":
        cmd = ["wl-copy"]
    elif tool == "xclip":
        cmd = ["xclip", "-selection", "clipboard"]
    else:
        cmd = ["xsel", "--clipboard", "--input"]

    res = run_command(cmd, input_text=text)
    if res.ok:
        return ActionResult(success=True, message=text)
    return ActionResult(success=False, message=res.error or f"Clipboard failed ({tool})")


def detect_shell(configured: str = "") -> str:
    """Resolve user shell from config, $SHELL, or /bin/bash fallback."""
    if configured:
        resolved = check_tool(configured)
        if resolved:
            return resolved
    env_shell = os.environ.get("SHELL", "").strip()
    if env_shell and check_tool(env_shell):
        return env_shell
    return check_tool("bash") or "/bin/sh"


def detect_file_manager(configured: str = "", configured_shell: str = "") -> str:
    """Resolve terminal file manager with auto-detection fallback to shell."""
    if configured:
        resolved = check_tool(configured)
        if resolved:
            return resolved
    for candidate in _FILE_MANAGER_CANDIDATES:
        resolved = check_tool(candidate)
        if resolved:
            return resolved
    return detect_shell(configured_shell)


def get_tool_diagnostics(config: AppConfig) -> dict[str, str]:
    """Return a summary of detected external tools for diagnostics and help views."""
    fm = detect_file_manager(
        config.external_tools.file_manager,
        config.external_tools.shell,
    )
    shell = detect_shell(config.external_tools.shell)
    clipboard = detect_clipboard_tool() or "none"

    optional_tools = ("udisksctl", "smartctl", "sensors", "nvidia-smi", "systemctl", "lspci", "lsusb")
    diag: dict[str, str] = {
        "File Manager": os.path.basename(fm),
        "Shell": shell,
        "Clipboard": clipboard,
    }
    for tool in optional_tools:
        diag[tool] = "available" if check_tool(tool) else "missing"
    return diag


def launch_file_manager(target_path: str, config: AppConfig) -> ActionResult:
    """Launch the configured/detected terminal file manager in target_path (blocking)."""
    if not os.path.isdir(target_path):
        return ActionResult(success=False, message=f"Directory not found: {target_path}")
    fm = detect_file_manager(
        config.external_tools.file_manager,
        config.external_tools.shell,
    )
    resolved = check_tool(fm)
    if resolved is None:
        return ActionResult(success=False, message=f"Missing tool: {fm}")
    try:
        proc = subprocess.run([resolved, target_path], cwd=target_path, check=False)
        return ActionResult(success=proc.returncode == 0, message=target_path)
    except OSError as exc:
        return ActionResult(success=False, message=str(exc))


def launch_shell(target_path: str, config: AppConfig) -> ActionResult:
    """Launch an interactive subshell in target_path (blocking)."""
    if not os.path.isdir(target_path):
        return ActionResult(success=False, message=f"Directory not found: {target_path}")
    shell = detect_shell(config.external_tools.shell)
    resolved = check_tool(shell)
    if resolved is None:
        return ActionResult(success=False, message=f"Missing tool: {shell}")
    try:
        proc = subprocess.run([resolved], cwd=target_path, check=False)
        return ActionResult(success=proc.returncode == 0, message=target_path)
    except OSError as exc:
        return ActionResult(success=False, message=str(exc))
