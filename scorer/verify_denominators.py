# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Suggest testing a zero total in percentages and a zero step in elapsed averages."""
import ast

from .verify_calls import _function_declarations


def _path(node):
    """Track only parameters and short attribute chains, never subscripts or calls."""
    parts = ()
    while isinstance(node, ast.Attribute) and len(parts) < 3:
        parts = (node.attr,) + parts
        node = node.value
    return (node.id,) + parts if isinstance(node, ast.Name) else ()


def _scaled(node):
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
        for factor, value in ((node.left, node.right), (node.right, node.left)):
            if isinstance(factor, ast.Constant) and factor.value == 100:
                return value


def _elapsed(node):
    # A clock reading minus a start value, also written as -(start - clock()).
    reverse = isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub)
    if reverse:
        node = node.operand
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub):
        end, start = (node.right, node.left) if reverse else (node.left, node.right)
        return (isinstance(end, ast.Call) and not end.args and not end.keywords
                and _path(end.func) and _path(start))


def _guard_alias(binding, stmt):
    """Match one local alias followed immediately by an assertion or an early exit."""
    if not (isinstance(binding, ast.Assign) and len(binding.targets) == 1
            and isinstance(binding.targets[0], ast.Name)):
        return ()
    if isinstance(stmt, ast.If) and isinstance(stmt.body[0], (ast.Return, ast.Raise)) and not stmt.orelse:
        passed = False
    elif isinstance(stmt, ast.Assert):
        passed = True
    else:
        return ()
    # Walk back from the continuing branch. The test can check either a copy
    # (count = total) or a flag (ready = total > 0) but never an arbitrary call.
    for part in (stmt.test, binding.value):
        node = part
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            node, passed = node.operand, not passed
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            op = node.ops[0]
            if not isinstance(op, (ast.Lt, ast.Gt, ast.NotEq, ast.LtE, ast.GtE, ast.Eq)):
                return ()
            if passed != isinstance(op, (ast.Lt, ast.Gt, ast.NotEq)):
                return ()
            left, right = node.left, node.comparators[0]
            if isinstance(right, ast.Constant) and right.value == 0:
                node = left
            elif isinstance(left, ast.Constant) and left.value == 0:
                node = right
            else:
                return ()
            passed = True
        if part is stmt.test and _path(node) != (binding.targets[0].id,):
            return ()
    return _path(node) if passed else ()


def _ratios(value, inputs, excluded, checked, counters):
    nodes = list(ast.walk(value))
    # Do not speculate about short-circuit evaluation or deferred code.
    if any(isinstance(n, (ast.BoolOp, ast.IfExp, ast.Lambda, ast.comprehension, ast.NamedExpr)) for n in nodes):
        return
    scaled = {_scaled(n) for n in nodes}
    for expr in nodes:
        if not isinstance(expr, ast.BinOp) or not isinstance(expr.op, (ast.Div, ast.FloorDiv)):
            continue
        divisor = _path(expr.right)
        if (not divisor or divisor[0] not in inputs or divisor in checked
                or any(divisor[:i] in excluded for i in range(1, len(divisor) + 1))):
            continue
        amount = _path(expr.left if expr in scaled else _scaled(expr.left))
        if (amount and amount != divisor) or (divisor in counters and _elapsed(expr.left)):
            yield expr


def inspect_denominators(tree):
    """Inspect straight-line calculations only. An earlier check can make zero impossible."""
    for fn in _function_declarations(tree):
        inputs = {arg.arg for arg in fn.args.posonlyargs + fn.args.args + fn.args.kwonlyargs}
        excluded, checked, counters = set(), set(), set()
        for i, stmt in enumerate(fn.body):
            if not isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.Return, ast.Expr,
                                     ast.Assert, ast.If, ast.Pass)):
                break
            if isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.Return)) and stmt.value is not None:
                # A guard on a copy is local to the next expression. An intervening call
                # or update could invalidate the value before the division.
                alias = _guard_alias(fn.body[i - 2], fn.body[i - 1]) if i >= 2 else ()
                protected = checked
                if alias and not any(isinstance(n, ast.Call) for n in ast.walk(stmt.value)):
                    protected = checked | {alias}
                yield from _ratios(stmt.value, inputs, excluded, protected, counters)
            if isinstance(stmt, ast.Return):
                break
            if isinstance(stmt, ast.AugAssign) and isinstance(stmt.op, ast.Add):
                step, target = _path(stmt.value), _path(stmt.target)
                if (len(step) == 1 and step[0] in inputs and step not in excluded and step not in checked
                        and target not in counters):
                    counters.add(target)
                    continue
            # A write can set a lower bound. Keep names in early exits and assertions
            # out of consideration as well, even if the precise condition is unknown.
            nodes = list(ast.walk(stmt))
            if isinstance(stmt, ast.Expr) or any(isinstance(n, (ast.Return, ast.Raise, ast.Assert)) for n in nodes):
                checked.update(_path(n) for n in nodes if isinstance(n, (ast.Name, ast.Attribute)))
            for n in nodes:
                if isinstance(n, (ast.Name, ast.Attribute)) and isinstance(n.ctx, (ast.Store, ast.Del)):
                    excluded.add(_path(n))
