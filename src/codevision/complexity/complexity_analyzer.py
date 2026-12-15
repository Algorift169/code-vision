from __future__ import annotations

from pathlib import Path

from ..model import ASTResult
from ..parser import SourceParser
from .complexity_engine import ComplexityEngine
from .complexity_result import ComplexityReport


class ComplexityAnalyzer:
    """Analyze complexity through the structural complexity engine."""

    def analyze(
        self,
        source: str | None,
        file_path: str | Path | None = None,
        language: str | None = None,
    ) -> ComplexityReport:
        if source is None or not source.strip():
            return ComplexityReport(
                file_path=Path(file_path).expanduser().resolve() if file_path else None,
                language=language or "unknown",
            )

        parser = SourceParser()
        result = parser.parse(source, language=language, file_path=file_path)
        return ComplexityEngine().analyze(result, source)

    def _from_result(self, result: ASTResult, source: str) -> ComplexityReport:
        return ComplexityEngine().analyze(result, source)


__all__ = ["ComplexityAnalyzer"]
