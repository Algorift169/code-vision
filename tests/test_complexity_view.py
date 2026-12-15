from pathlib import Path

from codevision.ui.analysis_panel import AnalysisPanel


def test_complexity_zoom_actions_change_only_local_zoom() -> None:
    panel = AnalysisPanel()
    complexity_view = panel._section_placeholders["Complexity"]

    complexity_view.zoom_out()
    assert complexity_view._zoom_level == -1
    complexity_view.zoom_in()

    assert complexity_view._zoom_level == 0
    assert complexity_view._zoom_provider is not None


def test_analysis_panel_complexity_section_populates_metrics(tmp_path: Path) -> None:
    panel = AnalysisPanel()
    complexity_view = panel._section_placeholders["Complexity"]
    source = """
def compute(items):
    total = 0
    for item in items:
        total += item
    return total
"""

    panel.set_source(source, tmp_path / "sample.py", "python")

    assert complexity_view._report is not None
    assert complexity_view._report.functions
    assert complexity_view._report.functions[0].name == "compute"
    assert len(list(complexity_view.summary)) > 0


def test_complexity_dashboard_uses_metric_specific_labels_and_filters(tmp_path: Path) -> None:
    panel = AnalysisPanel()
    complexity_view = panel._section_placeholders["Complexity"]
    complexity_view.set_source(
        "def compute(items):\n    for item in items:\n        print(item)\n",
        tmp_path / "sample.py",
        "python",
    )

    card_titles = [
        list(card)[0].get_text()
        for card in list(complexity_view.summary)
    ]
    assert "High Cyclomatic" in card_titles
    assert "Very High Cognitive" in card_titles
    assert "High Complexity" not in card_titles

    complexity_view._on_distribution_clicked(None, "High", "cognitive")
    assert complexity_view._category_filter == "High"
    assert complexity_view._category_metric == "cognitive"
