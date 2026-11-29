from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True, slots=True)
class SourceMetadata:
    name: str = "Untitled source"
    path: str = ""
    file_path: Path | None = None
    language: str = "unknown"


@dataclass(frozen=True, slots=True)
class CodeMetrics:
    total_lines: int = 0
    code_lines: int | None = None
    functions: int = 0
    methods: int = 0
    classes: int = 0
    imports: int = 0


@dataclass(frozen=True, slots=True)
class SymbolInfo:
    name: str
    symbol_type: str
    line: int
    column: int = 1
    node_id: str = ""


@dataclass(frozen=True, slots=True)
class CodeStructure:
    modules: int = 0
    classes: int = 0
    functions: int = 0
    methods: int = 0
    imports: int = 0
    top_level_declarations: int = 0
    nested_structures: int = 0
    symbols: tuple[SymbolInfo, ...] = ()


@dataclass(frozen=True, slots=True)
class ComplexityFunction:
    name: str
    line: int
    cyclomatic: int
    risk: str = "low"


@dataclass(frozen=True, slots=True)
class ComplexitySummary:
    available: bool = False
    average: float | None = None
    highest: int | None = None
    total_functions: int = 0
    distribution: dict[str, int] = field(default_factory=dict)
    hotspots: tuple[ComplexityFunction, ...] = ()


@dataclass(frozen=True, slots=True)
class CallGraphSummary:
    available: bool = False
    nodes: int = 0
    edges: int = 0
    entry_points: tuple[str, ...] = ()
    most_connected: tuple[tuple[str, int], ...] = ()


@dataclass(frozen=True, slots=True)
class DependencySummary:
    available: bool = False
    nodes: int = 0
    relationships: int = 0
    internal: int = 0
    external: int = 0
    stdlib: int = 0
    unresolved: int = 0
    cycles: int = 0


@dataclass(frozen=True, slots=True)
class KeyFinding:
    title: str
    explanation: str
    line: int | None = None
    severity: str = "info"


@dataclass(frozen=True, slots=True)
class OverviewResult:
    source: SourceMetadata = field(default_factory=SourceMetadata)
    status: str = "No Source Selected"
    metrics: CodeMetrics = field(default_factory=CodeMetrics)
    structure: CodeStructure = field(default_factory=CodeStructure)
    complexity: ComplexitySummary = field(default_factory=ComplexitySummary)
    call_graph: CallGraphSummary = field(default_factory=CallGraphSummary)
    dependencies: DependencySummary = field(default_factory=DependencySummary)
    findings: tuple[KeyFinding, ...] = ()
    ast_available: bool = False
    errors: tuple[str, ...] = ()


__all__ = [
    "SourceMetadata",
    "CodeMetrics",
    "SymbolInfo",
    "CodeStructure",
    "ComplexityFunction",
    "ComplexitySummary",
    "CallGraphSummary",
    "DependencySummary",
    "KeyFinding",
    "OverviewResult",
]
