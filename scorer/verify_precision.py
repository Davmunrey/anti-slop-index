# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Spot a float quotient fed back into a loop that checks integer divisibility."""
import ast

from .verify_calls import _bindings

# PEP 238 specifies true division. Independent bug reports from two authors
# document the feedback into divisibility tests in TheAlgorithms/Python.
# https://github.com/TheAlgorithms/Python/pull/15313
# https://github.com/TheAlgorithms/Python/pull/14089


def _terms(test):
    return test.values if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And) else (test,)


def _zero_remainder(test):
    for term in _terms(test):
        if (isinstance(term, ast.Compare) and len(term.ops) == 1 and isinstance(term.ops[0], ast.Eq)
                and isinstance(term.comparators[0], ast.Constant) and type(term.comparators[0].value) is int
                and term.comparators[0].value == 0 and isinstance(term.left, ast.BinOp)
                and isinstance(term.left.op, ast.Mod) and isinstance(term.left.left, ast.Name)):
            divisor = term.left.right
            if isinstance(divisor, ast.Name):
                yield term.left.left.id, divisor.id
            elif isinstance(divisor, ast.Constant) and type(divisor.value) is int and divisor.value > 1:
                yield term.left.left.id, divisor.value


def _quotient(stmt):
    if isinstance(stmt, ast.AugAssign) and isinstance(stmt.op, ast.Div) and isinstance(stmt.target, ast.Name):
        return stmt.target.id, stmt.value, stmt
    if (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name)
            and isinstance(stmt.value, ast.BinOp) and isinstance(stmt.value.op, ast.Div)
            and isinstance(stmt.value.left, ast.Name) and stmt.value.left.id == stmt.targets[0].id):
        return stmt.value.left.id, stmt.value.right, stmt.value


def _guarded(loop):
    """Match one enclosing test or a branch whose alternative exits the loop."""
    guards = set(_zero_remainder(loop.test))
    exits = (ast.Break, ast.Return, ast.Raise)
    if any(isinstance(stmt, exits) for stmt in loop.body):
        return
    for stmt in loop.body:
        if isinstance(stmt, ast.If):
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
                if division := _quotient(child):
                    yield division, inside, advance
            if isinstance(step, ast.Break):
                guards.update(inside)
        elif division := _quotient(stmt):
            yield division, guards, None


def _loops(fn, writes):
    """Only track integer parameters, direct copies and literal trial divisors."""
    args = fn.args.posonlyargs + fn.args.args + fn.args.kwonlyargs
    inputs = {arg.arg for arg in args if isinstance(arg.annotation, ast.Name) and arg.annotation.id == "int"}
    parameters = {arg.arg for arg in args}
    factors = set()
    for stmt in fn.body:
        if isinstance(stmt, ast.Assert):
            for term in _terms(stmt.test):
                if (isinstance(term, ast.Call) and isinstance(term.func, ast.Name) and term.func.id == "isinstance"
                        and len(term.args) == 2 and isinstance(term.args[0], ast.Name)
                        and term.args[0].id in parameters and isinstance(term.args[1], ast.Name)
                        and term.args[1].id == "int"):
                    inputs.add(term.args[0].id)
        elif isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            if isinstance(stmt.value, ast.Name) and stmt.value.id in inputs and writes[stmt.value.id] == 1:
                inputs.add(stmt.targets[0].id)
            elif isinstance(stmt.value, ast.Constant) and type(stmt.value.value) is int and stmt.value.value > 1:
                factors.add(stmt.targets[0].id)
        # Descend through conditionals only. Other scopes own their assignments.
        pending = [stmt]
        while pending:
            node = pending.pop()
            if isinstance(node, ast.If):
                pending.extend(node.orelse)
                pending.extend(node.body)
            elif isinstance(node, ast.While):
                yield node, inputs, factors


def inspect_precision(tree):
    """Yield the division site. Integer intent alone does not establish a failing input."""
    bindings = _bindings(tree)
    if bindings["int"] or bindings["isinstance"] or bindings["*"]:
        return
    for fn in tree.body:
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        writes = _bindings(fn)
        for loop, inputs, factors in _loops(fn, writes):
            for (name, divisor, site), guards, advance in _guarded(loop):
                if name not in inputs or writes[name] != 2:
                    continue
                if isinstance(divisor, ast.Name):
                    key = divisor.id
                    if ((key not in inputs and key not in factors) or key == name
                            or writes[key] != 1 + (key == advance)):
                        continue
                elif isinstance(divisor, ast.Constant) and type(divisor.value) is int:
                    key = divisor.value
                else:
                    continue
                if (name, key) in guards:
                    yield site
