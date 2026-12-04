"""Clipboard integration and external tool detection (file manager, shell, diagnostics)."""

import base64
import os
import shlex
import shutil
import subprocess
import sys

from homebase.config import AppConfig
from homebase.core.runner import check_tool, get_default_timeout
from homebase.models import ActionResult


def detect_clipboard_tool() -> str | None:
    """Detect available clipboard utility for Wayland or X11."""
    if os.environ.get("WAYLAND_DISPLAY") and check_tool("wl-copy"):
        return "wl-copy"
    if check_tool("xclip"):
        return "xclip"
    if check_tool("xsel"):
        return "xsel"
    return None


def _copy_via_osc52(text: str) -> ActionResult:
    """Copy text using the OSC 52 terminal escape sequence.

    OSC 52 asks the terminal emulator itself to populate the system clipboard,
    so it works even when no standalone clipboard utility is installed (or when
    the desktop session does not expose one over the current connection).
    """
    encoded = base64.b64encode(text.encode("utf-8")).decode("ascii")
    sequence = f"\x1b]52;c;{encoded}\x07"
    try:
        stream = sys.__stdout__ or sys.stdout
        stream.write(sequence)
        stream.flush()
    except (AttributeError, OSError, ValueError) as exc:
        return ActionResult(
            success=False,
            message=f"Clipboard unavailable: {exc}",
        )
    return ActionResult(success=True, message=text)


def copy_to_clipboard(text: str) -> ActionResult:
    """Copy text to the system clipboard using wl-copy, xclip, or xsel.

    These utilities fork a background process that owns the clipboard until it
    is replaced. Detaching them with ``start_new_session`` and discarding their
    stdio keeps the child from holding our pipe descriptors open, which would
    otherwise make a capturing ``subprocess.run`` wait until the timeout.
    """
    if not text:
        return ActionResult(success=False, message="Nothing to copy")

    tool = detect_clipboard_tool()
    if tool is not None:
        if tool == "wl-copy":
            cmd = ["wl-copy"]
        elif tool == "xclip":
            cmd = ["xclip", "-selection", "clipboard"]
        else:
            cmd = ["xsel", "--clipboard", "--input"]

        timeout = get_default_timeout()
        try:
            subprocess.run(
                cmd,
                input=text,
                text=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
                timeout=timeout,
                check=True,
            )
        except FileNotFoundError:
            pass
        except subprocess.TimeoutExpired:
            pass
        except (subprocess.CalledProcessError, OSError):
            pass
        else:
            return ActionResult(success=True, message=text)

    return _copy_via_osc52(text)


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


def file_manager_command(configured: str = "") -> list[str]:
    """Resolve the configured file manager command, defaulting to xdg-open.

    Values may include arguments (e.g. ``"kitty -e yazi"``), so the command is
    tokenized with :func:`shlex.split`. An empty value resolves to ``xdg-open``.
    """
    configured = configured.strip()
    if not configured:
        return ["xdg-open"]
    try:
        parts = shlex.split(configured)
    except ValueError:
        parts = configured.split()
    return parts or ["xdg-open"]


def get_tool_diagnostics(config: AppConfig) -> dict[str, str]:
    """Return a summary of detected external tools for diagnostics and help views."""
    fm_parts = file_manager_command(config.storage.file_manager)
    shell = detect_shell()
    clipboard = detect_clipboard_tool() or "none"

    optional_tools = ("udisksctl", "smartctl", "sensors", "nvidia-smi", "systemctl", "lspci", "lsusb")
    diag: dict[str, str] = {
        "File Manager": os.path.basename(fm_parts[0]),
        "Shell": shell,
        "Clipboard": clipboard,
    }
    for tool in optional_tools:
        diag[tool] = "available" if check_tool(tool) else "missing"
    return diag


def uses_terminal_file_manager(config: AppConfig) -> bool:
    """Return True when the configured file manager must run in this terminal."""
    return config.storage.file_manager_terminal and bool(
        config.storage.file_manager.strip()
    )


def launch_file_manager(target_path: str, config: AppConfig) -> ActionResult:
    """Launch the configured file manager for target_path.

    Graphical file managers (including xdg-open and custom commands such as
    ``strata``) are detached silently so they never draw over the urwid screen.
    Terminal file managers run synchronously and rely on the caller to suspend
    the urwid screen around the call.
    """
    if not os.path.isdir(target_path):
        return ActionResult(success=False, message=f"Directory not found: {target_path}")
    parts = file_manager_command(config.storage.file_manager)
    executable = parts[0]
    resolved = check_tool(executable) or shutil.which(executable)
    if resolved is None:
        return ActionResult(success=False, message=f"Missing tool: {executable}")
    cmd = [resolved, *parts[1:], target_path]
    try:
        if uses_terminal_file_manager(config):
            proc = subprocess.run(cmd, cwd=target_path, check=False)
            return ActionResult(success=proc.returncode == 0, message=target_path)
        subprocess.Popen(
            cmd,
            cwd=target_path,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return ActionResult(success=True, message=target_path)
    except FileNotFoundError:
        return ActionResult(success=False, message=f"Missing tool: {executable}")
    except OSError as exc:
        return ActionResult(success=False, message=str(exc))


def launch_shell(target_path: str, config: AppConfig) -> ActionResult:
    """Launch an interactive subshell in target_path (blocking)."""
    if not os.path.isdir(target_path):
        return ActionResult(success=False, message=f"Directory not found: {target_path}")
    shell = detect_shell()
    resolved = check_tool(shell)
    if resolved is None:
        return ActionResult(success=False, message=f"Missing tool: {shell}")
    try:
        proc = subprocess.run([resolved], cwd=target_path, check=False)
        return ActionResult(success=proc.returncode == 0, message=target_path)
    except OSError as exc:
        return ActionResult(success=False, message=str(exc))


def detect_editor(configured: str = "") -> list[str] | None:
    """Resolve the editor command from config, $VISUAL, $EDITOR, or fallbacks."""
    candidates = (
        configured,
        os.environ.get("VISUAL", ""),
        os.environ.get("EDITOR", ""),
        "nano",
        "vi",
    )
    for candidate in candidates:
        candidate = candidate.strip()
        if not candidate:
            continue
        try:
            parts = shlex.split(candidate)
        except ValueError:
            parts = candidate.split()
        if not parts:
            continue
        resolved = check_tool(parts[0])
        if resolved is not None:
            return [resolved, *parts[1:]]
    return None


def launch_editor(target_path: str, configured: str = "") -> ActionResult:
    """Open an existing file in the configured editor (blocking)."""
    target = os.path.abspath(os.path.expanduser(target_path))
    if not os.path.isfile(target):
        return ActionResult(success=False, message=f"File not found: {target}")
    editor = detect_editor(configured)
    if editor is None:
        return ActionResult(success=False, message="Missing editor: nano / vi")
    try:
        proc = subprocess.run([*editor, target], check=False)
        return ActionResult(success=proc.returncode == 0, message=target)
    except OSError as exc:
        return ActionResult(success=False, message=str(exc))
