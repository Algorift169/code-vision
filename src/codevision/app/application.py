from __future__ import annotations

import signal
import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk

from .main_window import CodeVisionWindow


class CodeVisionApplication(Gtk.Application):
    """Own GTK startup, window activation, and application shutdown."""

    def __init__(self, initial_target: object | None = None) -> None:
        super().__init__(
            application_id="org.codevision.CodeVision",
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        self.startup_error: RuntimeError | None = None
        self.initial_target = initial_target
        self._windows: list[CodeVisionWindow] = []

    def do_activate(self) -> None:
        try:
            if self._windows:
                self._windows[0].present()
                return
            window = CodeVisionWindow(self)
            self._windows.append(window)
            window.present()
        except RuntimeError as error:
            self.startup_error = error
            self.quit()

    def do_command_line(self, command_line: Gio.ApplicationCommandLine) -> int:
        target = resolve_command_line_target(command_line)
        self.initial_target = target
        if self._windows:
            for window in self._windows:
                if target is not None:
                    window.open_initial_target(target)
        else:
            self.activate()
        command_line.set_exit_status(0)
        return 0


def resolve_command_line_target(command_line: Gio.ApplicationCommandLine) -> Path | None:
    arguments = list(command_line.get_arguments()[1:])
    if not arguments:
        return None
    candidate = Path(arguments[-1]).expanduser()
    if not candidate.is_absolute():
        invoking_cwd = command_line.get_cwd()
        if invoking_cwd:
            base = Path(invoking_cwd)
        else:
            try:
                base = Path.cwd()
            except OSError:
                base = Path.home()
        candidate = base / candidate
    candidate = candidate.resolve()
    return candidate if candidate.exists() else None


def main(initial_target: object | None = None) -> int:
    """Initialize GTK and run the desktop application."""
    try:
        application = CodeVisionApplication(initial_target)
        signal_source = GLib.unix_signal_add(
            GLib.PRIORITY_DEFAULT,
            signal.SIGINT,
            _quit_on_sigint,
            application,
        )
        try:
            result = application.run(sys.argv)
        finally:
            GLib.source_remove(signal_source)
    except (ImportError, ValueError, RuntimeError) as error:
        print(f"Failed to initialize CodeVision GTK UI: {error}", file=sys.stderr)
        return 1

    if application.startup_error is not None:
        print(
            f"Failed to initialize CodeVision GTK UI: {application.startup_error}",
            file=sys.stderr,
        )
        return 1
    return result


def _quit_on_sigint(application: CodeVisionApplication) -> bool:
    application.quit()
    return GLib.SOURCE_CONTINUE
