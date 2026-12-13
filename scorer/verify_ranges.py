# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Prove whether an entry guard on declared integer parameters is constant."""
import operator
import re
from itertools import product
from math import prod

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

# Stop before evaluating any part of an unsupported or oversized condition.
_MAX_OPERATIONS = 64
_MAX_STATES = 256
_UNARY = {"unary_expression", "prefix_unary_expression", "unary_op_expression"}


def _evaluate(program, inputs):
    stack = []
    for step in program:
        if step == "!":
            stack[-1] = not stack[-1]
        elif step in ("&&", "||"):
            right, left = stack.pop(), stack.pop()
            stack.append((left and right) if step == "&&" else (left or right))
        else:
            name, symbol, threshold = step
            stack.append(_COMPARE[symbol](inputs[name], threshold))
    return stack[0]


def _classify(program):
    """Cover every truth region, including isolated points and disjoint intervals."""
    domains = {}
    for step in program:
        if isinstance(step, tuple):
            name, _, value = step
            domains.setdefault(name, set()).update((value - 1, value, value + 1))
    # Separate parameters vary independently. Never sample a partial product.
    if prod(map(len, domains.values())) > _MAX_STATES:
        return None
    outcomes = set()
    for values in product(*domains.values()):
        inputs = {name: values[i] for i, name in enumerate(domains)}
        outcomes.add(_evaluate(program, inputs))
        if len(outcomes) == 2:
            return None
    return outcomes.pop()


def constant(left, join, right):
    """Classify a pair of comparisons on a single integer."""
    return _classify([("x", *left), ("x", *right), join])


def _compile(node, names, program, depth=0):
    """Collect postfix operations and return the outer operator for the report."""
    if depth >= _MAX_OPERATIONS or len(program) >= _MAX_OPERATIONS:
        return
    while node and node.kind() == "parenthesized_expression":
        children = node.named_children()
        node = children[0] if len(children) == 1 else None
    if not node:
        return
    if node.kind() in _UNARY:
        children = node.children()
        if len(children) == 2 and children[0].text() == "!" and _compile(children[1], names, program, depth + 1):
            program.append("!")
            return children[0]
        return
    if node.kind() != "binary_expression" or not all(node.field(key) for key in ("operator", "left", "right")):
        return
    token = node.field("operator")
    symbol = token.text()
    if symbol in ("&&", "||"):
        for side in ("left", "right"):
            if not _compile(node.field(side), names, program, depth + 1):
                return
        program.append(symbol)
        return token
    if symbol in _COMPARE:
        left, right = node.field("left").text(), node.field("right").text()
        if right in names:
            left, right, symbol = right, left, _REVERSE[symbol]
        if left in names and _DECIMAL.fullmatch(right):
            program.append((left, symbol, int(right)))
            return token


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
    if guard.field("initializer"):
        return
    names = {param["name"] for arg in params.named_children()
             if (param := PARAMETERS[language].fullmatch(arg.text())) and param["type"] in types}
    program = []
    join = _compile(guard.field("condition"), names, program)
    if not join or not 3 <= len(program) <= _MAX_OPERATIONS:
        return
    result = _classify(program)
    if result is None:
        return
    start = join.range().start
    yield {
        "rule": "RANGE002" if result else "RANGE001",
        "name": "unconditional-integer-guard" if result else "empty-integer-range",
        "line": start.line + 1, "column": start.column + 1, "reference": None,
        "problem": ("This condition holds for every combination of integer inputs." if result else
                    "No combination of integer inputs satisfies this condition."),
        "fix": "Check the comparison signs and the logical operator. Test each boundary and both neighbors.",
    }
