"""Single-line contextual shortcut and transient status footer bar."""

import re
from typing import Any

import urwid

from homebase.strings import Strings

_POWER_OFF_HINT = re.compile(r"\s*\[P\]\s*Power-off\s*")
_UNMOUNT_HINT = re.compile(r"\s*\[u\]\s*Unmount\s*")


def _strip_power_off_hint(text: str) -> str:
    """Remove the [P] Power-off hint while preserving remaining spacing."""
    return _POWER_OFF_HINT.sub("  ", text).strip()


def _strip_unmount_hint(text: str) -> str:
    """Remove the [u] Unmount hint while preserving remaining spacing."""
    return _UNMOUNT_HINT.sub("  ", text).strip()


def _format_hint_markup(text: str) -> list[tuple[str, str] | str]:
    """Highlight bracketed key hints like [F10] using footer_key attribute."""
    if not text:
        return [("footer", "")]
    markup: list[tuple[str, str] | str] = []
    pos = 0
    length = len(text)
    while pos < length:
        start = text.find("[", pos)
        if start == -1:
            markup.append(("footer", text[pos:]))
            break
        end = text.find("]", start + 1)
        if end == -1:
            markup.append(("footer", text[pos:]))
            break
        if start > pos:
            markup.append(("footer", text[pos:start]))
        markup.append(("footer_key", text[start : end + 1]))
        pos = end + 1
    return markup


class Footer(urwid.WidgetWrap):
    """Bottom 1-row status bar showing contextual hints on left and global hints on right."""

    STATUS_DURATION_SECONDS = 2.5

    def __init__(self, strings: Strings, *, show_hints: bool = True) -> None:
        self._strings = strings
        self._show_hints = show_hints
        self._current_hints = strings.footer.menu_hints
        self._warning: str | None = None
        self._alarm_handle: Any = None

        self._left_text = urwid.Text(
            _format_hint_markup(self._current_hints) if show_hints else "",
            wrap="clip",
        )
        self._right_text = urwid.Text(
            _format_hint_markup(strings.footer.global_hints) if show_hints else "",
            align="right",
            wrap="clip",
        )
        self._auto_text = urwid.Text("", align="right", wrap="clip")

        cols = urwid.Columns(
            [
                ("weight", 1, urwid.Padding(self._left_text, left=1, right=1)),
                ("pack", urwid.Padding(self._auto_text, left=1, right=1)),
                ("pack", urwid.Padding(self._right_text, left=1, right=1)),
            ]
        )
        self._columns = cols
        super().__init__(urwid.AttrMap(cols, "footer"))

    def set_show_hints(self, show_hints: bool) -> None:
        """Apply the configured footer hint visibility."""
        self._show_hints = show_hints
        self._right_text.set_text(
            _format_hint_markup(self._strings.footer.global_hints) if show_hints else ""
        )
        if self._warning:
            return
        if show_hints:
            self._left_text.set_text(_format_hint_markup(self._current_hints))
        else:
            self._left_text.set_text("")

    def set_auto_refresh(self, seconds: float | None) -> None:
        """Show a subtle auto-refresh indicator for the active view."""
        if seconds is None or seconds <= 0:
            self._auto_text.set_text("")
            return
        interval = f"{seconds:g}"
        self._auto_text.set_text(
            ("footer_key", self._strings.footer.auto_refresh_label.format(interval=interval))
        )

    def set_hints(self, hints: str, *, allow_power_off: bool = True, allow_unmount: bool = True) -> None:
        """Update persistent left-side contextual hints."""
        if not allow_power_off:
            hints = _strip_power_off_hint(hints)
        if not allow_unmount:
            hints = _strip_unmount_hint(hints)
        self._current_hints = hints
        if self._alarm_handle is None and self._show_hints and not self._warning:
            self._left_text.set_text(_format_hint_markup(hints))

    def show_status(
        self,
        message: str,
        *,
        is_error: bool = False,
        loop: urwid.MainLoop | None = None,
    ) -> None:
        """Display a transient status message on the left for 2.5 seconds."""
        attr = "footer_error" if is_error else "footer_ok"
        self._left_text.set_text((attr, message))

        if loop is None:
            return

        if self._alarm_handle is not None:
            try:
                loop.remove_alarm(self._alarm_handle)
            except Exception:
                pass
            self._alarm_handle = None

        self._alarm_handle = loop.set_alarm_in(
            self.STATUS_DURATION_SECONDS,
            self._on_alarm_clear,
        )

    def _on_alarm_clear(self, _loop: urwid.MainLoop, _user_data: Any) -> None:
        self._alarm_handle = None
        if self._warning:
            self._left_text.set_text(("footer_error", self._warning))
        else:
            self._left_text.set_text(
                _format_hint_markup(self._current_hints) if self._show_hints else ""
            )

    def show_warning(self, message: str) -> None:
        """Show a persistent configuration warning in the footer."""
        self._warning = message
        self._left_text.set_text(("footer_error", message))
