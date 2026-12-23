from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Shortcut:
    category: str
    label: str
    display: str
    action: str
    accelerators: tuple[str, ...]


SHORTCUTS: tuple[Shortcut, ...] = (
    Shortcut("File", "New File", "Ctrl+N", "new-file", ("<Primary>n",)),
    Shortcut("File", "New Text File", "Ctrl+Alt+N", "new-text-file", ("<Primary><Alt>n",)),
    Shortcut("File", "New Window", "Ctrl+Shift+N", "new-window", ("<Primary><Shift>n",)),
    Shortcut("File", "Open File", "Ctrl+O", "open-file", ("<Primary>o",)),
    Shortcut("File", "Open Folder", "Ctrl+Shift+O", "open-folder", ("<Primary><Shift>o",)),
    Shortcut("File", "Save", "Ctrl+S", "save", ("<Primary>s",)),
    Shortcut("File", "Save As", "Ctrl+Shift+S", "save-as", ("<Primary><Shift>s",)),
    Shortcut("File", "Share", "Ctrl+Alt+S", "share", ("<Primary><Alt>s",)),
    Shortcut("File", "Auto Save On", "Ctrl+Alt+Y", "auto-save-on", ("<Primary><Alt>y",)),
    Shortcut("File", "Auto Save Off", "Ctrl+Alt+Shift+Y", "auto-save-off", ("<Primary><Alt><Shift>y",)),
    Shortcut("File", "Close Editor", "Ctrl+W", "close-editor", ("<Primary>w",)),

    Shortcut("Edit", "Undo", "Ctrl+Z", "undo", ("<Primary>z",)),
    Shortcut("Edit", "Redo", "Ctrl+Y", "redo", ("<Primary>y",)),
    Shortcut("Edit", "Cut", "Ctrl+X", "cut", ("<Primary>x",)),
    Shortcut("Edit", "Copy", "Ctrl+C", "copy", ("<Primary>c",)),
    Shortcut("Edit", "Paste", "Ctrl+V", "paste", ("<Primary>v",)),
    Shortcut("Edit", "Find", "Ctrl+F", "find", ("<Primary>f",)),
    Shortcut("Edit", "Replace", "Ctrl+H", "replace", ("<Primary>h",)),
    Shortcut("Edit", "Find in Files", "Ctrl+Shift+F", "find-in-files", ("<Primary><Shift>f",)),
    Shortcut("Edit", "Replace in Files", "Ctrl+Shift+H", "replace-in-files", ("<Primary><Shift>h",)),
    Shortcut("Edit", "Toggle Line Comment", "Ctrl+/", "toggle-line-comment", ("<Primary>slash",)),
    Shortcut("Edit", "Toggle Block Comment", "Ctrl+Shift+A", "toggle-block-comment", ("<Primary><Shift>a",)),
    Shortcut("Edit", "Emmet: Expand Abbreviation", "Tab", "expand-abbreviation", ("Tab",)),

    Shortcut("View", "Editor", "Ctrl+Alt+E", "toggle-editor", ("<Primary><Alt>e",)),
    Shortcut("View", "Project Explorer", "Ctrl+Alt+P", "toggle-project-explorer", ("<Primary><Alt>p",)),
    Shortcut("View", "Analysis Panel", "Ctrl+Alt+A", "toggle-analysis-panel", ("<Primary><Alt>a",)),
    Shortcut("View", "Toggle Full Screen", "F11", "toggle-fullscreen", ("F11",)),
    Shortcut("View", "Focus Mode", "Ctrl+Alt+F", "toggle-focus-mode", ("<Primary><Alt>f",)),
    Shortcut("View", "Zoom In", "Ctrl++", "zoom-in", ("<Primary>plus", "<Primary>equal", "<Primary>KP_Add")),
    Shortcut("View", "Zoom Out", "Ctrl+-", "zoom-out", ("<Primary>minus", "<Primary>KP_Subtract")),
    Shortcut("View", "Reset Zoom", "Ctrl+0", "reset-zoom", ("<Primary>0", "<Primary>KP_0")),

    Shortcut("Terminal", "New Terminal", "Ctrl+Shift+`", "new-terminal", ("<Primary><Shift>grave",)),
    Shortcut("Terminal", "Split Terminal", "Ctrl+Shift+E", "split-terminal", ("<Primary><Shift>e",)),
    Shortcut("Terminal", "Run Active File", "Ctrl+F5", "run-active-file", ("<Primary>F5",)),
    Shortcut("Terminal", "Run Build", "Ctrl+Shift+B", "run-build", ("<Primary><Shift>b",)),
    Shortcut("Terminal", "Clear Terminal", "Ctrl+L", "clear-terminal", ("<Primary>l",)),
    Shortcut("Terminal", "Kill Terminal", "Ctrl+Shift+K", "kill-terminal", ("<Primary><Shift>k",)),

    Shortcut("Project", "Vision", "Ctrl+Shift+V", "vision", ("<Primary><Shift>v",)),

    Shortcut("Help", "CodeVision Guide", "F1", "guide", ("F1",)),
    Shortcut("Help", "Keyboard Shortcuts", "Ctrl+F1", "shortcuts", ("<Primary>F1",)),
    Shortcut("Help", "Documentation", "Ctrl+Shift+D", "documentation", ("<Primary><Shift>d",)),
    Shortcut("Help", "Report an Issue", "Ctrl+Shift+I", "report-issue", ("<Primary><Shift>i",)),
    Shortcut("Help", "View Source Code", "Ctrl+Shift+G", "view-source", ("<Primary><Shift>g",)),
    Shortcut("Help", "Check for Updates", "Ctrl+Shift+U", "check-updates", ("<Primary><Shift>u",)),
    Shortcut("Help", "About CodeVision", "Ctrl+Shift+F1", "about", ("<Primary><Shift>F1",)),
)


SHORTCUTS_BY_ACTION = {shortcut.action: shortcut for shortcut in SHORTCUTS}


def shortcut_for_action(action: str) -> Shortcut | None:
    return SHORTCUTS_BY_ACTION.get(action)


def shortcut_display(action: str) -> str:
    shortcut = shortcut_for_action(action)
    return shortcut.display if shortcut is not None else ""


def shortcut_accelerators(action: str) -> tuple[str, ...]:
    shortcut = shortcut_for_action(action)
    return shortcut.accelerators if shortcut is not None else ()


def shortcuts_by_category() -> dict[str, tuple[Shortcut, ...]]:
    categories: dict[str, list[Shortcut]] = {}
    for shortcut in SHORTCUTS:
        categories.setdefault(shortcut.category, []).append(shortcut)
    return {
        category: tuple(items)
        for category, items in categories.items()
    }


__all__ = [
    "Shortcut",
    "SHORTCUTS",
    "SHORTCUTS_BY_ACTION",
    "shortcut_for_action",
    "shortcut_display",
    "shortcut_accelerators",
    "shortcuts_by_category",
]
