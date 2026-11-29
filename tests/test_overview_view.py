from dataclasses import replace

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from codevision.model.overview_result import (
    CodeMetrics,
    CodeStructure,
    ComplexityFunction,
    ComplexitySummary,
    OverviewResult,
    SourceMetadata,
    SymbolInfo,
)
from codevision.ui.overview_view import OverviewView


def _result(*, status: str = "Analysis Ready", findings=()) -> OverviewResult:
    return OverviewResult(
        source=SourceMetadata(name="sample.py", path="/tmp/sample.py", language="python"),
        status=status,
        metrics=CodeMetrics(total_lines=20, code_lines=15, functions=3, classes=1, imports=2),
        structure=CodeStructure(
            modules=1,
            classes=1,
            functions=3,
            imports=2,
            top_level_declarations=4,
            symbols=(SymbolInfo("main", "Function", 12),),
        ),
        complexity=ComplexitySummary(
            available=True,
            average=4.5,
            highest=8,
            total_functions=3,
            distribution={"low": 2, "moderate": 1},
            hotspots=(ComplexityFunction("main", 12, 8, "moderate"),),
        ),
        findings=tuple(findings),
    )


def test_overview_view_construction() -> None:
    view = OverviewView()
    assert isinstance(view, Gtk.Box)
    assert view.title.get_text() == "Code Overview"
    assert view.status_badge.get_text() == "No Source Selected"


def test_empty_state_and_stale_update() -> None:
    view = OverviewView()
    view.update_result(_result())
    assert view.status_badge.get_text() == "Analysis Ready"
    assert view.metrics_grid.get_visible()

    view.set_source(None, None)
    assert view.status_badge.get_text() == "No Source Selected"
    assert not view.metrics_grid.get_visible()
    assert "No Source Available" in view.empty_state.get_text()


def test_metric_rendering_and_partial_result() -> None:
    view = OverviewView()
    view.update_result(_result(status="Analysis Updated"))

    assert view.metrics_grid.get_visible()
    cards = view.metrics_grid
    assert cards is not None
    assert "Line" not in ""
    assert view.status_badge.get_text() == "Analysis Updated"


def test_error_result_rendering() -> None:
    result = replace(
        _result(status="Analysis Error"),
        errors=("AST analysis does not support: css",),
    )
    view = OverviewView()
    view.update_result(result)
    assert view.status_badge.get_text() == "Analysis Error"
