# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Spot true division followed by an integer operation or a divisibility test."""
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
        elif isinstance(term, ast.UnaryOp) and isinstance(term.op, ast.Not) and not on_false:
            term = term.operand
        elif not on_false:
            continue
        if isinstance(term, ast.BinOp) and isinstance(term.op, ast.Mod) and isinstance(term.left, ast.Name):
            divisor = term.right
            if isinstance(divisor, ast.Name):
                yield term.left.id, divisor.id
            elif isinstance(divisor, ast.Constant) and type(divisor.value) is int and divisor.value > 1:
                yield term.left.id, divisor.value


def _cast(value):
    if (isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == "int"
            and len(value.args) == 1 and not value.keywords):
        return value.args[0]


def _quotient(stmt):
    if isinstance(stmt, ast.AugAssign) and isinstance(stmt.op, ast.Div) and isinstance(stmt.target, ast.Name):
        return stmt.target.id, stmt.value, stmt
    if not (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name)):
        return
    value = _cast(stmt.value) or stmt.value
    if (isinstance(value, ast.BinOp) and isinstance(value.op, ast.Div)
            and isinstance(value.left, ast.Name) and value.left.id == stmt.targets[0].id):
        return value.left.id, value.right, value


def _digit_indexes(stmt):
    """Read integer remainders used as indexes before a truncating division."""
    if not isinstance(stmt, (ast.Assign, ast.AugAssign, ast.Expr)):
        return
    nodes = list(ast.walk(stmt.value))
    if any(isinstance(n, (ast.Lambda, ast.comprehension, ast.NamedExpr, ast.IfExp)) for n in nodes):
        return
    for node in nodes:
        if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.BinOp):
            yield from _zero_remainder(node.slice, on_false=True)


def _guarded(loop):
    """Match one enclosing test or a branch whose alternative exits the loop."""
    guards = set(_zero_remainder(loop.test)) if isinstance(loop, ast.While) else set()
    digits = set()
    exits = (ast.Break, ast.Return, ast.Raise)
    if any(isinstance(stmt, exits) for stmt in loop.body):
        return
    for stmt in loop.body:
        if isinstance(stmt, ast.Continue):
            break
        if isinstance(stmt, ast.If):
            if (not stmt.orelse and len(stmt.body) == 1
                    and isinstance(stmt.body[0], (ast.Break, ast.Continue, ast.Return, ast.Raise))):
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
                    yield division, inside, advance, ()
            if isinstance(step, ast.Break):
                guards.update(inside)
        elif division := _quotient(stmt):
            yield division, guards, None, digits if _cast(stmt.value) else ()
        elif isinstance(loop, ast.While):
            digits.update(_digit_indexes(stmt))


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


def _trial_factor(stmt):
    """Match iteration over literal integer factors. Keep the name local to this loop."""
    if (isinstance(stmt, ast.For) and isinstance(stmt.target, ast.Name)
            and isinstance(stmt.iter, (ast.List, ast.Tuple)) and stmt.iter.elts
            and all(_small(n) and n.value > 1 for n in stmt.iter.elts)):
        return stmt.target.id


def _integer_result(result, loop, counters, writes):
    """Return evidence for an unannotated dividend, in addition to a divisibility check."""
    if isinstance(result, ast.Name):
        # A returned loop counter is evidence for counting factors of the dividend.
        if (result.id in counters and writes[result.id] == 2
                and any(isinstance(s, ast.AugAssign) and isinstance(s.op, ast.Add)
                        and isinstance(s.target, ast.Name) and s.target.id == result.id
                        and _small(s.value, 1) and s.value.value == 1 for s in loop.body)):
            return True
        return result.id
    if isinstance(result, ast.Constant) and type(result.value) is bool:
        return any(isinstance(s, ast.If) and isinstance(s.body[0], ast.Return)
                   and isinstance(s.body[0].value, ast.Constant) and s.body[0].value.value is not result.value
                   and type(s.body[0].value.value) is bool and list(_zero_remainder(s.test, on_false=True))
                   for s in loop.body)
    if (isinstance(result, ast.Compare) and len(result.ops) == 1 and isinstance(result.ops[0], (ast.Eq, ast.NotEq))
            and _small(result.comparators[0])):
        result = result.left
    else:
        result = _cast(result)
    if isinstance(result, ast.BinOp) and isinstance(result.op, ast.Mod) and _small(result.right):
        result = result.left
    if isinstance(result, ast.Name):
        return result.id


