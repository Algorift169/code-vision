from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

from ..complexity import ComplexityAnalyzer, ComplexityReport
from ..dependencies.dependency_analyzer import DependencyAnalyzer, DependencyReport
from ..graphs import CallGraph, CallGraphBuilder
from ..model import ASTNode, ASTResult
from ..model.overview_result import (
    CallGraphSummary,
    CodeMetrics,
    CodeStructure,
    ComplexityFunction,
    ComplexitySummary,
    DependencySummary,
    KeyFinding,
    OverviewResult,
    SourceMetadata,
    SymbolInfo,
)
from ..parser import SourceParser


class OverviewAnalyzer:
    """Aggregate existing analysis results for the Overview dashboard."""

    _FUNCTION_TYPES = {
        "function_definition", "function_declaration", "method_definition",
        "method_declaration", "constructor_declaration", "label_definition",
        "lambda_expression",
    }
    _CLASS_TYPES = {
        "class_definition", "class_declaration", "class_specifier",
        "struct_specifier", "enum_specifier", "impl_item", "object_definition",
    }
    _IMPORT_TYPES = {
        "import_statement", "import_from_statement", "use_declaration",
        "preproc_include", "import_declaration", "using_directive",
    }

    def __init__(
        self,
        complexity_analyzer: ComplexityAnalyzer | None = None,
        call_graph_builder: CallGraphBuilder | None = None,
        dependency_analyzer: DependencyAnalyzer | None = None,
    ) -> None:
        self._parser = SourceParser()
        self._complexity = complexity_analyzer or ComplexityAnalyzer()
        self._call_graph_builder = call_graph_builder or CallGraphBuilder()
        self._dependency = dependency_analyzer or DependencyAnalyzer()

    def analyze(
        self,
        source: str | None,
        file_path: Path | None = None,
        language: str | None = None,
        project_root: Path | None = None,
        ast_result: ASTResult | None = None,
        complexity_report: ComplexityReport | None = None,
        call_graph: CallGraph | None = None,
        dependency_report: DependencyReport | None = None,
        status: str | None = None,
    ) -> OverviewResult:
        normalized_path = Path(file_path).expanduser().resolve() if file_path is not None else None
        source_name = normalized_path.name if normalized_path is not None else "Untitled source"
        source_metadata = SourceMetadata(
            name=source_name,
            path=str(normalized_path) if normalized_path is not None else "",
            file_path=normalized_path,
            language=language or "unknown",
        )

        if source is None or not source.strip():
            return OverviewResult(source=source_metadata, status=status or "No Source Selected")

        errors: list[str] = []
        ast_available = False
        try:
            ast_result = ast_result or self._parser.parse(source, language=language, file_path=normalized_path)
            ast_available = True
        except (RuntimeError, ValueError, TypeError) as error:
            errors.append(str(error))

        nodes = tuple(ast_result.root.walk()) if ast_result is not None else ()
        function_nodes = [node for node in nodes if node.node_type in self._FUNCTION_TYPES]
        class_nodes = [node for node in nodes if node.node_type in self._CLASS_TYPES]
        import_nodes = [node for node in nodes if node.node_type in self._IMPORT_TYPES]

        method_nodes = [
            node for node in function_nodes
            if self._is_method(node, nodes)
        ]
        methods = len(method_nodes)
        import_count = max(len(import_nodes), self._count_import_statements(source, language))

        total_lines = len(source.splitlines())
        code_lines = self._count_code_lines(source)
        metrics = CodeMetrics(
            total_lines=total_lines,
            code_lines=code_lines,
            functions=len(function_nodes),
            methods=methods,
            classes=len(class_nodes),
            imports=import_count,
        )

        symbols = self._symbols(nodes, function_nodes, class_nodes)
        top_level = 0
        if ast_result is not None:
            top_level = sum(1 for node in ast_result.root.children if node.node_type not in {"comment", "newline"})
        nested_types = self._FUNCTION_TYPES | self._CLASS_TYPES
        nested = sum(1 for node in nodes if node.node_type in nested_types)
        structure = CodeStructure(
            modules=1 if ast_result is not None else 0,
            classes=len(class_nodes),
            functions=len(function_nodes),
            methods=methods,
            imports=import_count,
            top_level_declarations=top_level,
            nested_structures=max(0, nested - top_level),
            symbols=symbols,
        )

        complexity_summary = self._complexity_summary(source, ast_result, complexity_report)
        if ast_result is None and complexity_report is None:
            complexity_summary = ComplexitySummary()
        elif complexity_report is None and ast_result is not None:
            try:
                report = self._complexity._from_result(ast_result, source)
                complexity_summary = self._complexity_summary(source, ast_result, report)
            except (AttributeError, RuntimeError, ValueError, TypeError) as error:
                errors.append(f"Complexity analysis unavailable: {error}")

        call_summary = self._call_graph_summary(ast_result, call_graph)

        dependency_summary = DependencySummary()
        if dependency_report is not None:
            dependency_summary = self._dependency_summary(dependency_report)
        elif project_root is not None:
            try:
                report = self._dependency.analyze(project_root)
                dependency_summary = self._dependency_summary(report)
            except (OSError, RuntimeError, ValueError, TypeError) as error:
                errors.append(f"Dependency analysis unavailable: {error}")

        findings = self._findings(
            ast_result,
            metrics,
            class_nodes,
            complexity_summary,
        )

        if errors:
            overview_status = status or "Analysis Error"
        elif ast_available:
            overview_status = status or "Analysis Ready"
        else:
            overview_status = status or "Analysis Error"

        return OverviewResult(
            source=source_metadata,
            status=overview_status,
            metrics=metrics,
            structure=structure,
            complexity=complexity_summary,
            call_graph=call_summary,
            dependencies=dependency_summary,
            findings=findings,
            ast_available=ast_available,
            errors=tuple(errors),
        )

    def _symbols(
        self,
        nodes: tuple[ASTNode, ...],
        function_nodes: list[ASTNode],
        class_nodes: list[ASTNode],
    ) -> tuple[SymbolInfo, ...]:
        selected: list[tuple[int, SymbolInfo]] = []
        for node in function_nodes:
            name = self._node_name(node)
            selected.append((node.location.start_line, SymbolInfo(
                name=name,
                symbol_type="Method" if self._is_method(node, nodes) else "Function",
                line=node.location.start_line,
                column=node.location.start_column,
                node_id=node.node_id,
            )))
        for node in class_nodes:
            name = self._node_name(node)
            selected.append((node.location.start_line, SymbolInfo(
                name=name,
                symbol_type="Class",
                line=node.location.start_line,
                column=node.location.start_column,
                node_id=node.node_id,
            )))
        return tuple(item for _, item in sorted(selected, key=lambda pair: (pair[0], pair[1].name))[:5])

    @classmethod
    def _is_method(cls, node: ASTNode, nodes: tuple[ASTNode, ...]) -> bool:
        if node.node_type in {"method_definition", "method_declaration", "constructor_declaration"}:
            return True
        nodes_by_id = {item.node_id: item for item in nodes}
        parent_id = node.parent_id
        while parent_id is not None:
            parent = nodes_by_id.get(parent_id)
            if parent is None:
                break
            if parent.node_type in cls._CLASS_TYPES:
                return True
            parent_id = parent.parent_id
        return False

    @classmethod
    def _node_name(cls, node: ASTNode) -> str:
        if node.node_type == "label_definition":
            text = node.source_text.strip()
            return text.split(":", 1)[0].strip() or "label"
        name_types = {"identifier", "name", "field_identifier", "property_identifier", "type_identifier"}
        for candidate in node.walk():
            if candidate.node_type in name_types and candidate.source_text.strip():
                return candidate.source_text.strip()
        text = node.source_text.strip()
        if text:
            return text.split("(", 1)[0].split(":", 1)[0].strip()[:80] or node.display_name
        return node.display_name

    @staticmethod
    def _count_code_lines(source: str) -> int:
        count = 0
        block_comment = False
        for line in source.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            if block_comment:
                if "*/" in stripped:
                    block_comment = False
                continue
            if stripped.startswith(("//", "#", "/*", "*", "<!--")):
                if stripped.startswith("/*") and "*/" not in stripped:
                    block_comment = True
                continue
            count += 1
        return count

    @staticmethod
    def _count_import_statements(source: str, language: str | None) -> int:
        language_id = (language or "").lower()
        patterns: dict[str, re.Pattern[str]] = {
            "python": re.compile(r"^\s*(?:from\s+[\w.]+\s+import\s+.+|import\s+[\w., ]+)", re.MULTILINE),
            "javascript": re.compile(r"(?:^\s*import\b|\brequire\s*\(|\bexport\s+.*\s+from\s+['\"])", re.MULTILINE),
            "typescript": re.compile(r"(?:^\s*import\b|\brequire\s*\(|\bexport\s+.*\s+from\s+['\"])", re.MULTILINE),
            "c": re.compile(r"^\s*#\s*include\b", re.MULTILINE),
            "cpp": re.compile(r"^\s*#\s*include\b", re.MULTILINE),
            "java": re.compile(r"^\s*import\b", re.MULTILINE),
            "csharp": re.compile(r"^\s*using\s+[\w.]+\s*;", re.MULTILINE),
            "rust": re.compile(r"^\s*use\b", re.MULTILINE),
            "go": re.compile(r"^\s*import\b", re.MULTILINE),
        }
        pattern = patterns.get(language_id)
        if pattern is not None:
            return len(pattern.findall(source))
        return len(re.findall(r"^\s*(?:import\b|from\s+\S+\s+import\b|#\s*include\b)", source, re.MULTILINE))

    def _complexity_summary(
        self,
        _source: str,
        ast_result: ASTResult | None,
        report: ComplexityReport | None,
    ) -> ComplexitySummary:
        if report is None:
            return ComplexitySummary()
        functions = tuple(
            ComplexityFunction(
                name=item.name,
                line=item.line,
                cyclomatic=item.cyclomatic,
                risk=item.risk,
            )
            for item in report.hotspots
        )
        if report.functions:
            risk_counts = Counter(item.risk for item in report.functions)
            distribution = {
                category: risk_counts.get(category, 0)
                for category in ("low", "moderate", "high")
                if risk_counts.get(category, 0) > 0
            }
        else:
            distribution = {}
        return ComplexitySummary(
            available=True,
            average=round(report.average_cyclomatic, 1) if report.functions else None,
            highest=report.highest_complexity.cyclomatic if report.highest_complexity else None,
            total_functions=report.total_functions,
            distribution=distribution,
            hotspots=functions,
        )

    def _call_graph_summary(
        self,
        ast_result: ASTResult | None,
        graph: CallGraph | None,
    ) -> CallGraphSummary:
        if graph is None and ast_result is not None:
            try:
                graph = self._call_graph_builder.build(ast_result)
            except (RuntimeError, ValueError, TypeError):
                return CallGraphSummary()
        if graph is None:
            return CallGraphSummary()

        degree: Counter[str] = Counter()
        incoming: Counter[str] = Counter()
        outgoing: Counter[str] = Counter()
        for edge in graph.edges:
            degree[edge.source_id] += 1
            degree[edge.target_id] += 1
            outgoing[edge.source_id] += 1
            incoming[edge.target_id] += 1
        node_by_id = {node.node_id: node for node in graph.nodes}
        entry_ids = [node.node_id for node in graph.nodes if incoming[node.node_id] == 0]
        entry_names = tuple(
            node_by_id[node_id].qualified_name or node_by_id[node_id].name
            for node_id in entry_ids
            if node_id in node_by_id
        )
        if not entry_names:
            entry_names = tuple(
                node.qualified_name or node.name
                for node in graph.nodes
                if outgoing[node.node_id] and not incoming[node.node_id]
            )
        connected = sorted(
            ((node_by_id[node_id].qualified_name or node_by_id[node_id].name, count)
             for node_id, count in degree.items() if node_id in node_by_id),
            key=lambda item: (-item[1], item[0]),
        )[:5]
        return CallGraphSummary(
            available=True,
            nodes=len(graph.nodes),
            edges=len(graph.edges),
            entry_points=entry_names,
            most_connected=tuple(connected),
        )

    @staticmethod
    def _dependency_summary(report: DependencyReport) -> DependencySummary:
        summary = report.summary
        return DependencySummary(
            available=True,
            nodes=len(report.graph.nodes),
            relationships=len(report.graph.edges),
            internal=int(summary.get("internal_edges", 0)),
            external=int(summary.get("external_edges", 0)),
            stdlib=int(summary.get("stdlib_edges", 0)),
            unresolved=int(summary.get("unresolved_edges", 0)),
            cycles=int(summary.get("cycle_count", 0)),
        )

    def _findings(
        self,
        ast_result: ASTResult | None,
        metrics: CodeMetrics,
        class_nodes: list[ASTNode],
        complexity: ComplexitySummary,
    ) -> tuple[KeyFinding, ...]:
        findings: list[KeyFinding] = []
        if ast_result is not None and ast_result.syntax_error_count:
            findings.append(KeyFinding(
                title="Syntax issues detected",
                explanation=f"The parser found {ast_result.syntax_error_count} syntax error or missing node.",
                severity="warning",
            ))
        high_complexity = [item for item in complexity.hotspots if item.risk == "high"]
        if high_complexity:
            item = high_complexity[0]
            findings.append(KeyFinding(
                title="High-complexity function",
                explanation=f"{item.name} has cyclomatic complexity {item.cyclomatic}, which the existing complexity analyzer classifies as high.",
                line=item.line,
                severity="high",
            ))
        if metrics.imports == 0:
            findings.append(KeyFinding(
                title="No imports detected",
                explanation="The analyzed source contains no import, include, or using statements recognized by the existing language rules.",
                severity="info",
            ))
        if metrics.functions >= 10:
            findings.append(KeyFinding(
                title="Large function set",
                explanation=f"The source contains {metrics.functions} function-like declarations.",
                severity="info",
            ))
        if class_nodes:
            largest = max(class_nodes, key=lambda node: sum(1 for item in node.walk() if item.node_type in self._FUNCTION_TYPES), default=None)
            if largest is not None:
                method_count = sum(1 for item in largest.walk() if item.node_type in self._FUNCTION_TYPES)
                if method_count >= 5:
                    findings.append(KeyFinding(
                        title="Class with many methods",
                        explanation=f"{self._node_name(largest)} contains {method_count} function-like methods or declarations.",
                        line=largest.location.start_line,
                        severity="info",
                    ))
        return tuple(findings[:8])


__all__ = ["OverviewAnalyzer"]
