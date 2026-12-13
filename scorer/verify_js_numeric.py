# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Trace a nonnumeric string through small JS and TS range checks without running user code."""
import math
import operator
import re

_FUNCTIONS = ("function_declaration", "function_expression", "arrow_function", "method_definition")
_PARSERS = {"Number", "parseInt", "parseFloat", "Number.parseInt", "Number.parseFloat"}
_COMPARE = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge,
            "===": operator.eq, "!==": operator.ne, "==": operator.eq, "!=": operator.ne}
_PREDICATES = {"Number.isNaN": math.isnan, "isNaN": math.isnan, "isFinite": math.isfinite,
               "Number.isFinite": math.isfinite, "Number.isInteger": math.isfinite,
               "Number.isSafeInteger": math.isfinite}
# The only numbers in the model are NaN and integers in the safe range.
_BUILTINS = {"Number", "parseInt", "parseFloat", "isFinite", "isNaN"}


def _children(node):
    return [c for c in node.named_children() if c.kind() != "comment"]


def _shadowed(root):
    """Stop when a parser could be rebound, including through a destructuring pattern."""
    for ident in root.find_all(any=[{"kind": "identifier"}, {"kind": "shorthand_property_identifier_pattern"}]):
        name = ident.text()
        if "\\" in name:
            return True
        if name in _BUILTINS:
            parent = ident.parent()
            target = parent if parent.kind() == "member_expression" else ident
            if target.parent().field("function") != target:
                return True
    return False


def _nan(value):
    return isinstance(value, float) and math.isnan(value)


def _truth(value, sites):
    if _nan(value):
        sites.append(None)  # Explicit truth tests can intentionally treat NaN as invalid.
        return False
    return bool(value)


def _parse(value):
    if isinstance(value, str):
        return math.nan if value == "?" else int(value)
    raise ValueError


def _value(node, env, sites, depth=0):
    """Resolve only the tested path. Refuse calls and conversions outside the model."""
    if depth >= 32:
        raise ValueError

    def read(child):
        return _value(child, env, sites, depth + 1)

    kind = node.kind()
    if kind == "identifier":
        return env[node.text()]
    if kind == "null":
        return None
    if kind in ("true", "false"):
        return kind == "true"
    if kind == "number" and re.fullmatch(r"0|[1-9][0-9]{0,8}", node.text()):
        return int(node.text())
    if kind == "parenthesized_expression":
        child, = _children(node)
        return read(child)
    if kind == "ternary_expression":
        branch = "consequence" if _truth(read(node.field("condition")), sites) else "alternative"
        return read(node.field(branch))
    if kind == "call_expression":
        callee = node.field("function").text()
        args = _children(node.field("arguments"))
        if callee in ("parseInt", "Number.parseInt") and len(args) == 2 and args[1].text() == "10":
            args.pop()
        arg, = args
        value = read(arg)
        if callee in _PARSERS:
            return _parse(value)
        if callee in _PREDICATES and type(value) in (float, int):
            if _nan(value):
                sites.append(None)
            return _PREDICATES[callee](value)
    if kind == "unary_expression":
        op = node.field("operator").text()
        value = read(node.field("argument"))
        if op == "!":
            return not _truth(value, sites)
        if op == "+":
            return _parse(value)
        if op == "-" and type(value) in (float, int):
            return -value
    if kind == "binary_expression":
        op = node.field("operator").text()
        left = read(node.field("left"))
        if op in ("&&", "||"):
            return read(node.field("right")) if _truth(left, sites) == (op == "&&") else left
        right = read(node.field("right"))
        if op in _COMPARE and type(left) in (int, float) and type(right) in (int, float):
            if _nan(left) or _nan(right):
                sites.append(node if op in ("<", "<=", ">", ">=") else None)
            return _COMPARE[op](left, right)
    raise ValueError


def _path(body, name, sample, sites):
    env = {name: sample}
    if body.kind() != "statement_block":
        return _value(body, env, sites)
    stack = list(reversed(_children(body)))
    while stack:
        stmt = stack.pop()
        kind = stmt.kind()
        if kind in ("statement_block", "else_clause"):
            stack.extend(reversed(_children(stmt)))
        elif kind in ("lexical_declaration", "variable_declaration"):
            for decl in _children(stmt):
                target = decl.field("name")
                if stmt.parent() != body or target.kind() != "identifier" or target.text() in env:
                    raise ValueError
                env[target.text()] = _value(decl.field("value"), env, sites)
        elif kind == "if_statement":
            test = _value(stmt.field("condition"), env, sites)
            branch = stmt.field("consequence" if _truth(test, sites) else "alternative")
            if branch:
                stack.append(branch)
        elif kind == "throw_statement":
            return False
        elif kind == "return_statement":
            args = _children(stmt)
            if not args:
                return False
            return _value(args[0], env, sites)
        else:
            raise ValueError
    raise ValueError


def inspect(root, language):
    """Require evidence that a range check rejects a number but passes NaN."""
    if language not in ("javascript", "typescript", "tsx") or _shadowed(root):
        return
    for fn in root.find_all(any=[{"kind": k} for k in _FUNCTIONS]):
        if (fn.range().end.index - fn.range().start.index > 4096
                or any(c.kind() in ("async", "*") for c in fn.children())):
            continue
        try:
            param, = [fn.field("parameter")] if fn.field("parameter") else _children(fn.field("parameters"))
            match = re.fullmatch(r"([a-zA-Z_$][a-zA-Z_$0-9]*)(?:\s*:\s*string)?", param.text())
            if not match:
                continue
            body, name, sites = fn.field("body"), match[1], []
            result = _path(body, name, "?", sites)
            if not sites or None in sites or not (result is True or _nan(result)):
                continue
            checks = (_path(body, name, s, []) for s in ("0", "-1000000000", "1000000000"))
            if not any(value is False or value is None for value in checks):
                continue
        except (ValueError, KeyError, AttributeError):
            continue
        start = sites[0].range().start
        effect = "returns true" if result is True else "returns NaN"
        yield {"rule": "JS-NUMERIC001", "name": "nan-range-check",
               "line": start.line + 1, "column": start.column + 1, "reference": None,
               "problem": f'The input "?" converts to NaN. Ordered comparisons with NaN are false. This path {effect}.',
               "fix": 'Test "?". Check Number.isFinite on the converted value before testing its range.'}
