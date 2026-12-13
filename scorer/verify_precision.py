# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Spot a float quotient fed back into a loop that checks integer divisibility."""
import ast

from .verify_calls import _bindings, _function_declarations

# PEP 238 specifies true division. Independent bug reports from two authors
# document the feedback into divisibility tests in TheAlgorithms/Python.
# https://github.com/TheAlgorithms/Python/pull/15313
# https://github.com/TheAlgorithms/Python/pull/14089


def _terms(test):
    return test.values if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And) else (test,)


def _zero_remainder(test, *, on_false=False):
    """Match divisibility on a true branch or after a direct exit on a nonzero remainder."""
    # A failed conjunction does not tell us which term was false.
    comparison = ast.NotEq if on_false else ast.Eq
    for term in (test,) if on_false else _terms(test):
        if isinstance(term, ast.Compare) and len(term.ops) == 1 and isinstance(term.ops[0], comparison):
            left, right = term.left, term.comparators[0]
            if isinstance(left, ast.Constant):
                left, right = right, left
            if not (isinstance(right, ast.Constant) and type(right.value) is int and right.value == 0):
                continue
            term = left
        elif not on_false:
            continue
        if isinstance(term, ast.BinOp) and isinstance(term.op, ast.Mod) and isinstance(term.left, ast.Name):
            divisor = term.right
            if isinstance(divisor, ast.Name):
                yield term.left.id, divisor.id
            elif isinstance(divisor, ast.Constant) and type(divisor.value) is int and divisor.value > 1:
                yield term.left.id, divisor.value


def _quotient(stmt):
    if isinstance(stmt, ast.AugAssign) and isinstance(stmt.op, ast.Div) and isinstance(stmt.target, ast.Name):
        return stmt.target.id, stmt.value, stmt
    if not (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name)):
        return
    value = stmt.value
    if (isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == "int"
            and len(value.args) == 1 and not value.keywords):
        value = value.args[0]
    if (isinstance(value, ast.BinOp) and isinstance(value.op, ast.Div)
            and isinstance(value.left, ast.Name) and value.left.id == stmt.targets[0].id):
        return value.left.id, value.right, value


def _guarded(loop):
    """Match one enclosing test or a branch whose alternative exits the loop."""
    guards = set(_zero_remainder(loop.test)) if isinstance(loop, ast.While) else set()
    exits = (ast.Break, ast.Return, ast.Raise)
    if any(isinstance(stmt, exits) for stmt in loop.body):
        return
    for stmt in loop.body:
        if isinstance(stmt, ast.Continue):
            break
        if isinstance(stmt, ast.If):
            if (not stmt.orelse and len(stmt.body) == 1
                    and isinstance(stmt.body[0], (ast.Break, ast.Continue))):
                guards.update(_zero_remainder(stmt.test, on_false=True))
                continue
            inside = set(_zero_remainder(stmt.test))
            # A trial divisor can advance on the branch that skips division.
            step = stmt.orelse[0] if len(stmt.orelse) == 1 else None
            advance = None
            if (isinstance(step, ast.AugAssign) and isinstance(step.op, ast.Add)
                    and isinstance(step.target, ast.Name) and isinstance(step.value, ast.Constant)
                    and type(step.value.value) is int):
                advance = step.target.id
            if any(isinstance(child, exits) for child in stmt.body):
                continue
            for child in stmt.body:
                if isinstance(child, ast.Continue):
                    break
                if division := _quotient(child):
                    yield division, inside, advance
            if isinstance(step, ast.Break):
                guards.update(inside)
        elif division := _quotient(stmt):
            yield division, guards, None


# Binary64 represents every integer up to and including 2**53 exactly.
_EXACT = 1 << 53


def _small(node, limit=_EXACT):
    return isinstance(node, ast.Constant) and type(node.value) is int and 0 <= node.value <= limit


def _interval(test):
    """Recognize a complete literal interval such as 0 < n <= 1024."""
    if (isinstance(test, ast.Compare) and len(test.ops) == 2
            and all(isinstance(op, (ast.Lt, ast.LtE)) for op in test.ops)
            and _small(test.left) and isinstance(test.comparators[0], ast.Name)
            and _small(test.comparators[1]) and test.left.value <= test.comparators[1].value):
        return test.comparators[0].id