def _loops(fn, inputs, parameters, writes, bindings):
    """Keep local evidence in source order. Reject competing assignments at use."""
    factors, replaced, counters, bounded = set(), set(), set(), set()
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
                    bounded.discard(target)
            elif isinstance(stmt.value, ast.Constant) and type(stmt.value.value) is int and stmt.value.value > 1:
                factors.add(stmt.targets[0].id)
            elif _small(stmt.value, 0):
                counters.add(stmt.targets[0].id)
        bound = _bounded_after(stmt, bindings)
        if bound in parameters or bound in inputs:
            bounded.add(bound)
        # Descend through conditionals and at most one literal factor loop.
        trial = _trial_factor(stmt)
        pending = [stmt]
        while pending:
            node = pending.pop()
            if isinstance(node, ast.If):
                pending.extend(node.orelse)
                pending.extend(node.body)
                continue
            if trial and node is stmt:
                pending.extend(node.body)
                if len(stmt.iter.elts) < 2:
                    continue
            elif not isinstance(node, ast.While) and not _repeated_range(node, inputs, writes, bindings):
                continue
            following = fn.body[i + 1] if i + 1 < len(fn.body) else None
            result = following.value if isinstance(following, ast.Return) else None
            evidence = _integer_result(result, node, counters, writes)
            yield node, factors, trial, evidence, replaced, bounded


def _rounding_names(tree, bindings):
    """Resolve unambiguous math imports in the module or function."""
    names = set()
    for stmt in tree.body:
        if isinstance(stmt, ast.Import):
            for alias in stmt.names:
                name = alias.asname or alias.name
                if alias.name == "math" and bindings[name] == 1:
                    names.update((name, op) for op in ("ceil", "floor", "trunc"))
        elif isinstance(stmt, ast.ImportFrom) and stmt.module == "math" and not stmt.level:
            for alias in stmt.names:
                name = alias.asname or alias.name
                if alias.name in ("ceil", "floor", "trunc") and bindings[name] == 1:
                    names.add((name,))
    return names


def _integer_value(value, rounding):
    if isinstance(value, ast.BinOp) and isinstance(value.op, ast.Mod) and _small(value.right) and value.right.value > 1:
        return value.left
    if isinstance(value, ast.Call) and not value.keywords:
        func = value.func
        if not value.args and isinstance(func, ast.Attribute) and func.attr == "is_integer":
            return func.value
        if len(value.args) != 1:
            return
        if isinstance(func, ast.Name) and (func.id,) in rounding:
            return value.args[0]
        if (isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name)
                and (func.value.id, func.attr) in rounding):
            return value.args[0]
    return _cast(value)


def _returned_divisions(fn, rounding):
    """Follow up to two adjacent assignments into a discrete result."""
    if not isinstance(fn.body[-1], ast.Return):
        return
    final = fn.body[-1].value
    for value in final.elts if isinstance(final, ast.Tuple) else (final,):
        if isinstance(value, ast.Compare):
            value = value.left
        inner = _integer_value(value, rounding)
        aliases = []
        for prev in reversed(fn.body[-3:-1]):
            alias = inner or value
            if not (isinstance(alias, ast.Name) and isinstance(prev, ast.Assign)
                    and len(prev.targets) == 1 and isinstance(prev.targets[0], ast.Name)
                    and prev.targets[0].id == alias.id):
                break
            aliases.append(alias.id)
            if inner:
                inner = prev.value
            else:
                value = prev.value
                inner = _integer_value(value, rounding)
        if isinstance(inner, ast.BinOp) and isinstance(inner.op, ast.Div):
            predicate = isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) and not value.args
            yield inner, aliases, predicate


