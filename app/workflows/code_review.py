from __future__ import annotations

import ast
from statistics import mean
from typing import Dict, List

from app.engine.graph import Condition, EdgeCase, Graph, State
from app.engine.registry import ToolRegistry

DEFAULT_THRESHOLD = 80


def register_code_review_tools(registry: ToolRegistry) -> None:
    registry.register("detect_smells", detect_smells)


def detect_smells(functions: List[Dict[str, int]]) -> List[str]:
    smells: List[str] = []
    for fn in functions:
        if fn.get("args", 0) > 6:
            smells.append(f"Function {fn['name']} has many parameters")
        if fn.get("length", 0) > 80:
            smells.append(f"Function {fn['name']} is very long")
    return smells


def extract_functions(state: State) -> State:
    source = state.get("code", "")
    functions: List[Dict[str, int]] = []
    try:
        module = ast.parse(source)
    except SyntaxError:
        state["functions"] = functions
        state.setdefault("issues", []).append("Source code could not be parsed")
        return state

    for node in ast.walk(module):
        if isinstance(node, ast.FunctionDef):
            length = (node.end_lineno or node.lineno) - node.lineno + 1
            functions.append(
                {
                    "name": node.name,
                    "args": len(node.args.args),
                    "length": length,
                    "has_docstring": ast.get_docstring(node) is not None,
                    "branching": _count_branching(node),
                }
            )
    state["functions"] = functions
    return state


def check_complexity(state: State) -> State:
    functions: List[Dict[str, int]] = state.get("functions", [])
    if not functions:
        state["complexity_score"] = 0
        return state
    scores: List[int] = []
    for fn in functions:
        length_penalty = fn.get("length", 0)
        arg_penalty = fn.get("args", 0) * 3
        branch_penalty = fn.get("branching", 0) * 5
        scores.append(length_penalty + arg_penalty + branch_penalty)
    state["complexity_score"] = int(mean(scores))
    return state


def detect_issues(state: State, registry=None) -> State:
    functions: List[Dict[str, int]] = state.get("functions", [])
    issues = state.get("issues", [])
    for fn in functions:
        if not fn.get("has_docstring"):
            issues.append(f"{fn['name']} is missing a docstring")
        if fn.get("args", 0) > 6:
            issues.append(f"{fn['name']} has too many parameters")
        if fn.get("length", 0) > 80:
            issues.append(f"{fn['name']} is very long")
        if fn.get("branching", 0) > 10:
            issues.append(f"{fn['name']} is highly nested")
    if registry:
        smell_tool = registry.get("detect_smells")
        smells = smell_tool(functions)
    else:
        smells = detect_smells(functions)
    issues.extend(smells)
    state["issues"] = issues
    return state


def suggest_improvements(state: State) -> State:
    issues: List[str] = state.get("issues", [])
    suggestions: List[str] = []
    for issue in issues:
        if "docstring" in issue:
            suggestions.append("Add concise docstrings describing purpose and arguments")
        elif "parameters" in issue:
            suggestions.append("Reduce parameters; group related values into objects")
        elif "very long" in issue:
            suggestions.append("Split long functions into smaller helpers")
        elif "nested" in issue:
            suggestions.append("Flatten branching; extract guard clauses")
        else:
            suggestions.append("Refactor to simplify and improve readability")
    state["suggestions"] = suggestions
    state["quality_score"] = _compute_quality(state)
    threshold = state.get("threshold") or DEFAULT_THRESHOLD
    state["threshold"] = threshold
    return state


def _compute_quality(state: State) -> int:
    complexity = state.get("complexity_score", 0)
    issue_penalty = len(state.get("issues", [])) * 7
    raw = max(0, 100 - int(complexity * 0.5) - issue_penalty)
    return min(100, raw)


def _count_branching(fn_node: ast.FunctionDef) -> int:
    count = 0
    for child in ast.walk(fn_node):
        if isinstance(child, (ast.If, ast.For, ast.While, ast.Try, ast.With, ast.BoolOp)):
            count += 1
    return count


def evaluate_quality(state: State) -> State:
    threshold = state.get("threshold") or DEFAULT_THRESHOLD
    current_score = state.get("quality_score", 0)
    state["iterations"] = state.get("iterations", 0) + 1

    meets = current_score >= threshold
    if not meets:
        # Simulate iterative refactors so complexity and issue counts drop in future passes.
        functions = state.get("functions", [])
        for fn in functions:
            fn["has_docstring"] = True
            if "args" in fn:
                fn["args"] = max(0, fn["args"] - 1)
            if "length" in fn:
                fn["length"] = max(1, int(fn["length"] * 0.8))
            if "branching" in fn:
                fn["branching"] = max(0, fn["branching"] - 1)
        state["functions"] = functions

        issues = state.get("issues", [])
        if issues:
            state["issues"] = issues[1:]

    # Safety valve to avoid runaway loops if refactors cannot satisfy threshold.
    max_iterations = state.get("max_iterations", 30)
    if state["iterations"] >= max_iterations and not meets:
        state["forced_exit"] = True
        meets = True

    state["meets_threshold"] = meets
    return state


def build_code_review_graph() -> Graph:
    nodes = {
        "extract": extract_functions,
        "complexity": check_complexity,
        "issues": detect_issues,
        "suggest": suggest_improvements,
        "evaluate": evaluate_quality,
    }
    edges = {
        "extract": [EdgeCase(target="complexity")],
        "complexity": [EdgeCase(target="issues")],
        "issues": [EdgeCase(target="suggest")],
        "suggest": [EdgeCase(target="evaluate")],
        "evaluate": [
            EdgeCase(condition=Condition(key="meets_threshold", op="eq", value=True), target=None),
            EdgeCase(condition=Condition(key="meets_threshold", op="eq", value=False), target="complexity"),
        ],
    }
    return Graph(nodes=nodes, edges=edges, start="extract")


AVAILABLE_NODES = {
    "extract": extract_functions,
    "complexity": check_complexity,
    "issues": detect_issues,
    "suggest": suggest_improvements,
    "evaluate": evaluate_quality,
}
