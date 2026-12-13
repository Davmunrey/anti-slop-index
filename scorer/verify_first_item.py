# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Suggest an empty-input test for Python first-item access patterns."""
import ast

from .verify_calls import _bindings, _fixed_tuple, _function_declarations

_CLASSIFIERS = {"isalnum", "isalpha", "isascii", "isdecimal", "isdigit", "isidentifier",
                "islower", "isnumeric", "isprintable", "isspace", "istitle", "isupper"}


def _integer(node, value):
    return isinstance(node, ast.Constant) and type(node.value) is int and node.value == value


def _first(node):
    return isinstance(node, ast.Subscript) and _integer(node.slice, 0)


def _plain_call(node, name, count):
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == name
            and len(node.args) == count and not node.keywords)


def _seed(body, params, allow_range):
    """A first element followed by a loop over the remaining elements."""
    if (body and isinstance(body[0], ast.Assign) and len(body[0].targets) == 1
            and isinstance(body[0].targets[0], ast.Name) and body[0].targets[0].id not in params
            and _integer(body[0].value, 0)):
        body = body[1:]  # An independent counter can precede the seed.
    if len(body) < 2 or not isinstance(body[0], (ast.Assign, ast.AnnAssign)):
        return
    value, loop = body[0].value, body[1]
    if isinstance(value, ast.List) and len(value.elts) == 1:
        value = value.elts[0]
    if not (_first(value) and isinstance(value.value, ast.Name) and value.value.id in params):
        return
    if not isinstance(loop, ast.For):
        return
    if allow_range and _plain_call(loop.iter, "range", 2):
        start, stop = loop.iter.args
        if (_integer(start, 1) and _plain_call(stop, "len", 1)
                and isinstance(stop.args[0], ast.Name) and stop.args[0].id == value.value.id):
            yield value
        return
    if not isinstance(loop.iter, ast.Subscript):
        return
    source, tail = loop.iter.value, loop.iter.slice
    if (isinstance(source, ast.Name) and source.id == value.value.id and isinstance(tail, ast.Slice)
            and _integer(tail.lower, 1) and tail.upper is None and tail.step is None):
        yield value


def _opening_record(body, params, strings):
    """Match an unconditional first record or the initial of a declared string."""
    if not body or not isinstance(body[0], (ast.Assign, ast.AnnAssign, ast.Return)):
        return
    stmt = body[0]
    value = stmt.value
    unpack = (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
              and isinstance(stmt.targets[0], ast.Tuple) and len(stmt.targets[0].elts) > 1
              and all(isinstance(item, ast.Name) for item in stmt.targets[0].elts))
    if isinstance(value, ast.Subscript) and isinstance(value.slice, ast.Constant) and isinstance(value.slice.value, str):
        access = value.value
    elif (isinstance(value, ast.Call) and not value.args and not value.keywords
          and isinstance(value.func, ast.Attribute) and value.func.attr in {"strip", "lstrip", "rstrip", "casefold"}):
        access = value.func.value
    elif unpack:
        access = value
    elif strings and isinstance(stmt, ast.Return):
        # Restrict concatenation to a literal prefix or suffix. Never cross a conditional.
        if isinstance(value, ast.BinOp) and isinstance(value.op, ast.Add):
            left, right = value.left, value.right
            if isinstance(left, ast.Constant):
                left, right = right, left
            if not isinstance(right, ast.Constant) or not isinstance(right.value, str):
                return
            value = left
        if (isinstance(value, ast.Call) and not value.args and not value.keywords
                and isinstance(value.func, ast.Attribute) and value.func.attr in {"upper", "lower"}):
            value = value.func.value
        access, params = value, strings
    else:
        return
    if _first(access) and isinstance(access.value, ast.Name) and access.value.id in params:
        return access


def _trimmed(body, params):
    """Whitespace-only text can become empty, even when the input was nonempty."""
    if (len(body) < 2 or not isinstance(body[0], ast.Assign) or len(body[0].targets) != 1
            or not isinstance(body[0].targets[0], ast.Name) or not isinstance(body[1], ast.Return)):
        return
    trim, value = body[0].value, body[1].value
    if not (isinstance(trim, ast.Call) and not trim.args and not trim.keywords
            and isinstance(trim.func, ast.Attribute) and trim.func.attr in {"strip", "lstrip", "rstrip"}
            and isinstance(trim.func.value, ast.Name) and trim.func.value.id in params):
        return
    if (isinstance(value, ast.Call) and not value.args and not value.keywords
            and isinstance(value.func, ast.Attribute) and value.func.attr in _CLASSIFIERS | {"upper", "lower"}):
        value = value.func.value
    if _first(value) and isinstance(value.value, ast.Name) and value.value.id == body[0].targets[0].id:
        yield value


