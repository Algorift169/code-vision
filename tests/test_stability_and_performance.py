from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk

from codevision.app.application import CodeVisionApplication
from codevision.app.main_window import CodeVisionWindow
from codevision.editor.editor import EditorPanel
from codevision.editor.tab import EditorTabs
from codevision.ui.analysis_panel import AnalysisPanel
from codevision.ui.overview_view import OverviewView
from codevision.ui.project_explorer import ProjectExplorer
from codevision.ui.widgets.folder import FolderPickerOverlay


def _drain_main_loop(max_iterations: int = 50) -> None:
    context = GLib.main_context_default()
    for _ in range(max_iterations):
        context.iteration(False)


def test_editor_panel_rejects_binary_and_oversized_files(tmp_path: Path) -> None:
    binary_file = tmp_path / "data.bin"
    binary_file.write_bytes(b"\x89PNG\x00\x01\x02\x03")

    editor = EditorPanel()
    try:
        editor.open_file(binary_file)
    except ValueError as error:
        assert "Binary" in str(error)
    else:
        raise AssertionError("Expected ValueError for binary file")

    oversized_file = tmp_path / "huge.txt"
    oversized_file.write_text("a" * 100, encoding="utf-8")
    original_limit = EditorPanel.MAX_EDITOR_FILE_BYTES
    try:
        EditorPanel.MAX_EDITOR_FILE_BYTES = 50
        try:
            editor.open_file(oversized_file)
        except ValueError as error:
            assert "too large" in str(error)
        else:
            raise AssertionError("Expected ValueError for oversized file")
    finally:
        EditorPanel.MAX_EDITOR_FILE_BYTES = original_limit


def test_editor_panel_disables_syntax_highlighting_for_large_text(tmp_path: Path) -> None:
    large_file = tmp_path / "large.py"
    large_file.write_text("x = 1\n" * 100_000, encoding="utf-8")

    editor = EditorPanel()
    editor.open_file(large_file)

    assert editor.buffer.get_highlight_syntax() is False
    assert editor.buffer.get_language() is None


def test_editor_tabs_disconnects_modified_handler_on_close(tmp_path: Path) -> None:
    file_a = tmp_path / "a.py"
    file_b = tmp_path / "b.py"
    file_a.write_text("a = 1\n", encoding="utf-8")
    file_b.write_text("b = 2\n", encoding="utf-8")

    notifications: list[object] = []
    tabs = EditorTabs(on_active_changed=notifications.append)
    editor_a = tabs.open_file(file_a)
    editor_b = tabs.open_file(file_b)

    handler_id = tabs._modified_handlers[id(editor_a)]
    assert editor_a.buffer.handler_is_connected(handler_id)

    tabs.close_editor(editor_a)
    assert not editor_a.buffer.handler_is_connected(handler_id)
    assert id(editor_a) not in tabs._modified_handlers

    tabs.close_editor(editor_b)
    assert notifications[-1] is None


def test_project_explorer_coalesces_monitor_events_and_ignores_stale_expand(
    tmp_path: Path,
) -> None:
    project = tmp_path / "project"
    sub = project / "sub"
    sub.mkdir(parents=True)
    (sub / "item.py").write_text("x = 1\n", encoding="utf-8")

    root_changes: list[Path | None] = []
    explorer = ProjectExplorer(
        on_file_open=lambda _p: None,
        on_project_root_changed=root_changes.append,
    )
    explorer._set_project_folder(project)
    assert root_changes == [project.resolve()]

    # Content-only CHANGED events must not schedule a full tree refresh.
    dummy_file = Gio.File.new_for_path(str(project / "item.py"))
    explorer._on_root_changed(None, dummy_file, None, Gio.FileMonitorEvent.CHANGED)
    assert explorer._monitor_refresh_source_id == 0

    # Multiple CREATED events coalesce into a single refresh and do not re-emit root change.
    explorer._on_root_changed(None, dummy_file, None, Gio.FileMonitorEvent.CREATED)
    first_id = explorer._monitor_refresh_source_id
    assert first_id != 0
    explorer._on_root_changed(None, dummy_file, None, Gio.FileMonitorEvent.CREATED)
    assert explorer._monitor_refresh_source_id == first_id

    _drain_main_loop()
    assert root_changes == [project.resolve()]

    # Stale generation callbacks for expanded rows are safely ignored.
    stale_path = Gtk.TreePath.new_from_string("0:0")
    stale_gen = explorer._tree_generation
    explorer._set_project_folder(project)
    assert (
        explorer._load_expanded_directory(stale_path, stale_gen)
        == GLib.SOURCE_REMOVE
    )


