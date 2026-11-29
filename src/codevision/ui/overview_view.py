from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from ..analysis.overview_analyzer import OverviewAnalyzer
from ..model import ASTNode
from ..model.overview_result import ComplexityFunction, OverviewResult, SymbolInfo
from ..model.source_location import SourceLocation


class OverviewView(Gtk.Box):
    """Real source-analysis dashboard for the Analysis Panel."""

    def __init__(
        self,
        on_source_navigate: Callable[[ASTNode], None] | None = None,
    ) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add_css_class("overview-view")
        self.set_name("overview-view")
        self.set_hexpand(True)
        self.set_vexpand(True)
        self._on_source_navigate = on_source_navigate
        self._analyzer = OverviewAnalyzer()
        self._source: str | None = None
        self._file_path: Path | None = None
        self._language: str | None = None
        self._project_root: Path | None = None
        self._cached_dependency_root: Path | None = None
        self._cached_dependency_report = None
        self._result: OverviewResult | None = None

        self.header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        self.header.add_css_class("overview-header")
        self.header.set_hexpand(True)

        title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        title_box.set_hexpand(True)
        title_box.add_css_class("overview-header-copy")
        self.title = Gtk.Label(label="Code Overview")
        self.title.add_css_class("overview-title")
        self.title.set_halign(Gtk.Align.START)
        title_box.append(self.title)
        self.subtitle = Gtk.Label(label="A structural and analytical summary of your source code.")
        self.subtitle.add_css_class("overview-subtitle")
        self.subtitle.set_halign(Gtk.Align.START)
        title_box.append(self.subtitle)
        self.source_label = Gtk.Label(label="No source selected")
        self.source_label.add_css_class("overview-source-label")
        self.source_label.set_halign(Gtk.Align.START)
        title_box.append(self.source_label)
        self.header.append(title_box)

        status_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        status_box.add_css_class("overview-header-status")
        self.status_badge = Gtk.Label(label="No Source Selected")
        self.status_badge.add_css_class("overview-status")
        status_box.append(self.status_badge)
        self.language_label = Gtk.Label(label="—")
        self.language_label.add_css_class("overview-language")
        status_box.append(self.language_label)
        self.header.append(status_box)
        self.append(self.header)

        self.metrics_grid = Gtk.Grid()
        self.metrics_grid.add_css_class("overview-metrics-grid")
        self.metrics_grid.set_column_homogeneous(True)
        self.metrics_grid.set_column_spacing(8)
        self.metrics_grid.set_row_spacing(8)
        self.metrics_grid.set_hexpand(True)
        self.append(self.metrics_grid)

        self.sections = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.sections.add_css_class("overview-sections")
        self.sections.set_hexpand(True)
        self.append(self.sections)

        self.empty_state = Gtk.Label()
        self.empty_state.add_css_class("overview-empty-state")
        self.empty_state.set_wrap(True)
        self.empty_state.set_halign(Gtk.Align.CENTER)
        self.empty_state.set_valign(Gtk.Align.CENTER)
        self.empty_state.set_vexpand(True)

        self.set_source(None, None)

    def set_project_root(self, project_root: Path | None) -> None:
        if project_root != self._project_root:
            self._cached_dependency_root = None
            self._cached_dependency_report = None
        self._project_root = project_root
        if self._source is not None:
            self.set_source(self._source, self._file_path, self._language)

    def set_source(self, source: str | None, file_path: Path | None, language: str | None = None) -> None:
        self._source = source
        self._file_path = file_path
        self._language = language

        if source is None or not source.strip():
            self._result = None
            self.status_badge.set_text("No Source Selected")
            self.status_badge.set_tooltip_text("Open a source file to begin analysis")
            self.language_label.set_text("—")
            self.source_label.set_text("No source selected")
            self._render_empty(
                "No Source Available",
                "Open a source file to generate its code overview and analysis summary.",
            )
            return

        name = file_path.name if file_path is not None else "Untitled source"
        path = str(file_path) if file_path is not None else "Unsaved source"
        self.source_label.set_text(f"{name}  ·  {path}")
        self.status_badge.set_text("Analyzing")
        self.language_label.set_text(language or "unknown")

        dependency_report = None
        if self._project_root is not None:
            if self._cached_dependency_root != self._project_root:
                try:
                    self._cached_dependency_report = self._analyzer._dependency.analyze(
                        self._project_root
                    )
                    self._cached_dependency_root = self._project_root
                except (OSError, RuntimeError, ValueError, TypeError):
                    self._cached_dependency_report = None
                    self._cached_dependency_root = self._project_root
            dependency_report = self._cached_dependency_report

        try:
            self._result = self._analyzer.analyze(
                source,
                file_path=file_path,
                language=language,
                project_root=self._project_root,
                dependency_report=dependency_report,
            )
        except Exception as error:
            self.status_badge.set_text("Analysis Error")
            self._render_empty("Analysis Error", str(error))
            return

        self.status_badge.set_text(self._result.status)
        self.language_label.set_text(self._result.source.language or "unknown")
        self._render_result(self._result)

    def update_result(self, result: OverviewResult) -> None:
        """Render a precomputed result, useful for shared pipeline integration."""
        self._result = result
        self.status_badge.set_text(result.status)
        self.language_label.set_text(result.source.language or "unknown")
        self.source_label.set_text(result.source.path or result.source.name)
        self._render_result(result)

    def refresh(self) -> None:
        self.set_source(self._source, self._file_path, self._language)

    def _render_empty(self, title: str, description: str) -> None:
        self.metrics_grid.set_visible(False)
        self.sections.set_visible(False)
        self.empty_state.set_text(f"{title}\n{description}")
        if self.empty_state.get_parent() is None:
            self.append(self.empty_state)

    def _clear_container(self, widget: Gtk.Box | Gtk.Grid) -> None:
        child = widget.get_first_child()
        while child is not None:
            next_child = child.get_next_sibling()
            widget.remove(child)
            child = next_child

    def _render_result(self, result: OverviewResult) -> None:
        if self.empty_state.get_parent() is self:
            self.remove(self.empty_state)
        self.metrics_grid.set_visible(True)
        self.sections.set_visible(True)
        self._clear_container(self.metrics_grid)
        self._clear_container(self.sections)

        cards = (
            ("Lines of Code", str(result.metrics.total_lines), self._lines_caption(result)),
            ("Functions", str(result.metrics.functions), self._function_caption(result)),
            ("Classes", str(result.metrics.classes), self._class_caption(result)),
            ("Imports", str(result.metrics.imports), "Recognized import statements"),
            ("Complexity", self._complexity_value(result), self._complexity_caption(result)),
        )
        for index, (title, value, caption) in enumerate(cards):
            card = self._metric_card(title, value, caption)
            self.metrics_grid.attach(card, index % 5, 0, 1, 1)

        if result.errors:
            self.sections.append(self._section(
                "Analysis Notices",
                "\n".join(result.errors),
                "overview-section-unavailable",
            ))

        self.sections.append(self._code_structure_section(result))
        if result.complexity.available:
            self.sections.append(self._complexity_section(result))
        else:
            self.sections.append(self._section("Complexity Overview", "Complexity information is unavailable for this source.", "overview-section-unavailable"))
        self.sections.append(self._relationships_section(result))
        self.sections.append(self._findings_section(result))

    def _metric_card(self, title: str, value: str, caption: str) -> Gtk.Box:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        card.add_css_class("overview-metric-card")
        card.set_hexpand(True)
        label = Gtk.Label(label=title)
        label.add_css_class("overview-metric-label")
        label.set_halign(Gtk.Align.START)
        card.append(label)
        number = Gtk.Label(label=value)
        number.add_css_class("overview-metric-value")
        number.set_halign(Gtk.Align.START)
        card.append(number)
        detail = Gtk.Label(label=caption)
        detail.add_css_class("overview-metric-caption")
        detail.set_halign(Gtk.Align.START)
        detail.set_wrap(True)
        card.append(detail)
        return card

    @staticmethod
    def _lines_caption(result: OverviewResult) -> str:
        if result.metrics.code_lines is None:
            return "Parser did not provide a code-line count"
        return f"{result.metrics.code_lines} code lines"

    @staticmethod
    def _function_caption(result: OverviewResult) -> str:
        if result.metrics.methods:
            return f"Includes {result.metrics.methods} method(s)"
        return "Top-level and nested functions"

    @staticmethod
    def _class_caption(result: OverviewResult) -> str:
        return f"{result.metrics.classes} class or type declarations"

    @staticmethod
    def _complexity_value(result: OverviewResult) -> str:
        if not result.complexity.available:
            return "—"
        if result.complexity.average is None:
            return "—"
        return f"{result.complexity.average:.1f}"

    @staticmethod
    def _complexity_caption(result: OverviewResult) -> str:
        if not result.complexity.available:
            return "Analyzer unavailable"
        if result.complexity.highest is None:
            return "No functions analyzed"
        return f"Average · max {result.complexity.highest}"

    def _section(self, title: str, body: str, css_class: str = "") -> Gtk.Box:
        section = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        section.add_css_class("overview-section")
        if css_class:
            section.add_css_class(css_class)
        heading = Gtk.Label(label=title)
        heading.add_css_class("overview-section-title")
        heading.set_halign(Gtk.Align.START)
        section.append(heading)
        label = Gtk.Label(label=body)
        label.add_css_class("overview-section-copy")
        label.set_halign(Gtk.Align.START)
        label.set_wrap(True)
        section.append(label)
        return section

    def _code_structure_section(self, result: OverviewResult) -> Gtk.Box:
        section = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        section.add_css_class("overview-section")
        heading = Gtk.Label(label="Code Structure")
        heading.add_css_class("overview-section-title")
        heading.set_halign(Gtk.Align.START)
        section.append(heading)

        stats = Gtk.FlowBox()
        stats.add_css_class("overview-structure-stats")
        stats.set_homogeneous(True)
        stats.set_min_children_per_line(2)
        stats.set_max_children_per_line(6)
        stats.set_selection_mode(Gtk.SelectionMode.NONE)
        for label, value in (
            ("Modules", result.structure.modules),
            ("Classes", result.structure.classes),
            ("Functions", result.structure.functions),
            ("Methods", result.structure.methods),
            ("Imports", result.structure.imports),
            ("Top-level", result.structure.top_level_declarations),
        ):
            stats.append(self._stat_chip(label, value))
        section.append(stats)

        if result.structure.symbols:
            table = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            table.add_css_class("overview-symbol-table")
            table.append(self._symbol_header())
            for index, symbol in enumerate(result.structure.symbols):
                table.append(self._symbol_row(symbol, index < 5))
            section.append(table)
        else:
            label = Gtk.Label(label="No important symbols detected.")
            label.add_css_class("overview-section-copy")
            label.set_halign(Gtk.Align.START)
            section.append(label)
        return section

    @staticmethod
    def _stat_chip(label: str, value: int | str) -> Gtk.Box:
        chip = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        chip.add_css_class("overview-stat-chip")
        number = Gtk.Label(label=str(value))
        number.add_css_class("overview-stat-value")
        chip.append(number)
        name = Gtk.Label(label=label)
        name.add_css_class("overview-stat-label")
        chip.append(name)
        return chip

    def _symbol_header(self) -> Gtk.Box:
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        row.add_css_class("overview-symbol-row-header")
        for label, width_class in (("Symbol", "overview-symbol-name"), ("Type", "overview-symbol-type"), ("Location", "overview-symbol-location")):
            item = Gtk.Label(label=label)
            item.add_css_class(width_class)
            item.set_halign(Gtk.Align.START)
            row.append(item)
        return row

    def _symbol_row(self, symbol: SymbolInfo, visible: bool) -> Gtk.Widget:
        row = Gtk.Button()
        row.add_css_class("overview-symbol-row")
        row.set_sensitive(bool(self._on_source_navigate) and visible)
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        name = Gtk.Label(label=symbol.name)
        name.add_css_class("overview-symbol-name")
        name.set_halign(Gtk.Align.START)
        box.append(name)
        kind = Gtk.Label(label=symbol.symbol_type)
        kind.add_css_class("overview-symbol-type")
        kind.set_halign(Gtk.Align.START)
        box.append(kind)
        location = Gtk.Label(label=f"Line {symbol.line}")
        location.add_css_class("overview-symbol-location")
        location.set_halign(Gtk.Align.START)
        box.append(location)
        row.set_child(box)
        row.connect("clicked", lambda _button, item=symbol: self._navigate(item.line, item.column))
        return row

    def _complexity_section(self, result: OverviewResult) -> Gtk.Box:
        section = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        section.add_css_class("overview-section")
        heading = Gtk.Label(label="Complexity Overview")
        heading.add_css_class("overview-section-title")
        heading.set_halign(Gtk.Align.START)
        section.append(heading)

        summary = Gtk.FlowBox()
        summary.add_css_class("overview-complexity-summary")
        summary.set_homogeneous(True)
        summary.set_selection_mode(Gtk.SelectionMode.NONE)
        summary.set_max_children_per_line(4)
        for label, value in (
            ("Average", f"{result.complexity.average:.1f}" if result.complexity.average is not None else "—"),
            ("Highest", str(result.complexity.highest) if result.complexity.highest is not None else "—"),
            ("Functions", str(result.complexity.total_functions)),
        ):
            summary.append(self._stat_chip(label, value))
        section.append(summary)

        distribution = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        distribution.add_css_class("overview-complexity-distribution")
        total = max(1, sum(result.complexity.distribution.values()))
        for category in ("low", "moderate", "high"):
            count = result.complexity.distribution.get(category, 0)
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            label = Gtk.Label(label=category.title())
            label.add_css_class("overview-distribution-label")
            label.set_size_request(70, -1)
            row.append(label)
            bar = Gtk.LevelBar()
            bar.add_css_class(f"overview-risk-{category.replace(' ', '-')}")
            bar.set_min_value(0)
            bar.set_max_value(total)
            bar.set_value(count)
            bar.set_hexpand(True)
            row.append(bar)
            count_label = Gtk.Label(label=str(count))
            count_label.add_css_class("overview-distribution-count")
            row.append(count_label)
            distribution.append(row)
        section.append(distribution)

        if result.complexity.hotspots:
            hotspot_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            hotspot_box.add_css_class("overview-hotspot-list")
            for item in result.complexity.hotspots[:5]:
                hotspot_box.append(self._hotspot_row(item))
            section.append(hotspot_box)
        return section

    def _hotspot_row(self, item: ComplexityFunction) -> Gtk.Widget:
        row = Gtk.Button()
        row.add_css_class("overview-hotspot-row")
        row.set_sensitive(self._on_source_navigate is not None)
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        name = Gtk.Label(label=item.name)
        name.set_hexpand(True)
        name.set_halign(Gtk.Align.START)
        name.add_css_class("overview-hotspot-name")
        box.append(name)
        score = Gtk.Label(label=str(item.cyclomatic))
        score.add_css_class("overview-hotspot-score")
        box.append(score)
        line = Gtk.Label(label=f"Line {item.line}")
        line.add_css_class("overview-hotspot-line")
        box.append(line)
        row.set_child(box)
        row.connect("clicked", lambda _button, line=item.line: self._navigate(line, 1))
        return row

    def _relationships_section(self, result: OverviewResult) -> Gtk.Box:
        section = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        section.add_css_class("overview-section")
        heading = Gtk.Label(label="Program Relationships")
        heading.add_css_class("overview-section-title")
        heading.set_halign(Gtk.Align.START)
        section.append(heading)

        grid = Gtk.Grid()
        grid.add_css_class("overview-relationship-grid")
        grid.set_column_homogeneous(True)
        grid.set_column_spacing(8)
        grid.set_hexpand(True)

        call_text = "Call graph unavailable"
        if result.call_graph.available:
            call_text = f"{result.call_graph.nodes} nodes · {result.call_graph.edges} relationships"
        call_card = self._relationship_card("Call Graph", call_text)
        if result.call_graph.entry_points:
            call_card.append(self._relationship_detail("Entry points", ", ".join(result.call_graph.entry_points[:3])))
        if result.call_graph.most_connected:
            names = ", ".join(name for name, _ in result.call_graph.most_connected[:3])
            call_card.append(self._relationship_detail("Most connected", names))
        grid.attach(call_card, 0, 0, 1, 1)

        dep_text = "Dependency analysis unavailable"
        dep_card = self._relationship_card("Dependencies", dep_text)
        if result.dependencies.available:
            dep_text = f"{result.dependencies.nodes} nodes · {result.dependencies.relationships} relationships"
            dep_card = self._relationship_card("Dependencies", dep_text)
            dep_card.append(self._relationship_detail("Internal", str(result.dependencies.internal)))
            dep_card.append(self._relationship_detail("External", str(result.dependencies.external)))
            dep_card.append(self._relationship_detail("Stdlib", str(result.dependencies.stdlib)))
        grid.attach(dep_card, 1, 0, 1, 1)
        section.append(grid)
        return section

    @staticmethod
    def _relationship_card(title: str, value: str) -> Gtk.Box:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        card.add_css_class("overview-relationship-card")
        heading = Gtk.Label(label=title)
        heading.add_css_class("overview-relationship-title")
        heading.set_halign(Gtk.Align.START)
        card.append(heading)
        detail = Gtk.Label(label=value)
        detail.add_css_class("overview-relationship-value")
        detail.set_halign(Gtk.Align.START)
        detail.set_wrap(True)
        card.append(detail)
        return card

    @staticmethod
    def _relationship_detail(title: str, value: str) -> Gtk.Box:
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        label = Gtk.Label(label=title)
        label.add_css_class("overview-relationship-detail-label")
        label.set_halign(Gtk.Align.START)
        row.append(label)
        text = Gtk.Label(label=value)
        text.add_css_class("overview-relationship-detail")
        text.set_halign(Gtk.Align.START)
        text.set_hexpand(True)
        text.set_wrap(True)
        row.append(text)
        return row

    def _findings_section(self, result: OverviewResult) -> Gtk.Box:
        section = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        section.add_css_class("overview-section")
        heading = Gtk.Label(label="Key Findings")
        heading.add_css_class("overview-section-title")
        heading.set_halign(Gtk.Align.START)
        section.append(heading)
        if not result.findings:
            label = Gtk.Label(label="No significant structural findings available.")
            label.add_css_class("overview-section-copy")
            label.set_halign(Gtk.Align.START)
            label.set_wrap(True)
            section.append(label)
            return section
        for index, finding in enumerate(result.findings):
            card = Gtk.Button() if finding.line is not None else Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            card.add_css_class("overview-finding-card")
            if finding.line is not None:
                card.set_sensitive(self._on_source_navigate is not None)
                content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            else:
                content = card
            title = Gtk.Label(label=finding.title)
            title.add_css_class("overview-finding-title")
            title.set_halign(Gtk.Align.START)
            content.append(title)
            text = Gtk.Label(label=finding.explanation)
            text.add_css_class("overview-finding-copy")
            text.set_halign(Gtk.Align.START)
            text.set_wrap(True)
            content.append(text)
            if finding.line is not None:
                location = Gtk.Label(label=f"Line {finding.line}")
                location.add_css_class("overview-finding-location")
                location.set_halign(Gtk.Align.START)
                content.append(location)
                card.set_child(content)
                card.connect("clicked", lambda _button, line=finding.line: self._navigate(line, 1))
            section.append(card)
        return section

    def _navigate(self, line: int, column: int) -> None:
        if self._on_source_navigate is None:
            return
        location = SourceLocation(
            start_line=line,
            start_column=column,
            end_line=line,
            end_column=column,
            start_byte=0,
            end_byte=0,
        )
        node = ASTNode(
            node_id="overview-navigation",
            node_type="overview_symbol",
            display_name="Overview symbol",
            source_text="",
            location=location,
        )
        self._on_source_navigate(node)


__all__ = ["OverviewView"]
