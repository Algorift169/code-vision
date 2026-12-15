from __future__ import annotations

import math
import re
from dataclasses import dataclass

from ..model import ASTNode, ASTResult
from .complexity_expression import ComplexityExpression
from .complexity_result import ComplexityReport, FunctionComplexity


_FUNCTION_TYPES = {
    "function_definition",
    "function_declaration",
    "method_definition",
    "method_declaration",
    "constructor_declaration",
    "label_definition",
    "lambda_expression",
}
_LOOP_TYPES = {
    "for_statement",
    "while_statement",
    "do_statement",
    "for_in_statement",
    "enhanced_for_statement",
}
_CALL_TYPES = {"call", "call_expression", "method_invocation", "instruction"}
_FIXED_WIDTH_TYPES = {
    "int8_t", "uint8_t", "int16_t", "uint16_t", "int32_t", "uint32_t",
    "int64_t", "uint64_t", "__int8", "__int16", "__int32", "__int64",
}
_INPUT_SIZE_TYPES = {"size_t", "ssize_t", "ptrdiff_t"}
_HALSTEAD_OPERATORS = {
    "=", "+", "-", "*", "/", "%", "==", "!=", "<", ">", "<=", ">=", "&&", "||",
    "!", "&", "|", "^", "<<", ">>", ".", ",", "(", ")", "[", "]", "{", "}", ";",
    ":", "?", "->", "in", "is", "not", "and", "or",
}


@dataclass(slots=True)
class _FunctionContext:
    node: ASTNode
    name: str
    source: str
    snippet: str
    parameters: dict[str, str]
    fixed_width_parameters: set[str]
    input_size_parameters: set[str]
    line: int
    end_line: int


@dataclass(slots=True)
class _FunctionAnalysis:
    expression: ComplexityExpression
    cognitive: int
    cognitive_evidence: list[str]
    cyclomatic: int
    cyclomatic_evidence: list[str]
    space_expression: ComplexityExpression
    space_evidence: list[str]
    time_evidence: list[str]