def test_analysis_panel_defers_dependency_root_until_selected(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("import os\n", encoding="utf-8")
    panel = AnalysisPanel()
    dep_view = panel._section_placeholders["Dependency"]
    dep_view.set_project_root = MagicMock(wraps=dep_view.set_project_root)

    panel.set_project_root(tmp_path)
    assert dep_view.set_project_root.call_count == 0

    panel.select_section("Dependency")
    assert dep_view.set_project_root.call_count == 1


def test_overview_view_caches_dependency_report_across_source_switches(
    tmp_path: Path,
) -> None:
    (tmp_path / "mod.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    view = OverviewView()
    view._analyzer._dependency.analyze = MagicMock(
        wraps=view._analyzer._dependency.analyze
    )

    view.set_project_root(tmp_path)
    view.set_source("def a():\n    return 1\n", tmp_path / "a.py", "python")
    view.set_source("def b():\n    return 2\n", tmp_path / "b.py", "python")

    assert view._analyzer._dependency.analyze.call_count == 1


def test_folder_picker_batches_large_directories(tmp_path: Path) -> None:
    for idx in range(250):
        (tmp_path / f"file_{idx:03d}.txt").write_text("", encoding="utf-8")

    picker = FolderPickerOverlay(mode="file", initial_directory=tmp_path)
    picker._navigate(tmp_path)

    # First 100 rows are inserted synchronously; remaining 150 are batched via idle_add.
    assert len(picker._entries_by_row) == 100
    context = GLib.main_context_default()
    for _ in range(500):
        context.iteration(False)
        if picker._pending_batch_source_id == 0:
            break
    assert len(picker._entries_by_row) == 250


def test_main_window_defers_analysis_when_hidden_and_focus_mode_preserves_hidden_state(
    tmp_path: Path,
) -> None:
    src_file = tmp_path / "sample.py"
    src_file.write_text("def hello():\n    return 42\n", encoding="utf-8")

    app = CodeVisionApplication()
    window = CodeVisionWindow(app)
    window.analysis_panel.set_source = MagicMock(wraps=window.analysis_panel.set_source)
    window.analysis_panel.set_project_root = MagicMock(
        wraps=window.analysis_panel.set_project_root
    )

    # Analysis panel starts hidden: opening folder & file should defer analysis.
    assert window._analysis_panel_visible is False
    window.project_explorer._set_project_folder(tmp_path)
    window._open_file(src_file)

    assert window.analysis_panel.set_project_root.call_count == 0
    assert window.analysis_panel.set_source.call_count == 0

    # Entering focus mode when analysis panel is already hidden must NOT open it.
    window.toggle_focus_mode()
    assert window._analysis_panel_visible is False
    assert window._project_explorer_visible is False

    # Exiting focus mode restores previous visibility without opening analysis panel.
    window.toggle_focus_mode()
    assert window._analysis_panel_visible is False
    assert window._project_explorer_visible is True

    # Showing the analysis panel flushes the pending project root and source.
    window.toggle_analysis_panel()
    assert window._analysis_panel_visible is True
    assert window.analysis_panel.set_project_root.call_count == 1
    assert window.analysis_panel.set_source.call_count == 1
    window.close()
