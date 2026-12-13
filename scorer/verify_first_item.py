# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Suggest an empty-input test for two Python first-item access patterns."""
import ast

_CLASSIFIERS = {"isalnum", "isalpha", "isascii", "isdecimal", "isdigit", "isidentifier",
                "islower", "isnumeric", "isprintable", "isspace", "istitle", "isupper"}


def _integer(node, value):
    return isinstance(node, ast.Constant) and type(node.value) is int and node.value == value


def _first(node):
    return isinstance(node, ast.Subscript) and _integer(node.slice, 0)


def _seed(body, params):
    """Only consider a function that opens with a seed and an immediate tail loop."""
    i = int(isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant))
    if len(body) < i + 2 or not isinstance(body[i], (ast.Assign, ast.AnnAssign)):
        return
    value, loop = body[i].value, body[i + 1]
    if isinstance(value, ast.List) and len(value.elts) == 1:
        value = value.elts[0]
    if not (_first(value) and isinstance(value.value, ast.Name) and value.value.id in params):
        return
    if not isinstance(loop, ast.For) or not isinstance(loop.iter, ast.Subscript):
        return
    source, tail = loop.iter.value, loop.iter.slice
    if (isinstance(source, ast.Name) and source.id == value.value.id and isinstance(tail, ast.Slice)
            and _integer(tail.lower, 1) and tail.upper is None and tail.step is None):
        yield value


def _character(expression):
    if isinstance(expression, ast.UnaryOp) and isinstance(expression.op, ast.Not):
        expression = expression.operand
    if (isinstance(expression, ast.Call) and not expression.args and not expression.keywords
            and isinstance(expression.func, ast.Attribute) and expression.func.attr in _CLASSIFIERS
            and _first(expression.func.value)):
        return expression.func.value


def _root(value):
    if isinstance(value, ast.Subscript) and isinstance(value.slice, (ast.Name, ast.Constant)):
        value = value.value
        if isinstance(value, ast.Attribute):
            value = value.value
    return value.id if isinstance(value, ast.Name) else None


def _characters(body, params, seen, guarded, nested=False):
    """Skip complex control flow. A prior check may already establish a nonempty value."""
    for stmt in body:
        condition = isinstance(stmt, ast.If)
        if condition or isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.Return)):
            access = _character(stmt.test if condition else stmt.value)
            if access:
                root = _root(access.value)
                previous = seen if isinstance(access.value, ast.Name) else guarded
                if root in params and root not in previous:
                    yield access
        if condition:
            tested = {n.id for n in ast.walk(stmt.test) if isinstance(n, ast.Name)}
            guarded.update(tested)
            seen.update(tested)
            if not nested:
                yield from _characters(stmt.body, params, seen, guarded, nested=True)
        for node in ast.walk(stmt):
            if isinstance(node, ast.Name):
                seen.add(node.id)
                if not isinstance(node.ctx, ast.Load):
                    guarded.add(node.id)
            elif isinstance(node, ast.Subscript):
                guarded.add(_root(node))
            elif isinstance(node, ast.Attribute) and not isinstance(node.ctx, ast.Load):
                guarded.add(_root(node.value))
            elif isinstance(node, ast.Assert):
                guarded.update(n.id for n in ast.walk(node.test) if isinstance(n, ast.Name))


def inspect_first_item(tree):
    """Yield the zero subscript, never the enclosing assignment or method call."""
    for fn in ast.walk(tree):
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = fn.args
            params = {a.arg for a in (*args.posonlyargs, *args.args, *args.kwonlyargs)}
            yield from _seed(fn.body, params)
            yield from _characters(fn.body, params, set(), set())
