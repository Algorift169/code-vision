from pathlib import Path

from codevision.analysis.overview_analyzer import OverviewAnalyzer
from codevision.complexity import ComplexityReport, FunctionComplexity
from codevision.model import ASTNode, ASTResult, SourceLocation


def _node(node_id: str, node_type: str, name: str, line: int, parent_id: str | None = None) -> ASTNode:
    return ASTNode(
        node_id=node_id,
        node_type=node_type,
        display_name=name,
        source_text=name,
        location=SourceLocation(line, 1, line, len(name) + 1, 0, len(name)),
        parent_id=parent_id,
    )


def _ast_result(nodes: tuple[ASTNode, ...]) -> ASTResult:
    root = _node("root", "module", "module", 1)
    root.children = list(nodes)
    for node in nodes:
        node.parent_id = root.node_id
    return ASTResult(root, "python", None, len(nodes) + 1, 2, 0.1, 0)


def test_overview_counts_structure_and_preserves_locations() -> None:
    nodes = (
        _node("f1", "function_definition", "main", 3),
        _node("c1", "class_definition", "Database", 8),
        _node("m1", "method_definition", "connect", 12, "c1"),
        _node("i1", "import_statement", "import os", 1),
    )
    ast = _ast_result(nodes)

    result = OverviewAnalyzer().analyze(
        "import os\ndef main():\n    pass\n\nclass Database:\n    pass\n",
        Path("main.py"),
        "python",
        ast_result=ast,
    )

    assert result.metrics.total_lines == 6
    assert result.metrics.imports == 1
    assert result.metrics.functions == 2
    assert result.metrics.methods == 1
    assert result.metrics.classes == 1
    assert result.structure.symbols
    assert {item.name for item in result.structure.symbols} >= {"main", "Database", "connect"}


def test_overview_reuses_complexity_report() -> None:
    ast = _ast_result((_node("f1", "function_definition", "busy", 4),))
    report = ComplexityReport(
        file_path=Path("busy.py"),
        language="python",
        functions=[FunctionComplexity(name="busy", line=4, cyclomatic=12, risk="high")],
        average_cyclomatic=12.0,
        hotspots=[FunctionComplexity(name="busy", line=4, cyclomatic=12, risk="high")],
    )

    result = OverviewAnalyzer().analyze(
        "def busy():\n    pass\n",
        Path("busy.py"),
        "python",
        ast_result=ast,
        complexity_report=report,
    )

    assert result.complexity.available
    assert result.complexity.average == 12.0
    assert result.complexity.highest == 12
    assert result.complexity.hotspots[0].line == 4
    assert result.findings[0].title in {"High-complexity function", "No imports detected"}


def test_empty_and_missing_data_states() -> None:
    result = OverviewAnalyzer().analyze(None, Path("missing.py"), "python")
    assert result.status == "No Source Selected"
    assert result.metrics.total_lines == 0
    assert not result.ast_available

    result = OverviewAnalyzer().analyze("", Path("empty.py"), "python")
    assert result.status == "No Source Selected"


def test_source_location_is_preserved_in_findings_and_symbols() -> None:
    ast = _ast_result((_node("f1", "function_definition", "danger", 27),))
    report = ComplexityReport(
        file_path=Path("sample.py"),
        language="python",
        functions=[FunctionComplexity(name="danger", line=27, cyclomatic=11, risk="high")],
        hotspots=[FunctionComplexity(name="danger", line=27, cyclomatic=11, risk="high")],
        average_cyclomatic=11.0,
    )

    result = OverviewAnalyzer().analyze(
        "def danger():\n    pass\n",
        Path("sample.py"),
        "python",
        ast_result=ast,
        complexity_report=report,
    )

    symbol = next(item for item in result.structure.symbols if item.name == "danger")
    finding = next(item for item in result.findings if item.line is not None)
    assert symbol.line == 27
    assert finding.line == 27