def _integer_return(fn, inputs, untyped, writes, bindings, divisions):
    """Require unchanged integer operands or a second indication of integer intent."""
    seen = set()
    bounded = {_bounded_after(stmt, bindings) for stmt in fn.body} if divisions else set()
    for expr, aliases, predicate in divisions:
        if expr in seen or any(writes[name] != 1 for name in aliases):
            continue
        seen.add(expr)
        numerator, factor = expr.left, expr.right
        if isinstance(factor, ast.Name):
            if writes[factor.id] != 1 or not (factor.id in inputs or predicate and factor.id in untyped):
                continue
        elif not (_small(factor) and factor.value > 1):
            continue
        if isinstance(numerator, ast.Name):
            name = numerator.id
            if isinstance(factor, ast.Name) and factor.id == name:
                continue
            if name not in inputs and not (name in untyped and (predicate or _small(factor))):
                continue
            if writes[name] != 1 or name in bounded:
                continue
        elif isinstance(numerator, ast.BinOp) and isinstance(numerator.op, (ast.Add, ast.Sub, ast.Mult)):
            operands = numerator.left, numerator.right
            if (not any(isinstance(x, ast.Name) for x in operands)
                    or isinstance(numerator.op, ast.Mult) and any(_small(x, 0) for x in operands)
                    or not all(_small(x) or isinstance(x, ast.Name) and x.id in inputs and writes[x.id] == 1
                               for x in operands)):
                continue
        else:
            continue
        yield expr


def _has_loop(fn):
    pending = list(fn.body)
    while pending:
        stmt = pending.pop()
        if isinstance(stmt, (ast.For, ast.While)):
            return True
        if isinstance(stmt, ast.If):
            pending.extend(stmt.body)
            pending.extend(stmt.orelse)
    return False


def _unannotated(fn):
    """Exclude explicit non-integer return types and parameters with fractional defaults."""
    if fn.returns and not (isinstance(fn.returns, ast.Name) and fn.returns.id in ("int", "bool")):
        return set()
    positional = fn.args.posonlyargs + fn.args.args
    defaults = [None] * (len(positional) - len(fn.args.defaults)) + fn.args.defaults
    defaults.extend(fn.args.kw_defaults)
    return {arg.arg for i, arg in enumerate(positional + fn.args.kwonlyargs)
            if arg.annotation is None and (defaults[i] is None or _small(defaults[i]))}


def inspect_precision(tree):
    """Yield the division site. Integer intent alone does not establish a failing input."""
    bindings = None
    for fn in _function_declarations(tree):
        args = fn.args.posonlyargs + fn.args.args + fn.args.kwonlyargs
        inputs = {arg.arg for arg in args if isinstance(arg.annotation, ast.Name) and arg.annotation.id == "int"}
        untyped = _unannotated(fn)
        if not inputs and not untyped and not any(isinstance(stmt, ast.Assert) for stmt in fn.body):
            continue
        if bindings is None:
            bindings = _bindings(tree)
            if bindings["int"] or bindings["isinstance"] or bindings["*"]:
                return
            rounding = _rounding_names(tree, bindings)
            if not bindings["round"]:
                rounding.add(("round",))
        imported = _rounding_names(fn, bindings)
        divisions = list(_returned_divisions(fn, rounding | imported if imported else rounding))
        has_loop = _has_loop(fn)
        if not divisions and not has_loop:
            continue
        writes = _bindings(fn)
        yield from _integer_return(fn, inputs, untyped, writes, bindings, divisions)
        if not has_loop:
            continue
        parameters = {arg.arg for arg in args}
        for loop, factors, trial, evidence, replaced, bounded in _loops(fn, inputs, parameters, writes, bindings):
            local = {_interval(term) for term in _terms(loop.test)} if isinstance(loop, ast.While) else set()
            for (name, divisor, site), guards, advance, digits in _guarded(loop):
                # An unannotated input needs another signal beyond a remainder test.
                if isinstance(divisor, ast.Name):
                    key = divisor.id
                elif isinstance(divisor, ast.Constant) and type(divisor.value) is int:
                    key = divisor.value
                    if (name in bounded or name in local) and 1 < key <= _EXACT:
                        continue
                else:
                    continue
                indexed = (name, key) in digits
                inferred = name in untyped and (evidence is True or evidence == name or indexed)
                if (name not in inputs and not inferred) or writes[name] != 2 + (name in replaced):
                    continue
                if isinstance(divisor, ast.Name):
                    known = key in inputs or key in factors or key == trial or (inferred and key in untyped)
                    if not known or key == name or writes[key] != 1 + (key == advance):
                        continue
                if (name, key) in guards or indexed:
                    yield site
