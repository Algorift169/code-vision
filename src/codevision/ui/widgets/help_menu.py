from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from ...app.shortcuts import shortcut_display
from .overlay_menu import OverlayMenuButton


class HelpMenuButton(OverlayMenuButton):
    """Help menu with documentation, shortcuts, and about info without Gtk.Popover."""

    def __init__(self, window: object, overlay: Gtk.Overlay | None = None) -> None:
        super().__init__(window, label="Help", overlay=overlay)
        self._build_items()

    def _make_row(
        self,
        label: str,
        callback: callable,
        shortcut_action: str = "",
    ) -> Gtk.Button:
        button = Gtk.Button()
        button.set_has_frame(False)
        button.set_halign(Gtk.Align.FILL)
        button.add_css_class("context-menu-item")
        title = Gtk.Label(label=label)
        title.set_halign(Gtk.Align.START)
        title.set_hexpand(True)
        title.set_xalign(0)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        row.set_hexpand(True)
        row.append(title)
        shortcut = shortcut_display(shortcut_action)
        if shortcut:
            shortcut_label = Gtk.Label(label=shortcut)
            shortcut_label.set_halign(Gtk.Align.END)
            shortcut_label.add_css_class("muted-label")
            row.append(shortcut_label)
        button.set_child(row)
        button.connect("clicked", lambda _button: (self.popdown(), callback()))
        return button

    def _append_action(
        self,
        label: str,
        callback: callable,
        shortcut_action: str = "",
    ) -> Gtk.Button:
        button = self._make_row(label, callback, shortcut_action)
        self._content.append(button)
        return button

    def _build_items(self) -> None:
        self._append_action("Documentation", self._window.open_documentation, "documentation")
        self._append_action("Keyboard Shortcuts", self._window.show_shortcuts_dialog, "shortcuts")
        self._append_action("CodeVision Guide", self._window.show_guide_dialog, "guide")
        self._content.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))
        self._append_action("Report an Issue", self._window.report_issue, "report-issue")
        self._append_action("View Source Code", self._window.view_source_code, "view-source")
        self._append_action("Check for Updates", self._window.check_for_updates, "check-updates")
        self._content.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))
        self._append_action("About CodeVision", self._window.show_about_dialog, "about")


__all__ = ["HelpMenuButton"]