def _character(expression):
    if isinstance(expression, ast.UnaryOp) and isinstance(expression.op, ast.Not):
        expression = expression.operand
    if (isinstance(expression, ast.Compare) and len(expression.ops) == 1
            and isinstance(expression.ops[0], (ast.Eq, ast.NotEq))):
        left, right = expression.left, expression.comparators[0]
        if isinstance(left, ast.Constant):
            left, right = right, left
        if (_first(left) and isinstance(right, ast.Constant) and isinstance(right.value, str)
                and len(right.value) == 1):
            return left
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


def _empty(test, allow_len):
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        return test.operand
    if (allow_len and isinstance(test, ast.Compare) and len(test.ops) == 1
            and isinstance(test.ops[0], ast.Eq) and _integer(test.comparators[0], 0)
            and isinstance(test.left, ast.Call) and isinstance(test.left.func, ast.Name)
            and test.left.func.id == "len" and len(test.left.args) == 1 and not test.left.keywords):
        return test.left.args[0]


def _checked_pair(binding, guard, value, allow_len):
    """A copy followed by checks of both the sequence and the exact first entry."""
    if not (_first(value) and isinstance(value.value, ast.Name)
            and isinstance(binding, ast.Assign) and len(binding.targets) == 1
            and isinstance(binding.targets[0], ast.Name) and isinstance(binding.value, ast.Name)
            and binding.value.id == value.value.id and isinstance(guard, ast.If) and not guard.orelse
            and isinstance(guard.body[0], (ast.Return, ast.Raise)) and isinstance(guard.test, ast.BoolOp)
            and isinstance(guard.test.op, ast.Or) and len(guard.test.values) == 2):
        return False
    row, entry = (_empty(test, allow_len) for test in guard.test.values)
    return (isinstance(row, ast.Name) and row.id == binding.targets[0].id and _first(entry)
            and isinstance(entry.value, ast.Name) and entry.value.id == row.id)


def _characters(body, params, seen, guarded, allow_len, nested=False):
    """Skip complex control flow. A prior check may already establish a nonempty value."""
    for i, stmt in enumerate(body):
        condition = isinstance(stmt, ast.If)
        if condition or isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.Return)):
            access = _character(stmt.test if condition else stmt.value)
            if access:
                root = _root(access.value)
                previous = seen if isinstance(access.value, ast.Name) else guarded
                if (root in params and root not in previous
                        and not (i >= 2 and _checked_pair(body[i - 2], body[i - 1], access.value, allow_len))):
                    yield access
        if isinstance(stmt, (ast.Return, ast.Raise)):
            break
        if condition:
            tested = {n.id for n in ast.walk(stmt.test) if isinstance(n, ast.Name)}
            guarded.update(tested)
            seen.update(tested)
            if not nested:
                yield from _characters(stmt.body, params, seen, guarded, allow_len, nested=True)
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
    bindings = _bindings(tree)
    allow_len = not (bindings["len"] or bindings["*"])
    for fn in _function_declarations(tree):
        args = fn.args
        arguments = args.posonlyargs + args.args + args.kwonlyargs
        params = {a.arg for a in arguments}
        strings = {a.arg for a in arguments if isinstance(a.annotation, ast.Name) and a.annotation.id == "str"
                   and not bindings["str"] and not bindings["*"]}
        body = fn.body
        if isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
            body = body[1:]
        fixed = {a.arg for a in arguments if _fixed_tuple(a.annotation, bindings)}
        record = _opening_record(body, params - fixed, strings)
        if record:
            yield record
        else:
            yield from _seed(body, params - fixed, allow_len and not bindings["range"])
        yield from _trimmed(body, params)
        # A nonempty tuple can still contain an empty string at index zero.
        yield from _characters(body, params, fixed, set(), allow_len)
