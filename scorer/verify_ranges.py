# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Classify an entry guard on one explicitly declared integer parameter."""
import operator
import re

# Match one complete syntax node. Exclude references, defaults, nullable types
# and patterns that may establish a different binding from the one we test.
_NAME = r"(?P<name>[A-Za-z_][A-Za-z_0-9]{0,95})"
_INT_OR_LONG = re.compile(r"(?P<type>int|long)\s+" + _NAME)
PARAMETERS = {
    "java": _INT_OR_LONG,
    "csharp": _INT_OR_LONG,
    "go": re.compile(_NAME + r"\s+(?P<type>int|int32|int64)"),
    "rust": re.compile(_NAME + r"\s*:\s*(?P<type>i32|i64|isize)"),
    "php": re.compile(r"(?P<type>int)\s+(?P<name>\$[A-Za-z_][A-Za-z_0-9]{0,95})"),
}
_COMPARE = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge,
            "==": operator.eq, "!=": operator.ne}
_REVERSE = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="}
_DECIMAL = re.compile(r"-?(?:0|[1-9][0-9]{0,8})")


def constant(left, join, right):
    """Integer comparisons change truth only at their thresholds or one step away."""
    a, b = left[1], right[1]
    combine = operator.and_ if join == "&&" else operator.or_
    outcomes = {combine(_COMPARE[left[0]](x, a), _COMPARE[right[0]](x, b))
                for x in (a - 1, a, a + 1, b - 1, b, b + 1)}
    return outcomes.pop() if len(outcomes) == 1 else None


def _binary(node):
    while node and node.kind() == "parenthesized_expression":
        children = node.named_children()
        node = children[0] if len(children) == 1 else None
    if node and node.kind() == "binary_expression" and all(node.field(key) for key in ("operator", "left", "right")):
        return node


def _bound(node, names):
    expr = _binary(node)
    if expr and expr.field("operator").text() in _COMPARE:
        left, right = expr.field("left").text(), expr.field("right").text()
        symbol = expr.field("operator").text()
        if right in names:
            left, right, symbol = right, left, _REVERSE[symbol]
        if left in names and _DECIMAL.fullmatch(right):
            return left, (symbol, int(right))


def inspect_guard(fn, language, types):
    """Stay in the function's entry block. Never descend into callbacks or branches."""
    body, params = fn.field("body"), fn.field("parameters")
    if not body or not params:
        return
    statements = [n for n in body.named_children() if not n.kind().endswith("comment")]
    while statements and statements[0].kind() in ("statement_list", "expression_statement"):
        statements = [n for n in statements[0].named_children() if not n.kind().endswith("comment")]
    if not statements or statements[0].kind() not in ("if_statement", "if_expression"):
        return
    guard = statements[0]
    expr = _binary(guard.field("condition"))
    if guard.field("initializer") or not expr or expr.field("operator").text() not in ("&&", "||"):
        return
    names = {param["name"] for arg in params.named_children()
             if (param := PARAMETERS[language].fullmatch(arg.text())) and param["type"] in types}
    left = _bound(expr.field("left"), names)
    right = _bound(expr.field("right"), names)
    if not left or not right or left[0] != right[0]:
        return
    join = expr.field("operator")
    result = constant(left[1], join.text(), right[1])
    if result is None:
        return
    start = join.range().start
    yield {
        "rule": "RANGE002" if result else "RANGE001",
        "name": "unconditional-integer-guard" if result else "empty-integer-range",
        "line": start.line + 1, "column": start.column + 1, "reference": None,
        "problem": ("Every integer satisfies this condition." if result else
                    "No integer satisfies this condition."),
        "fix": "Check the comparison signs and the logical operator. Test each boundary and both neighbors.",
    }
