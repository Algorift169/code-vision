from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from ..model import ASTNode
from .analyzer_theme import AnalyzerTheme
from .ast_view import ASTView
from .complexity_view import ComplexityView
from .graphs import CallGraphView, DependencyView, FlowchartView, VariableFlowView
from .overview_view import OverviewView
from codevision.space.space_view import SpaceView

SECTIONS = (
    "Overview",
    "AST",
    "Flowchart",
    "Call Graph",
    "Var Flow",
    "Complexity",
    "Dependency",
    "Space",
)


class AnalysisPanel(Gtk.Box):
    """Right-side analysis panel with navigable empty section placeholders."""

    def __init__(
        self,
        on_source_navigate: Callable[[ASTNode], None] | None = None,
        on_file_navigate: Callable[[Path], None] | None = None,
    ) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._analyzer_theme = AnalyzerTheme()
        self.set_name("analysis-panel")
        self.add_css_class("panel")
        self.set_vexpand(True)
        self.set_hexpand(True)
        self.set_size_request(360, -1)
        self.set_margin_top(0)
        self.set_margin_bottom(0)
        self.current_section = SECTIONS[0]
        self.source_text: str | None = None
        self.source_file_path: Path | None = None
        self._section_buttons: dict[str, Gtk.ToggleButton] = {}
        self._project_root: Path | None = None
        self._large_source_deferred = False
        self._pending_source: tuple[str | None, Path | None, str | None] | None = None
        self._deferred_sections: set[str] = set()
        self._dependency_root_dirty = False

        self.navigation = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL, spacing=4
        )
        self.navigation.add_css_class("analysis-navigation")

        first_button: Gtk.ToggleButton | None = None
        for section in SECTIONS:
            button = Gtk.ToggleButton(label=section)
            button.add_css_class("analysis-nav-button")
            button.set_focusable(True)
            button.set_tooltip_text(section)
            if first_button is None:
                first_button = button
            else:
                button.set_group(first_button)
            button.connect("toggled", self._on_section_toggled, section)
            self.navigation.append(button)
            self._section_buttons[section] = button

        self.navigation_row = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL, spacing=4
        )
        self.navigation_row.add_css_class("analysis-navigation-row")
        self.zoom_out_button = Gtk.Button.new_from_icon_name("zoom-out-symbolic")
        self.zoom_out_button.add_css_class("theme-toolbar-button")
        self.zoom_out_button.set_tooltip_text("Zoom out current analysis view")
        self.zoom_out_button.connect(
            "clicked", lambda _button: self._zoom_current_view("zoom_out")
        )
        self.navigation_row.append(self.zoom_out_button)
        self.zoom_in_button = Gtk.Button.new_from_icon_name("zoom-in-symbolic")
        self.zoom_in_button.add_css_class("theme-toolbar-button")
        self.zoom_in_button.set_tooltip_text("Zoom in current analysis view")
        self.zoom_in_button.connect(
            "clicked", lambda _button: self._zoom_current_view("zoom_in")
        )
        self.navigation_row.append(self.zoom_in_button)

        nav_scroller = Gtk.ScrolledWindow()
        nav_scroller.set_name("analysis-navigation-scroller")
        nav_scroller.add_css_class("analysis-navigation-scroller")
        nav_scroller.set_policy(
            Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER
        )
        nav_scroller.set_min_content_height(40)
        nav_scroller.set_max_content_height(40)
        nav_scroller.set_hexpand(True)
        nav_scroller.set_child(self.navigation)
        self.navigation_scroller = nav_scroller
        self.navigation_row.append(nav_scroller)
        self.append(self.navigation_row)

        self.views = Gtk.Stack()
        self.views.set_name("analysis-section-views")
        self.views.add_css_class("analysis-section-views")
        self.views.set_transition_type(Gtk.StackTransitionType.NONE)
        self.views.set_hexpand(True)
        self.views.set_vexpand(True)

        self._section_placeholders: dict[str, Gtk.Widget] = {}
        for index, section in enumerate(SECTIONS):
            if section == "Overview":
                placeholder = OverviewView(on_source_navigate=on_source_navigate)
                self.views.add_named(placeholder, f"section-{index}")
                self._section_placeholders[section] = placeholder
                continue
            if section == "AST":
                placeholder = ASTView(on_source_navigate=on_source_navigate)
                self.views.add_named(placeholder, f"section-{index}")
                self._section_placeholders[section] = placeholder
                continue
            if section == "Flowchart":
                placeholder = FlowchartView(on_source_navigate=on_source_navigate)
                self.views.add_named(placeholder, f"section-{index}")
                self._section_placeholders[section] = placeholder
                continue
            if section == "Call Graph":
                placeholder = CallGraphView(on_source_navigate=on_source_navigate)
                self.views.add_named(placeholder, f"section-{index}")
                self._section_placeholders[section] = placeholder
                continue
            if section == "Var Flow":
                placeholder = VariableFlowView(on_source_navigate=on_source_navigate)
                self.views.add_named(placeholder, f"section-{index}")
                self._section_placeholders[section] = placeholder
                continue
            if section == "Complexity":
                placeholder = ComplexityView(on_source_navigate=on_source_navigate)
                self.views.add_named(placeholder, f"section-{index}")
                self._section_placeholders[section] = placeholder
                continue
            if section == "Dependency":
                placeholder = DependencyView(on_file_navigate=on_file_navigate)
                self.views.add_named(placeholder, f"section-{index}")
                self._section_placeholders[section] = placeholder
                continue
            if section == "Space":
                placeholder = SpaceView()
                self.views.add_named(placeholder, f"section-{index}")
                self._section_placeholders[section] = placeholder
                continue

            placeholder = Gtk.Box(
                orientation=Gtk.Orientation.VERTICAL, spacing=0
            )
            placeholder.add_css_class("analysis-placeholder")
            placeholder.set_hexpand(True)
            placeholder.set_vexpand(True)

            title = Gtk.Label(label=section)
            title.add_css_class("analysis-placeholder-title")
            title.set_halign(Gtk.Align.CENTER)
            title.set_valign(Gtk.Align.CENTER)
            title.set_hexpand(True)
            title.set_vexpand(True)
            placeholder.append(title)

            page_name = f"section-{index}"
            self.views.add_named(placeholder, page_name)
            self._section_placeholders[section] = placeholder

        views_scroller = Gtk.ScrolledWindow()
        views_scroller.set_policy(
            Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC
        )
        views_scroller.set_hexpand(True)
        views_scroller.set_vexpand(True)
        views_scroller.set_child(self.views)
        self.views_scroller = views_scroller
        self.append(views_scroller)
        self.select_section(SECTIONS[0])

    @property
    def sections(self) -> tuple[str, ...]:
        return SECTIONS

    @property
    def section_buttons(self) -> dict[str, Gtk.ToggleButton]:
        return self._section_buttons.copy()

    def select_section(self, section: str) -> None:
        if section not in self._section_buttons:
            raise ValueError(f"Unknown analysis section: {section}")
        self._section_buttons[section].set_active(True)

    def set_project_root(self, project_root: Path | None) -> None:
        self._project_root = project_root
        overview_view = self._section_placeholders.get("Overview")
        if hasattr(overview_view, "set_project_root"):
            overview_view.set_project_root(project_root)
        if self.current_section == "Dependency":
            self._dependency_root_dirty = False
            dependency_view = self._section_placeholders.get("Dependency")
            if hasattr(dependency_view, "set_project_root"):
                dependency_view.set_project_root(project_root)
        else:
            self._dependency_root_dirty = True

    def _zoom_current_view(self, method_name: str) -> None:
        view = self._section_placeholders.get(self.current_section)
        zoom_method = getattr(view, method_name, None)
        if callable(zoom_method):
            zoom_method()

    def _update_zoom_controls(self) -> None:
        view = self._section_placeholders.get(self.current_section)
        can_zoom = callable(getattr(view, "zoom_in", None)) and callable(
            getattr(view, "zoom_out", None)
        )
        self.zoom_in_button.set_sensitive(can_zoom)
        self.zoom_out_button.set_sensitive(can_zoom)

    def set_source(
        self,
        source: str | None,
        file_path: Path | None,
        language: str | None = None,
    ) -> None:
        self.source_text = source
        self.source_file_path = file_path
        self._pending_source = (source, file_path, language)
        self._deferred_sections.clear()

        line_count = len(source.splitlines()) if source else 0
        language_id = (language or "").lower()
        c_family = language_id in {"c", "cpp", "c++", "asm", "gas"}
        self._large_source_deferred = bool(
            source
            and not c_family
            and (line_count > 1000 or len(source.encode("utf-8", errors="replace")) > 100_000)
        )

        ast_view = self._section_placeholders["AST"]
        if isinstance(ast_view, ASTView):
            ast_view.set_source(source, file_path, language)

        if self._large_source_deferred:
            for section in (
                "Overview",
                "Flowchart",
                "Call Graph",
                "Var Flow",
                "Complexity",
                "Dependency",
            ):
                self._deferred_sections.add(section)
            for section in ("Overview", "Flowchart", "Call Graph", "Var Flow", "Complexity"):
                view = self._section_placeholders.get(section)
                clear_source = getattr(view, "set_source", None)
                if callable(clear_source):
                    clear_source(None, None, language)
            return

        overview_view = self._section_placeholders["Overview"]
        if isinstance(overview_view, OverviewView):
            overview_view.set_source(source, file_path, language)

        flowchart_view = self._section_placeholders["Flowchart"]
        if hasattr(flowchart_view, "set_source"):
            flowchart_view.set_source(source, file_path, language)

        call_graph_view = self._section_placeholders["Call Graph"]
        if isinstance(call_graph_view, CallGraphView):
            call_graph_view.set_source(source, file_path, language)

        variable_flow_view = self._section_placeholders["Var Flow"]
        if isinstance(variable_flow_view, VariableFlowView):
            variable_flow_view.set_source(source, file_path, language)

        complexity_view = self._section_placeholders["Complexity"]
        if isinstance(complexity_view, ComplexityView):
            complexity_view.set_source(source, file_path, language)

        dependency_view = self._section_placeholders["Dependency"]
        if hasattr(dependency_view, "set_project_root"):
            dependency_view.set_project_root(self._project_root)

    def _on_section_toggled(
        self, button: Gtk.ToggleButton, section: str
    ) -> None:
        if not button.get_active():
            return
        self.current_section = section
        self.views.set_visible_child(self._section_placeholders[section])
        if section == "Space":
            self.views_scroller.set_policy(
                Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER
            )
            self.views_scroller.get_vadjustment().set_value(0)
        else:
            self.views_scroller.set_policy(
                Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC
            )
        if section == "Dependency" and self._dependency_root_dirty:
            self._dependency_root_dirty = False
            dependency_view = self._section_placeholders.get("Dependency")
            if hasattr(dependency_view, "set_project_root"):
                dependency_view.set_project_root(self._project_root)
        self._activate_deferred_section(section)
        self._update_zoom_controls()

    def _activate_deferred_section(self, section: str) -> None:
        if not self._large_source_deferred or section not in self._deferred_sections:
            return
        if self._pending_source is None:
            return
        source, file_path, language = self._pending_source
        view = self._section_placeholders.get(section)

        if (
            section in {"Overview", "Flowchart", "Call Graph", "Var Flow", "Complexity"}
            and hasattr(view, "set_source")
        ):
            view.set_source(source, file_path, language)

        self._deferred_sections.discard(section)
