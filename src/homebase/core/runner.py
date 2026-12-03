"""Safe external command runner with shutil.which() guard and timeout protection."""

from dataclasses import dataclass
import json
import shutil
import subprocess
from typing import Any

DEFAULT_TIMEOUT: float = 1.5


@dataclass(frozen=True)
class CommandResult:
    ok: bool
    returncode: int
    stdout: str
    stderr: str
    tool_missing: bool = False
    timed_out: bool = False
    error: str = ""


def check_tool(executable: str) -> str | None:
    """Return resolved executable path if available in PATH, else None."""
    if not executable:
        return None
    return shutil.which(executable)


def run_command(
    args: list[str] | tuple[str, ...],
    *,
    timeout: float | None = DEFAULT_TIMEOUT,
    input_text: str | None = None,
) -> CommandResult:
    """Run an external command safely with executable lookup and timeout."""
    if not args:
        return CommandResult(
            ok=False,
            returncode=-1,
            stdout="",
            stderr="",
            error="No command specified",
        )

    executable = args[0]
    resolved = check_tool(executable)
    if resolved is None:
        return CommandResult(
            ok=False,
            returncode=-1,
            stdout="",
            stderr="",
            tool_missing=True,
            error=f"Missing system tool: {executable}",
        )

    cmd = [resolved, *args[1:]]
    try:
        proc = subprocess.run(
            cmd,
            input=input_text,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return CommandResult(
            ok=proc.returncode == 0,
            returncode=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            error=proc.stderr.strip() if proc.returncode != 0 else "",
        )
    except subprocess.TimeoutExpired:
        return CommandResult(
            ok=False,
            returncode=-1,
            stdout="",
            stderr="",
            timed_out=True,
            error=f"Command timed out after {timeout:.1f}s: {executable}"
            if timeout is not None
            else f"Command timed out: {executable}",
        )
    except OSError as exc:
        return CommandResult(
            ok=False,
            returncode=-1,
            stdout="",
            stderr="",
            error=str(exc),
        )


def run_json(
    args: list[str] | tuple[str, ...],
    *,
    timeout: float = DEFAULT_TIMEOUT,
) -> tuple[Any | None, CommandResult]:
    """Run an external command and parse stdout as JSON safely."""
    res = run_command(args, timeout=timeout)
    if not res.stdout.strip():
        return None, res
    try:
        data = json.loads(res.stdout)
        return data, res
    except (json.JSONDecodeError, ValueError) as exc:
        return None, CommandResult(
            ok=False,
            returncode=res.returncode,
            stdout=res.stdout,
            stderr=res.stderr,
            tool_missing=res.tool_missing,
            timed_out=res.timed_out,
            error=f"Invalid JSON from {args[0]}: {exc}",
        )
