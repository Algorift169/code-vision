# Complexity Analysis

CodeVision uses one structural complexity engine over the existing AST and in-file call graph.

## Metrics

### Cyclomatic complexity

The engine uses the standard McCabe baseline `M = 1 + decision_count` for a single function control-flow graph.

Decision points are:

- `if`, `for`, `while`, `do-while`, `for-in`, and enhanced-for statements.
- Non-default `case` branches.
- Conditional expressions.
- Logical operators in a top-level condition (`&&`, `||`, Python `and`/`or`).

`else`, `switch` itself, declarations, assignments, and ordinary sequential statements do not add decisions.

### Cognitive complexity

The engine follows a SonarSource-like metric with explicit differences:

- An `if`, loop, `switch`, or conditional expression adds `1 + nesting depth`.
- An `else if` adds `1` without an additional nesting penalty.
- A logical operator sequence adds `1` for the sequence and one more for each operator-type change.
- An early return adds `1`.
- A recursive call adds `1`.
- Declarations, assignments, arithmetic, function arguments, and ordinary statements do not add cognitive complexity.

The same AST node is counted once. Nested logical-expression nodes are skipped when a parent logical expression already owns the sequence.

### Time complexity

Loop bounds are established structurally from AST and source locations. Fixed counts, input-dependent bounds, decremental loops, logarithmic updates, pointer traversal, and sequential versus nested composition are distinguished.

The internal `ComplexityExpression` representation supports constant, linear, polynomial, logarithmic, linearithmic, exponential, multiple independent variables, and unknown expressions. Addition uses a dominant term, multiplication combines terms, and maximum simplifies to the dominant term.

Function calls propagate callee complexity. Self-recursive calls are classified as linear, logarithmic, exponential, or unknown where the recurrence shape can be established. Mutual recursion remains unknown rather than being assumed constant.

### Space complexity

The engine distinguishes:

- Fixed locals and fixed-size arrays: O(1).
- Input-sized arrays and owned input-sized allocations: O(n).
- Caller-provided buffers: O(1) auxiliary space.
- Recursive stack usage: O(n) where recursive depth is structurally established.

## Confidence

- **High**: direct bound or operation is established.
- **Medium**: structural estimate with a remaining assumption.
- **Low**: important behavior is inferred or external call behavior is unresolved.
- **Unknown**: no meaningful estimate can be established.

Unknown values are rendered as `O(?)` and are never silently converted to O(1).

## Traceability

Every function result carries source line range, confidence, metric evidence, and an explanation. The Complexity tab displays this information and navigates to the function source range.

## Limitations

- Static analysis cannot prove all runtime behavior.
- Call propagation is limited to resolved in-file calls; external calls are conservatively assumed bounded with low confidence.
- Mutual recursion and unsupported pointer/array semantics may remain unknown.
- This engine reports complexity and does not replace compiler diagnostics or correctness analysis.
