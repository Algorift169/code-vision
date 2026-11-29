# Code Overview

The Analysis Panel Overview is a source-level executive dashboard. It summarizes the active source file without reproducing the detailed AST, flowchart, call graph, complexity, or dependency views.

## Dashboard Sections

- **Header:** source name, path, analysis status, and detected language.
- **Key Metrics:** total lines, code lines, functions, classes, imports, average complexity, and maximum complexity.
- **Code Structure:** modules, classes, functions, methods, imports, top-level declarations, nested structures, and important symbols.
- **Complexity Overview:** average and maximum cyclomatic complexity, analyzed function count, existing risk distribution, and complexity hotspots.
- **Program Relationships:** call graph nodes and edges, entry points, connected functions, and dependency nodes, relationships, internal, external, stdlib, unresolved, and cycle counts.
- **Key Findings:** notable observations derived only from existing AST, complexity, and parser results.

## Data Sources

`OverviewAnalyzer` uses `SourceParser` and `ASTAnalyzer` data for source structure and locations. Complexity values come directly from `ComplexityAnalyzer` and `ComplexityReport`; the overview does not recalculate cyclomatic complexity or invent severity thresholds.

Call relationships use `CallGraphBuilder`, and project dependency counts use `DependencyAnalyzer`. Supplied AST, complexity, call graph, or dependency results may be reused instead of reparsing or rebuilding them.

## Metric Definitions

- **Total lines:** lines returned by splitting the source text.
- **Code lines:** non-empty lines that do not begin with common line or block-comment markers.
- **Functions:** function-like AST nodes recognized by the existing normalized AST types.
- **Methods:** function-like nodes declared inside a class or carrying a method/constructor node type.
- **Classes:** class, struct, enum, implementation, or object declarations where represented by the language AST.
- **Imports:** recognized AST import/include nodes, with a language-aware statement count used as a fallback.

Unavailable metrics use `—`, while unavailable sections are clearly labeled. The Overview never converts missing data into an artificial zero.

## States

- **No Source Available:** shown when no source or an empty source is active.
- **Analysis Ready:** shown after a source has valid aggregate AST analysis.
- **Analyzing:** shown while source selection is being processed by the UI.
- **Analysis Updated:** available to callers that update a precomputed overview result.
- **Analysis Error:** shown for parsing or analysis failures.
- **Partial results:** AST, complexity, call graph, and dependency sections remain independent and render whatever data is available.

## Update Lifecycle

`AnalysisPanel.set_source` forwards source, file path, and detected language to `OverviewView`. The View clears old metrics before rebuilding and recomputes from the active source. `set_project_root` refreshes dependency context. The existing source-navigation callback receives a source-location node for symbol, hotspot, and finding interactions.

## Styling

Overview styles live in `resources/styles/overview.css` and are registered by the existing main window stylesheet list. GTK uses existing theme tokens such as `@surface`, `@line`, `@text`, `@muted`, `@accent`, `@hover`, and `@background`, so the dashboard follows the active CodeVision theme.