class ComplexityEngine:
    """Structural complexity analysis over the existing AST and call graph."""

    def analyze(self, result: ASTResult, source: str) -> ComplexityReport:
        functions = [node for node in result.root.walk() if node.node_type in _FUNCTION_TYPES]
        if not functions:
            return ComplexityReport(
                file_path=result.file_path,
                language=result.language,
                warnings=["No function-like nodes were found; results are limited to the file-level summary."],
            )

        parent_by_id = {
            child.node_id: node
            for node in result.root.walk()
            for child in node.children
        }
        contexts = {
            node.node_id: self._function_context(node, source)
            for node in functions
        }
        from ..graphs.call_graph_builder import CallGraphBuilder

        graph = CallGraphBuilder().build(result)
        graph_nodes_by_id = {node.node_id: node for node in graph.nodes}
        call_targets: dict[str, str] = {}
        edges_by_caller: dict[str, list[str]] = {}
        for edge in graph.edges:
            caller = graph_nodes_by_id.get(edge.source_id)
            target = graph_nodes_by_id.get(edge.target_id)
            if caller is None or target is None or caller.source_node is None or target.source_node is None:
                continue
            caller_id = caller.source_node.node_id
            target_id = target.source_node.node_id
            edges_by_caller.setdefault(caller_id, []).append(target_id)
            for call in edge.call_sites:
                call_targets[call.node_id] = target_id

        memo: dict[str, _FunctionAnalysis] = {}
        active: set[str] = set()
        for context in contexts.values():
            self._analyze_function(
                context,
                contexts,
                call_targets,
                edges_by_caller,
                parent_by_id,
                memo,
                active,
            )

        function_results: list[FunctionComplexity] = []
        for node in functions:
            context = contexts[node.node_id]
            analysis = memo[node.node_id]
            maintainability = self._maintainability(context.snippet, analysis.cyclomatic, analysis.cognitive)
            halstead_volume = self._halstead_volume(context.snippet)
            risk = self._risk_for(
                analysis.cyclomatic,
                analysis.cognitive,
                analysis.expression,
            )
            evidence = self._evidence(analysis)
            explanation = self._explanation(context, analysis)
            function_results.append(FunctionComplexity(
                name=context.name,
                file_path=result.file_path,
                language=result.language,
                line=context.line,
                end_line=context.end_line,
                cyclomatic=analysis.cyclomatic,
                cognitive=analysis.cognitive,
                time_complexity=analysis.expression.to_string(),
                time_confidence=analysis.expression.confidence,
                time_evidence=analysis.time_evidence,
                cognitive_evidence=analysis.cognitive_evidence,
                cyclomatic_evidence=analysis.cyclomatic_evidence,
                space_complexity=analysis.space_expression.to_string(),
                space_confidence=analysis.space_expression.confidence,
                space_evidence=analysis.space_evidence,
                maintainability=maintainability,
                halstead_volume=halstead_volume,
                risk=risk,
                explanation=explanation,
                evidence=evidence,
            ))

        total_cyclomatic = sum(item.cyclomatic for item in function_results)
        total_cognitive = sum(item.cognitive for item in function_results)
        return ComplexityReport(
            file_path=result.file_path,
            language=result.language,
            functions=function_results,
            total_cyclomatic=total_cyclomatic,
            average_cyclomatic=total_cyclomatic / len(function_results),
            total_cognitive=total_cognitive,
            average_cognitive=total_cognitive / len(function_results),
            hotspots=sorted(function_results, key=lambda item: (item.cyclomatic, item.cognitive), reverse=True)[:5],
        )

    def _analyze_function(
        self,
        context: _FunctionContext,
        contexts: dict[str, _FunctionContext],
        call_targets: dict[str, str],
        edges_by_caller: dict[str, list[str]],
        parent_by_id: dict[str, ASTNode],
        memo: dict[str, _FunctionAnalysis],
        active: set[str],
    ) -> _FunctionAnalysis:
        if context.node.node_id in memo:
            return memo[context.node.node_id]
        if context.node.node_id in active:
            return _FunctionAnalysis(
                ComplexityExpression.unknown([f"Recursive cycle detected at {context.name}."]),
                0,
                [],
                1,
                [],
                ComplexityExpression.unknown([f"Recursive stack size for {context.name} is unknown."]),
                [],
                [],
            )

        active.add(context.node.node_id)
        expression, time_evidence = self._analyze_node(
            context.node,
            context,
            contexts,
            call_targets,
            edges_by_caller,
            parent_by_id,
            memo,
            active,
        )
        cognitive, cognitive_evidence = self._cognitive_score(
            context.node,
            parent_by_id,
            call_targets,
            context.node.node_id,
        )
        cyclomatic, cyclomatic_evidence = self._cyclomatic_score(context.node)
        space_expression, space_evidence = self._estimate_space(context, call_targets, edges_by_caller)
        analysis = _FunctionAnalysis(
            expression,
            cognitive,
            cognitive_evidence,
            cyclomatic,
            cyclomatic_evidence,
            space_expression,
            space_evidence,
            time_evidence,
        )
        memo[context.node.node_id] = analysis
        active.remove(context.node.node_id)
        return analysis

    def _analyze_node(
        self,
        node: ASTNode,
        context: _FunctionContext,
        contexts: dict[str, _FunctionContext],
        call_targets: dict[str, str],
        edges_by_caller: dict[str, list[str]],
        parent_by_id: dict[str, ASTNode],
        memo: dict[str, _FunctionAnalysis],
        active: set[str],
    ) -> tuple[ComplexityExpression, list[str]]:
        if node.node_type in _FUNCTION_TYPES:
            expression = ComplexityExpression.constant()
            evidence: list[str] = []
            for child in node.children:
                if child.node_type in {"function_declarator", "pointer_declarator"}:
                    continue
                child_expression, child_evidence = self._analyze_node(
                    child,
                    context,
                    contexts,
                    call_targets,
                    edges_by_caller,
                    parent_by_id,
                    memo,
                    active,
                )
                expression = expression.maximum(child_expression)
                evidence.extend(child_evidence)
            return expression, evidence

        if node.node_type in _LOOP_TYPES:
            return self._analyze_loop(
                node,
                context,
                contexts,
                call_targets,
                edges_by_caller,
                parent_by_id,
                memo,
                active,
            )

        if node.node_type in _CALL_TYPES:
            target_id = call_targets.get(node.node_id)
            if target_id is not None and target_id in contexts:
                target_context = contexts[target_id]
                if target_id in active:
                    return self._recursive_expression(context, call_targets, active), [
                        f"Recursive call to {target_context.name} at line {node.location.start_line}."
                    ]
                target_analysis = self._analyze_function(
                    target_context,
                    contexts,
                    call_targets,
                    edges_by_caller,
                    parent_by_id,
                    memo,
                    active,
                )
                return target_analysis.expression, [
                    f"Call to {target_context.name} propagates {target_analysis.expression.to_string()}."
                ]
            return ComplexityExpression.constant(
                "low",
                [f"Unresolved call at line {node.location.start_line} assumed bounded."],
            ), [f"Unresolved call at line {node.location.start_line} assumed O(1)."]

        expression = ComplexityExpression.constant()
        evidence: list[str] = []
        for child in node.children:
            child_expression, child_evidence = self._analyze_node(
                child,
                context,
                contexts,
                call_targets,
                edges_by_caller,
                parent_by_id,
                memo,
                active,
            )
            expression = expression.maximum(child_expression)
            evidence.extend(child_evidence)
        return expression, evidence

    def _analyze_loop(
        self,
        node: ASTNode,
        context: _FunctionContext,
        contexts: dict[str, _FunctionContext],
        call_targets: dict[str, str],
        edges_by_caller: dict[str, list[str]],
        parent_by_id: dict[str, ASTNode],
        memo: dict[str, _FunctionAnalysis],
        active: set[str],
    ) -> tuple[ComplexityExpression, list[str]]:
        bound, evidence = self._loop_bound(node, context)
        if node.node_type == "do_statement":
            body = node.children[0] if node.children else node
        else:
            body = node.children[-1] if node.children else node
        body_expression, body_evidence = self._analyze_node(
            body,
            context,
            contexts,
            call_targets,
            edges_by_caller,
            parent_by_id,
            memo,
            active,
        )
        evidence.extend(body_evidence)
        return bound.multiply(body_expression), evidence

    def _loop_bound(
        self,
        node: ASTNode,
        context: _FunctionContext,
    ) -> tuple[ComplexityExpression, list[str]]:
        loop_source = self._source_slice(context.source, node)
        lower = loop_source.lower()
        if node.node_type in {"for_statement", "enhanced_for_statement"}:
            bound, evidence = self._for_bound(loop_source, context)
        elif node.node_type == "for_in_statement":
            bound, evidence = self._python_for_bound(loop_source, context)
        elif node.node_type in {"while_statement", "do_statement"}:
            bound, evidence = self._while_bound(loop_source, context)
        else:
            bound, evidence = ComplexityExpression.unknown([
                f"Unsupported loop syntax at line {node.location.start_line}."
            ]), [f"Loop bound at line {node.location.start_line} is unknown."]
        if "break" in lower:
            evidence.append("Break condition may reduce the iteration count.")
            bound = bound.with_confidence("medium")
        return bound, evidence
        if "range(" in lower:
            bound, evidence = self._python_for_bound(loop_source, context)
            if "break" in lower:
                evidence.append("Break condition may reduce the iteration count.")
                bound = bound.with_confidence("medium")
            return bound, evidence
        return ComplexityExpression.unknown([
            f"Unsupported loop syntax at line {node.location.start_line}."
        ]), [f"Loop bound at line {node.location.start_line} is unknown."]

    def _for_bound(
        self,
        loop_source: str,
        context: _FunctionContext,
    ) -> tuple[ComplexityExpression, list[str]]:
        header = re.search(r"for\s*\(([^;]*);([^;]*);([^)]*)\)", loop_source, re.DOTALL)
        if header:
            init_text, condition, update = header.groups()
            init_match = re.search(r"(?:\w+\s+)?(\w+)\s*=\s*(\w+)", init_text)
            condition_match = re.search(
                r"(\w+)\s*(<=|<|>=|>)\s*(\w+)",
                condition,
            )
            update_match = re.search(r"(\w+)\s*(\+\+|--)", update)
            if init_match and condition_match and update_match:
                variable, initial_text = init_match.groups()
                condition_variable, operator, bound_text = condition_match.groups()
                update_variable, update_operator = update_match.groups()
                if variable == condition_variable == update_variable:
                    fixed_count = self._fixed_count(
                        int(initial_text), operator, bound_text, update_operator
                    ) if initial_text.isdigit() else None
                    if fixed_count is not None:
                        return ComplexityExpression.constant(
                            "high",
                            [f"Fixed-count loop executes {fixed_count} iterations."],
                        ), [f"Fixed-count loop executes {fixed_count} iterations."]
                    if bound_text.isdigit():
                        return ComplexityExpression.constant(
                            "medium",
                            [f"Constant loop bound {bound_text} is structurally recognized."],
                        ), [f"Constant loop bound {bound_text} is structurally recognized."]
                    if bound_text in context.fixed_width_parameters:
                        return ComplexityExpression.constant(
                            "medium",
                            [f"{bound_text} has fixed-width integer type."],
                        ), [f"{bound_text} has fixed-width integer type."]
                    if bound_text in context.parameters:
                        return ComplexityExpression.linear(
                            bound_text,
                            "high",
                            [f"Loop bound depends on input parameter {bound_text}."],
                        ), [f"Loop bound depends on input parameter {bound_text}."]
                    return ComplexityExpression.linear(
                        bound_text,
                        "low",
                        [f"Loop bound depends on local identifier {bound_text}."],
                    ), [f"Loop bound depends on local identifier {bound_text}."]

            division_match = re.search(r"(\w+)\s*(?:/=|>>=)\s*(\d+)", update)
            assignment_match = re.search(r"(\w+)\s*=\s*(\w+)\s*/\s*(\d+)", update)
            if assignment_match:
                variable, source_variable, divisor = assignment_match.groups()
                if variable != source_variable:
                    assignment_match = None
            if assignment_match:
                variable, divisor = assignment_match.groups()[0], assignment_match.groups()[-1]
                division_match = assignment_match
            if division_match:
                variable, divisor = division_match.groups()[0], division_match.groups()[-1]
                if variable in context.fixed_width_parameters:
                    return ComplexityExpression.constant(
                        "medium",
                        [f"{variable} has fixed-width integer type."],
                    ), [f"{variable} has fixed-width integer type."]
                return ComplexityExpression.logarithmic(
                    variable,
                    "high",
                    [f"Loop update divides {variable} by {divisor}."],
                ), [f"Loop update divides {variable} by {divisor}."]

        return self._python_for_bound(loop_source, context)

    def _python_for_bound(
        self,
        loop_source: str,
        context: _FunctionContext,
    ) -> tuple[ComplexityExpression, list[str]]:
        match = re.search(r"for\s+.*?\s+in\s+(.+?):", loop_source, re.DOTALL)
        if match:
            iterable = match.group(1).strip()
            range_match = re.search(r"range\s*\(([^)]*)\)", iterable)
            if range_match:
                arguments = range_match.group(1)
                values = [value.strip() for value in arguments.split(",")]
                bound = values[-1]
                if bound.isdigit():
                    return ComplexityExpression.constant(
                        "high",
                        [f"range({bound}) has a fixed bound."],
                    ), [f"range({bound}) has a fixed bound."]
                if bound in context.parameters:
                    return ComplexityExpression.linear(
                        bound,
                        "high",
                        [f"range({bound}) depends on input parameter {bound}."],
                    ), [f"range({bound}) depends on input parameter {bound}."]
            if iterable in context.parameters:
                variable = "n" if iterable != "n" else iterable
                return ComplexityExpression.linear(
                    variable,
                    "high",
                    [f"Iteration count depends on input parameter {iterable}."],
                ), [f"Iteration count depends on input parameter {iterable}."]
        return ComplexityExpression.unknown([
            f"Iteration bound could not be established from {loop_source[:80]!r}."
        ]), ["Iteration bound is unknown."]

    def _while_bound(
        self,
        loop_source: str,
        context: _FunctionContext,
    ) -> tuple[ComplexityExpression, list[str]]:
        condition_match = re.search(r"while\s*(?:\((.*?)\)|(.+?):)", loop_source, re.DOTALL)
        condition = (condition_match.group(1) or condition_match.group(2) or "") if condition_match else ""
        condition_match = re.search(
            r"(?:\*)?(\w+)(?:\s*\[[^]]+\])?\s*(!=|==|<=|<|>=|>)\s*(.+)",
            condition,
        )
        variable = condition_match.group(1) if condition_match else ""
        bound_text = condition_match.group(3).strip() if condition_match else ""
        pointer_condition = bool(
            condition_match
            and ("*" in condition or "[" in condition)
        )
        update_match = re.search(r"(\w+)\s*(?:/=|//=|>>=)\s*(\d+)", loop_source)
        assignment_match = re.search(r"(\w+)\s*=\s*(\w+)\s*/\s*(\d+)", loop_source)
        if assignment_match:
            update_variable, source_variable, divisor = assignment_match.groups()
            if update_variable == source_variable:
                update_match = assignment_match
        if update_match:
            update_variable, divisor = update_match.groups()[0], update_match.groups()[-1]
            if variable == update_variable:
                if variable in context.fixed_width_parameters:
                    return ComplexityExpression.constant(
                        "medium",
                        [f"{variable} has fixed-width integer type."],
                    ), [f"{variable} has fixed-width integer type."]
                return ComplexityExpression.logarithmic(
                    variable,
                    "high",
                    [f"{variable} is divided by {divisor} each iteration."],
                ), [f"{variable} is divided by {divisor} each iteration."]

        if variable in context.fixed_width_parameters and re.search(
            rf"\b{re.escape(variable)}\s*=",
            loop_source,
        ):
            return ComplexityExpression.constant(
                "medium",
                [f"{variable} is a fixed-width integer updated each iteration."],
            ), [f"{variable} is a fixed-width integer updated each iteration."]

        postfix_match = re.search(r"(\w+)\s*(\+\+|--)", loop_source)
        prefix_match = re.search(r"(\+\+|--)\s*(\w+)", loop_source)
        if postfix_match:
            update_variable, update_operator = postfix_match.groups()
        elif prefix_match:
            update_operator, update_variable = prefix_match.groups()
        else:
            update_variable, update_operator = "", ""
        if update_variable == variable:
            if variable not in context.parameters and update_operator == "--":
                return ComplexityExpression.constant(
                    "medium",
                    [f"Local {variable} decrement is bounded by prior local work."],
                ), [f"Local {variable} decrement is bounded by prior local work."]
            if update_variable == variable:
                if bound_text.isdigit():
                    initial = self._initial_value(context.snippet, variable)
                    if initial is not None:
                        count = self._fixed_count(
                            initial,
                            condition_match.group(2),
                            bound_text,
                            update_operator,
                        )
                        if count is not None:
                            return ComplexityExpression.constant(
                                "high",
                                [f"While loop executes {count} iterations."],
                            ), [f"While loop executes {count} iterations."]
                if variable in context.parameters and variable not in context.fixed_width_parameters:
                    return ComplexityExpression.linear(
                        variable,
                        "high",
                        [f"While loop is bounded by input parameter {variable}."],
                    ), [f"While loop is bounded by input parameter {variable}."]

        if pointer_condition:
            confidence = "high" if variable in context.parameters else "low"
            return ComplexityExpression.linear(
                "n",
                confidence,
                [f"Pointer or indexed loop traverses input-dependent {variable}."],
            ), [f"Pointer or indexed loop traverses input-dependent {variable}."]

        return ComplexityExpression.unknown([
            f"While-loop bound at line {context.line} could not be established."
        ]), ["While-loop bound is unknown."]

    def _fixed_count(
        self,
        initial: int,
        operator: str,
        bound_text: str,
        update_operator: str,
    ) -> int | None:
        if not bound_text.isdigit():
            return None
        bound = int(bound_text)
        if operator == "<" and update_operator == "++":
            return max(0, bound - initial)
        if operator == "<=" and update_operator == "++":
            return max(0, bound - initial + 1)
        if operator == "<=" and update_operator == "--":
            return max(0, initial - bound + 1)
        if operator == ">" and update_operator == "--":
            return max(0, initial - bound)
        if operator == ">=" and update_operator == "--":
            return max(0, initial - bound + 1)
        return None

    def _initial_value(self, snippet: str, variable: str) -> int | None:
        match = re.search(
            rf"(?:\b(?:int|size_t|uint\d+_t|int\d+_t)\s+)?{re.escape(variable)}\s*=\s*(\d+)",
            snippet,
        )
        return int(match.group(1)) if match else None

    def _recursive_expression(
        self,
        context: _FunctionContext,
        call_targets: dict[str, str],
        active: set[str],
    ) -> ComplexityExpression:
        recursive_calls = [
            node for node in context.node.walk()
            if node.node_type in _CALL_TYPES and call_targets.get(node.node_id) == context.node.node_id
        ]
        if not recursive_calls:
            return ComplexityExpression.unknown([
                f"Mutual recursion cycle involving {context.name} is indeterminate."
            ])
        call_count = len(recursive_calls)
        halving = any(
            re.search(r"(?:/\s*2|//\s*2|>>\s*1|\bmid\b)", call.source_text, re.IGNORECASE)
            for call in recursive_calls
        )
        if call_count == 1:
            if halving:
                return ComplexityExpression.logarithmic(
                    "n",
                    "medium",
                    [f"Single recursive call in {context.name} halves the input."],
                )
            return ComplexityExpression.linear(
                "n",
                "medium",
                [f"Single recursive call in {context.name} decreases the input."],
            )
        if halving:
            if self._has_linear_loop(context):
                return ComplexityExpression.linear(
                    "n",
                    "medium",
                    [f"Recursive divide-and-conquer work in {context.name} is linear."],
                ).multiply(ComplexityExpression.logarithmic(
                    "n",
                    "medium",
                    [f"Recursive calls in {context.name} halve the input."],
                ))
            return ComplexityExpression.linear(
                "n",
                "medium",
                [f"Two half-sized recursive calls in {context.name} produce linear work."],
            )
        return ComplexityExpression.exponential(
            "n",
            "medium",
            [f"{call_count} recursive calls in {context.name} do not halve the input."],
        )

    def _has_linear_loop(self, context: _FunctionContext) -> bool:
        for node in context.node.walk():
            if node.node_type not in _LOOP_TYPES:
                continue
            bound, _ = self._loop_bound(node, context)
            if bound.to_string() != "O(1)" and not bound.is_unknown:
                return True
        return False

    def _cognitive_score(
        self,
        node: ASTNode,
        parent_by_id: dict[str, ASTNode],
        call_targets: dict[str, str],
        function_id: str,
    ) -> tuple[int, list[str]]:
        score = 0
        evidence: list[str] = []

        def walk(current: ASTNode, nesting: int) -> None:
            nonlocal score
            parent = parent_by_id.get(current.node_id)
            if current.node_type == "if_statement":
                else_if = parent is not None and parent.node_type == "else_clause"
                increment = 1 if else_if else 1 + nesting
                score += increment
                evidence.append(
                    f"if statement at line {current.location.start_line}: +{increment}"
                )
                for child in current.children:
                    walk(child, nesting + 1)
                return
            if current.node_type in _LOOP_TYPES:
                increment = 1 + nesting
                score += increment
                evidence.append(
                    f"loop at line {current.location.start_line}: +{increment}"
                )
                for child in current.children:
                    walk(child, nesting + 1)
                return
            if current.node_type == "switch_statement":
                increment = 1 + nesting
                score += increment
                evidence.append(
                    f"switch at line {current.location.start_line}: +{increment}"
                )
                for child in current.children:
                    walk(child, nesting + 1)
                return
            if current.node_type == "conditional_expression":
                increment = 1 + nesting
                score += increment
                evidence.append(
                    f"conditional expression at line {current.location.start_line}: +{increment}"
                )
                for child in current.children:
                    walk(child, nesting + 1)
                return
            if current.node_type == "binary_expression":
                parent_is_binary = parent is not None and parent.node_type == "binary_expression"
                if not parent_is_binary:
                    operators = re.findall(r"&&|\|\||\band\b|\bor\b", current.source_text, re.IGNORECASE)
                    if operators:
                        transitions = sum(
                            1 for left, right in zip(operators, operators[1:])
                            if left.lower() != right.lower()
                        )
                        increment = 1 + transitions
                        score += increment
                        evidence.append(
                            f"logical sequence at line {current.location.start_line}: +{increment}"
                        )
                for child in current.children:
                    walk(child, nesting)
                return
            if current.node_type in _CALL_TYPES and call_targets.get(current.node_id) == function_id:
                score += 1
                evidence.append(
                    f"recursive call at line {current.location.start_line}: +1"
                )
            if current.node_type == "return_statement":
                parent_is_early = False
                if parent is not None and parent.node_type == "compound_statement":
                    parent_is_early = bool(parent.children and parent.children[-1].node_id != current.node_id)
                elif parent is not None and parent.node_type == "if_statement":
                    grandparent = parent_by_id.get(parent.node_id)
                    parent_is_early = bool(
                        grandparent is not None
                        and grandparent.node_type == "compound_statement"
                        and grandparent.children
                        and grandparent.children[-1].node_id != parent.node_id
                    )
                if parent_is_early:
                    score += 1
                    evidence.append(
                        f"early return at line {current.location.start_line}: +1"
                    )
            for child in current.children:
                walk(child, nesting)

        walk(node, 0)
        return score, evidence

    def _cyclomatic_score(self, node: ASTNode) -> tuple[int, list[str]]:
        decision_count = 0
        evidence: list[str] = []
        parent_by_id = {child.node_id: current for current in node.walk() for child in current.children}
        for current in node.walk():
            if current.node_type in {
                "if_statement", "for_statement", "while_statement", "do_statement",
                "for_in_statement", "enhanced_for_statement", "conditional_expression",
                "elif_clause",
            }:
                decision_count += 1
                evidence.append(
                    f"{current.node_type} at line {current.location.start_line}: +1"
                )
            elif current.node_type == "case_statement":
                if re.match(r"\s*case\b", current.source_text, re.IGNORECASE):
                    decision_count += 1
                    evidence.append(
                        f"case branch at line {current.location.start_line}: +1"
                    )
            elif current.node_type == "binary_expression":
                parent = parent_by_id.get(current.node_id)
                if parent is None or parent.node_type != "binary_expression":
                    operators = re.findall(r"&&|\|\||\band\b|\bor\b", current.source_text, re.IGNORECASE)
                    decision_count += len(operators)
                    if operators:
                        evidence.append(
                            f"logical condition at line {current.location.start_line}: +{len(operators)}"
                        )
        return 1 + decision_count, evidence

    def _estimate_space(
        self,
        context: _FunctionContext,
        call_targets: dict[str, str],
        edges_by_caller: dict[str, list[str]],
    ) -> tuple[ComplexityExpression, list[str]]:
        snippet = context.snippet
        recursive_targets = edges_by_caller.get(context.node.node_id, [])
        if context.node.node_id in recursive_targets:
            return ComplexityExpression.linear(
                "n",
                "medium",
                [f"Recursive stack usage in {context.name} grows with recursion depth."],
            ), [f"Recursive stack usage in {context.name} is O(n)."]

        allocation = re.search(
            r"\b(?:malloc|calloc|realloc)\s*\([^;]*(?:\b(?:n|size|count|length)\b)[^;]*\)",
            snippet,
            re.IGNORECASE,
        )
        if allocation:
            return ComplexityExpression.linear(
                "n",
                "medium",
                [f"Owned allocation at line {context.line} depends on input size."],
            ), [f"Owned allocation at line {context.line} depends on input size."]

        array_match = re.search(
            r"\b(?:int|long|float|double|char|size_t|uint\d+_t)\s+\w*\s*\[\s*(\w+)\s*\]",
            snippet,
            re.IGNORECASE,
        )
        if array_match:
            size = array_match.group(1)
            if size.isdigit():
                return ComplexityExpression.constant(
                    "high",
                    [f"Fixed-size array [{size}] uses constant auxiliary space."],
                ), [f"Fixed-size array [{size}] uses constant auxiliary space."]
            if size in context.parameters:
                return ComplexityExpression.linear(
                    size,
                    "high",
                    [f"Input-sized array [{size}] uses O({size}) auxiliary space."],
                ), [f"Input-sized array [{size}] uses O({size}) auxiliary space."]

        return ComplexityExpression.constant(
            "high",
            ["No owned dynamic allocation or input-sized array was detected."],
        ), ["Auxiliary space is constant for fixed locals and caller-provided buffers."]

    def _function_context(
        self,
        node: ASTNode,
        source: str,
    ) -> _FunctionContext:
        snippet = self._source_slice(source, node)
        parameters: dict[str, str] = {}
        for child in node.walk():
            if child.node_type == "parameter_declaration":
                text = child.source_text.strip()
                pointer_match = re.search(r"(.+?)\s*(\*+)\s*([A-Za-z_]\w*)$", text)
                normal_match = re.search(
                    r"([A-Za-z_]\w*(?:\s+\w+)*)\s+([A-Za-z_]\w*)$",
                    text,
                )
                if pointer_match:
                    parameters[pointer_match.group(3)] = pointer_match.group(1).strip()
                elif normal_match:
                    parameters[normal_match.group(2)] = normal_match.group(1).strip()
            elif child.node_type == "parameters":
                for parameter in child.children:
                    if parameter.node_type == "identifier":
                        parameters[parameter.source_text.strip()] = "input"
        fixed_width = {
            name for name, type_name in parameters.items()
            if type_name in _FIXED_WIDTH_TYPES
        }
        input_size = {
            name for name, type_name in parameters.items()
            if type_name in _INPUT_SIZE_TYPES
        }
        return _FunctionContext(
            node=node,
            name=self._function_name(node),
            source=source,
            snippet=snippet,
            parameters=parameters,
            fixed_width_parameters=fixed_width,
            input_size_parameters=input_size,
            line=node.location.start_line,
            end_line=node.location.end_line,
        )

    @staticmethod
    def _source_slice(source: str, node: ASTNode) -> str:
        try:
            encoded = source.encode("utf-8")
            start = node.location.start_byte
            end = node.location.end_byte
            if end <= start:
                return node.source_text
            return encoded[start:end].decode("utf-8", errors="replace")
        except Exception:
            return node.source_text

    @staticmethod
    def _function_name(node: ASTNode) -> str:
        if node.node_type == "label_definition":
            label = (node.source_text or node.display_name).strip()
            return label.split(":", 1)[0].strip() or "label"
        for child in node.walk():
            if child.node_type in {"identifier", "name", "field_identifier", "type_identifier"}:
                text = child.source_text.strip()
                if text:
                    return text
        return node.display_name or "anonymous_function"

    def _maintainability(self, snippet: str, cyclomatic: int, cognitive: int) -> float:
        length = max(1, len(re.findall(r"\b\w+\b", snippet)))
        volume = max(1.0, self._halstead_volume(snippet) or 1.0)
        score = 171.0 - (5.2 * math.log(volume)) - (0.23 * cyclomatic)
        score -= (16.2 * math.log(length)) + (0.01 * cognitive)
        return max(0.0, min(100.0, score))

    def _halstead_volume(self, snippet: str) -> float:
        tokens = re.findall(
            r"[A-Za-z_][A-Za-z0-9_]*|==|!=|<=|>=|&&|\|\||\+|-|\*|/|%|=|\(|\)|\{|\}|\[\]|;|:|,|\.|->",
            snippet,
        )
        if not tokens:
            return 0.0
        operators = [token for token in tokens if token in _HALSTEAD_OPERATORS]
        operands = [
            token for token in tokens
            if token not in _HALSTEAD_OPERATORS
            and token not in {"if", "for", "while", "return", "else", "switch", "case", "break", "continue"}
        ]
        n1 = len(set(operators))
        n2 = len(set(operands))
        if n1 == 0 or n2 == 0:
            return 0.0
        return (len(operators) + len(operands)) * math.log2(n1 + n2)

    @staticmethod
    def _risk_for(
        cyclomatic: int,
        cognitive: int,
        time_expression: ComplexityExpression,
    ) -> str:
        if cyclomatic >= 11 or cognitive >= 15 or time_expression.to_string() == "O(2^n)":
            return "high"
        if (
            cyclomatic >= 6
            or cognitive >= 8
            or "²" in time_expression.to_string()
            or "³" in time_expression.to_string()
            or "log" in time_expression.to_string()
        ):
            return "moderate"
        return "low"

    @staticmethod
    def _evidence(analysis: _FunctionAnalysis) -> list[str]:
        evidence = [
            *analysis.time_evidence,
            *analysis.cyclomatic_evidence,
            *analysis.cognitive_evidence,
            *analysis.space_evidence,
        ]
        return evidence or ["No structural complexity evidence was detected."]

    @staticmethod
    def _explanation(context: _FunctionContext, analysis: _FunctionAnalysis) -> str:
        lines = [
            f"Function: {context.name}",
            f"Time: {analysis.expression.to_string()} ({analysis.expression.confidence} confidence)",
            f"Space: {analysis.space_expression.to_string()} ({analysis.space_expression.confidence} confidence)",
            f"Cyclomatic: {analysis.cyclomatic}",
            f"Cognitive: {analysis.cognitive}",
        ]
        if analysis.time_evidence:
            lines.append("Time evidence:")
            lines.extend(f"- {evidence}" for evidence in analysis.time_evidence)
        if analysis.cognitive_evidence:
            lines.append("Cognitive evidence:")
            lines.extend(f"- {evidence}" for evidence in analysis.cognitive_evidence)
        return "\n".join(lines)


__all__ = ["ComplexityEngine"]
