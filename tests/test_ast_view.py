import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

from codevision.parser import SourceParser
from codevision.ui.analysis_panel import AnalysisPanel
from codevision.ui.ast_view import ASTView


def test_ast_section_uses_interactive_ast_view() -> None:
    panel = AnalysisPanel()
    panel.select_section("AST")

    assert isinstance(panel.views.get_visible_child(), ASTView)


def test_ast_view_search_keeps_editor_focus_until_source_navigation() -> None:
    navigated = []
    view = ASTView(on_source_navigate=navigated.append)
    result = SourceParser().parse("int main() { return 0; }", language="c")

    view._apply_result(0, "test-source", result)
    model = view._tree_model
    assert model is not None
    assert model.get_n_items() == 1

    root_row = model.get_item(0)
    root_row.set_expanded(True)
    assert model.get_n_items() > 1

    view.search_entry.set_text("return")
    view._on_search_changed(view.search_entry)

    assert view._selection is not None
    selected_row = view._selection.get_selected_item()
    assert selected_row is not None
    assert not navigated

    view._on_navigate_clicked(None)
    assert navigated
    assert navigated[-1].node_type == "return_statement"


def test_ast_search_row_has_no_match_navigation_buttons() -> None:
    view = ASTView()

    assert view.search_entry.get_focusable()
    search_row = view.search_entry.get_parent()
    assert search_row is not None
    assert search_row.get_first_child() is view.search_entry
    assert search_row.get_last_child() is view._match_count
    assert view._match_count.get_next_sibling() is None


def test_ast_view_restores_tree_for_unchanged_source() -> None:
    view = ASTView()
    result = SourceParser().parse("int main() { return 0; }", language="c")
    view._apply_result(0, "test-source", result)

    view._show_state("Parsing active source...")
    view._check_cache_or_parse(0, "test-source", "", None, None)

    assert view.content_stack.get_visible_child_name() == "tree"


def test_ast_view_empty_source_state_is_clear() -> None:
    view = ASTView()
    view.set_source(None, None)

    assert view.content_stack.get_visible_child_name() == "state"
    assert view._state_label.get_text() == "No source editor is active."


def test_ast_selection_restores_tree_scroll_position() -> None:
    view = ASTView()
    result = SourceParser().parse(
        "int main() { int value = 1; return value; }", language="c"
    )
    view._apply_result(0, "test-source", result)
    assert view._tree_model is not None
    assert view._selection is not None
    list_view = view.tree_scroller.get_child()
    assert isinstance(list_view, Gtk.ListView)
    assert not list_view.get_focusable()

    horizontal = view.tree_scroller.get_hadjustment()
    vertical = view.tree_scroller.get_vadjustment()
    horizontal.set_upper(1000.0)
    vertical.set_upper(1000.0)
    horizontal.set_value(40.0)
    vertical.set_value(120.0)
    view._on_tree_pressed(None, 1, 0.0, 0.0)

    horizontal.set_value(500.0)
    vertical.set_value(700.0)
    view._selection.set_selected(0)
    view._on_selection_changed(view._selection, None)
    while GLib.MainContext.default().pending():
        GLib.MainContext.default().iteration(False)

    assert horizontal.get_value() == 40.0
    assert vertical.get_value() == 120.0