def _bounded_after(stmt, bindings):
    """Only trust a direct exit on every value outside a closed integer range."""
    if not (isinstance(stmt, ast.If) and not stmt.orelse and len(stmt.body) == 1
            and isinstance(stmt.body[0], (ast.Return, ast.Raise))):
        return
    test = stmt.test
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        return _interval(test.operand)
    if (isinstance(test, ast.Compare) and len(test.ops) == 1 and isinstance(test.ops[0], ast.NotIn)
            and isinstance(test.left, ast.Name) and isinstance(test.comparators[0], ast.Call)):
        call = test.comparators[0]
        if (isinstance(call.func, ast.Name) and call.func.id == "range" and not bindings["range"]
                and len(call.args) == 1 and not call.keywords and _small(call.args[0])):
            return test.left.id
    if not (isinstance(test, ast.BoolOp) and isinstance(test.op, ast.Or) and len(test.values) == 2):
        return
    for low, high in (test.values, test.values[::-1]):
        if not (isinstance(low, ast.Compare) and len(low.ops) == 1 and isinstance(low.ops[0], (ast.Lt, ast.LtE))
                and isinstance(low.left, ast.Name) and _small(low.comparators[0])
                and isinstance(high, ast.Compare) and len(high.ops) == 1
                and isinstance(high.ops[0], (ast.Gt, ast.GtE)) and _small(high.comparators[0])):
            continue
        name, value = low.left.id, high.left
        if isinstance(value, ast.Name) and value.id == name:
            return name
        if isinstance(value, ast.Call) and not value.keywords:
            if (isinstance(value.func, ast.Name) and value.func.id == "abs" and not bindings["abs"]
                    and len(value.args) == 1 and isinstance(value.args[0], ast.Name) and value.args[0].id == name):
                return name
            if (isinstance(value.func, ast.Attribute) and value.func.attr == "bit_length" and not value.args
                    and isinstance(value.func.value, ast.Name) and value.func.value.id == name
                    and _small(high.comparators[0], 53)):
                return name


def _repeated_range(node, inputs, writes, bindings):
    """A literal count of at least two or an unchanged integer input can repeat."""
    if not (isinstance(node, ast.For) and isinstance(node.target, ast.Name)
            and isinstance(node.iter, ast.Call) and isinstance(node.iter.func, ast.Name)
            and node.iter.func.id == "range" and not bindings["range"]
            and len(node.iter.args) == 1 and not node.iter.keywords):
        return False
    count = node.iter.args[0]
    return ((isinstance(count, ast.Constant) and type(count.value) is int and count.value >= 2)
            or (isinstance(count, ast.Name) and count.id in inputs and writes[count.id] == 1))


def _loops(fn, inputs, parameters, writes, bindings):
    """Only track integer parameters, direct copies and literal trial divisors."""
    factors, replaced = set(), set()
    for i, stmt in enumerate(fn.body):
        if isinstance(stmt, ast.Assert):
            for term in _terms(stmt.test):
                if (isinstance(term, ast.Call) and isinstance(term.func, ast.Name) and term.func.id == "isinstance"
                        and len(term.args) == 2 and isinstance(term.args[0], ast.Name)
                        and term.args[0].id in parameters and isinstance(term.args[1], ast.Name)
                        and term.args[1].id == "int"):
                    inputs.add(term.args[0].id)
        elif isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            if isinstance(stmt.value, ast.Name) and stmt.value.id in inputs and writes[stmt.value.id] == 1:
                target = stmt.targets[0].id
                inputs.add(target)
                if target in parameters:
                    replaced.add(target)
            elif isinstance(stmt.value, ast.Constant) and type(stmt.value.value) is int and stmt.value.value > 1:
                factors.add(stmt.targets[0].id)
        # Descend through conditionals only. Other scopes own their assignments.
        pending = [stmt]
        while pending:
            node = pending.pop()
            if isinstance(node, ast.If):
                pending.extend(node.orelse)
                pending.extend(node.body)
            elif isinstance(node, ast.While) or _repeated_range(node, inputs, writes, bindings):
                previous = fn.body[i - 1] if i and node is stmt else None
                yield node, factors, previous, replaced


def inspect_precision(tree):
    """Yield the division site. Integer intent alone does not establish a failing input."""
    bindings = None
    for fn in _function_declarations(tree):
        args = fn.args.posonlyargs + fn.args.args + fn.args.kwonlyargs
        inputs = {arg.arg for arg in args if isinstance(arg.annotation, ast.Name) and arg.annotation.id == "int"}
        if not inputs and not any(isinstance(stmt, ast.Assert) for stmt in fn.body):
            continue
        if bindings is None:
            bindings = _bindings(tree)
            if bindings["int"] or bindings["isinstance"] or bindings["*"]:
                return
        writes = _bindings(fn)
        parameters = {arg.arg for arg in args}
        for loop, factors, previous, replaced in _loops(fn, inputs, parameters, writes, bindings):
            bounded = {_interval(term) for term in _terms(loop.test)} if isinstance(loop, ast.While) else set()
            bounded.add(_bounded_after(previous, bindings))
            for (name, divisor, site), guards, advance in _guarded(loop):
                # A direct copy over a parameter adds a binding and invalidates any earlier guard.
                if name not in inputs or writes[name] != 2 + (name in replaced):
                    continue
                if isinstance(divisor, ast.Name):
                    key = divisor.id
                    if ((key not in inputs and key not in factors) or key == name
                            or writes[key] != 1 + (key == advance)):
                        continue
                elif isinstance(divisor, ast.Constant) and type(divisor.value) is int:
                    key = divisor.value
                    # An exact multiple divided by this factor stays integral and can only shrink.
                    if name in bounded and 1 < key <= _EXACT:
                        continue
                else:
                    continue
                if (name, key) in guards:
                    yield site
