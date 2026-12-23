import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from codevision.app.help_content import GUIDE_TEXT
from codevision.app.main_window import CodeVisionWindow
from codevision.app.shortcuts import SHORTCUTS, shortcuts_by_category


class _FakeApplication:
    def __init__(self) -> None:
        self.accelerators: dict[str, list[str]] = {}

    def set_accels_for_action(self, action: str, accelerators: list[str]) -> None:
        self.accelerators[action] = accelerators


class _FakeWindow:
    _install_window_actions = CodeVisionWindow._install_window_actions
    _register_accelerators = staticmethod(CodeVisionWindow._register_accelerators)

    def __init__(self) -> None:
        self.actions: set[str] = set()

    def __getattr__(self, _name: str):
        return lambda *args, **kwargs: None

    def add_action(self, action) -> None:
        self.actions.add(action.get_name())


def test_shortcut_registry_has_unique_accelerators() -> None:
    seen: dict[str, str] = {}
    for shortcut in SHORTCUTS:
        for accelerator in shortcut.accelerators:
            assert accelerator not in seen
            seen[accelerator] = shortcut.action
            valid, key, _mods = Gtk.accelerator_parse(accelerator)
            assert valid
            assert key != 0


def test_all_registered_shortcuts_have_window_actions_and_accelerators() -> None:
    application = _FakeApplication()
    window = _FakeWindow()

    for installer in (
        CodeVisionWindow._install_file_actions,
        CodeVisionWindow._install_edit_actions,
        CodeVisionWindow._install_view_actions,
        CodeVisionWindow._install_terminal_actions,
        CodeVisionWindow._install_project_actions,
        CodeVisionWindow._install_help_actions,
    ):
        installer(window, application)

    for shortcut in SHORTCUTS:
        assert shortcut.action in window.actions
        assert f"win.{shortcut.action}" in application.accelerators


def test_shortcut_dialog_groups_cover_every_menu_category() -> None:
    categories = shortcuts_by_category()
    assert set(categories) == {
        "File",
        "Edit",
        "View",
        "Terminal",
        "Project",
        "Help",
    }


def test_guide_contains_project_workflows_and_limitations() -> None:
    for phrase in (
        "PROJECT EXPLORER",
        "ANALYSIS PANEL",
        "FLOWCHART",
        "CALL GRAPH",
        "VARIABLE FLOW",
        "COMPLEXITY",
        "DEPENDENCY GRAPH",
        "SPACE",
        "TERMINAL",
        "KONG BROWSER",
        "TROUBLESHOOTING",
        "LIMITATIONS",
    ):
        assert phrase in GUIDE_TEXT
