# Complexity Analysis Audit

## Identified defects

1. **Time complexity is text-based.** `_estimate_time()` counts `for`/`while` substrings and treats two loops as O(n²), regardless of nesting, bounds, or sequential structure.
2. **Loop bounds are not analyzed.** Fixed-count loops, decremental loops, logarithmic updates, break conditions, and fixed-width integer widths are not represented.
3. **Function calls are not propagated.** Called functions are treated as constant work, and recursive call cycles are not detected.
4. **No complexity expression model exists.** Results are plain strings, so addition, multiplication, maximum, simplification, and dominant-term extraction cannot be performed safely.
5. **Cognitive complexity is inflated and inconsistent.** The current recursion starts at 1, applies unusual nesting penalties, counts logical expressions as independent nodes, and can double-count constructs.
6. **Cyclomatic complexity is not standard McCabe.** `else_clause` is counted as a decision, switch statements are counted, and logical conditions are counted inconsistently.
7. **Space complexity is substring-based.** It cannot distinguish fixed locals, fixed arrays, input-sized arrays, caller buffers, owned allocations, or recursive stack use.
8. **No explanation trace exists.** Function results contain only generic evidence, without loop bounds, call propagation, confidence, or source locations.
9. **Dashboard metric meanings are ambiguous.** A generic "High Complexity" card is derived from a combined risk value, and category filtering uses cyclomatic classification for every category action.
10. **AST information is sufficient but underused.** Tree-sitter nodes preserve function, loop, condition, call, declaration, and source-location structure; the existing analyzer does not use that structure for bound or call analysis.

## Existing architecture retained

- `SourceParser` produces `ASTResult`/`ASTNode` trees with source byte and line locations.
- `CallGraphBuilder` builds in-file caller/callee relationships.
- `ComplexityAnalyzer` is the single producer of `ComplexityReport` and `FunctionComplexity` records.
- `ComplexityView` consumes those records for the function table and details panel.

The corrections will extend this architecture rather than introduce a parallel analysis engine.
