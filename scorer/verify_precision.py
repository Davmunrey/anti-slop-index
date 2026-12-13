# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Trace potential floating point loss into integer operations and decisions."""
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


def _digit_indexes(stmt, previous):
    """Read integer remainders used as indexes before a truncating division."""
    if not isinstance(stmt, (ast.Assign, ast.AugAssign, ast.Expr)):
        return
    nodes = list(ast.walk(stmt.value))
    if any(isinstance(n, (ast.Lambda, ast.comprehension, ast.NamedExpr, ast.IfExp)) for n in nodes):
        return
    for node in nodes:
        if not isinstance(node, ast.Subscript):
            continue
        index = node.slice
        if (isinstance(index, ast.Name) and isinstance(previous, ast.Assign)
                and len(previous.targets) == 1 and isinstance(previous.targets[0], ast.Name)
                and previous.targets[0].id == index.id):
            index = previous.value
        if isinstance(index, ast.BinOp):
            yield from _zero_remainder(index, on_false=True)


def _guarded(loop):
    """Match one enclosing test or a branch whose alternative exits the loop."""
    guards = set(_zero_remainder(loop.test)) if isinstance(loop, ast.While) else set()
    digits = set()
    exits = (ast.Break, ast.Return, ast.Raise)
    if any(isinstance(stmt, exits) for stmt in loop.body):
        return
    for i, stmt in enumerate(loop.body):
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
            digits.update(_digit_indexes(stmt, loop.body[i - 1] if i else None))


# Binary64 represents every integer up to and including 2**53 exactly.
_EXACT = 1 << 53


def _small(node, limit=_EXACT):
    return isinstance(node, ast.Constant) and type(node.value) is int and 0 <= node.value <= limit


def _scale(value):
    """Recognize positive integer scales with strictly bounded literal arithmetic."""
    if _small(value):
        return value.value > 1
    if isinstance(value, ast.BinOp) and _small(value.left) and _small(value.right, 53) and value.right.value:
        base, exponent = value.left.value, value.right.value
        if isinstance(value.op, ast.LShift):
            return 1 < base << exponent <= _EXACT
        if isinstance(value.op, ast.Pow) and base > 1 and (base.bit_length() - 1) * exponent <= 53:
            return base ** exponent <= _EXACT
    return False


def _upper_bound(value, minimum=0):
    """Recognize common bit-width limits without computing an input-sized integer."""
    if _small(value):
        return minimum <= value.value
    if (isinstance(value, ast.BinOp) and _small(value.right, 53) and _small(value.left, 2)
            and (isinstance(value.op, ast.Pow) and value.left.value == 2
                 or isinstance(value.op, ast.LShift) and value.left.value == 1)):
        return minimum <= 1 << value.right.value
    return False


def _interval(test):
    """Recognize a complete literal interval such as 0 < n <= 1024."""
    if (isinstance(test, ast.Compare) and len(test.ops) == 2
            and all(isinstance(op, (ast.Lt, ast.LtE)) for op in test.ops)
            and _small(test.left) and isinstance(test.comparators[0], ast.Name)
            and _upper_bound(test.comparators[1], test.left.value)):
        return test.comparators[0].id


def _rejected_intervals(stmt):
    if (isinstance(stmt, ast.If) and not stmt.orelse and len(stmt.body) == 1
            and isinstance(stmt.body[0], (ast.Return, ast.Raise))
            and isinstance(stmt.test, ast.UnaryOp) and isinstance(stmt.test.op, ast.Not)):
        return _terms(stmt.test.operand)
    return ()


def _sum_limits(fn):
    """Only a successful conjunction establishes every nonnegative interval."""
    limits = {}
    for stmt in fn.body:
        for term in _rejected_intervals(stmt):
            if name := _interval(term):
                high = term.comparators[1]
                # _interval accepts literals or powers of two up to 2**53.
                upper = high.value if _small(high) else 1 << high.right.value
                limits[name] = (stmt.end_lineno, upper - int(isinstance(term.ops[-1], ast.Lt)))
    return limits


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
                and isinstance(high.ops[0], (ast.Gt, ast.GtE)) and _upper_bound(high.comparators[0])):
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


def _rounding_names(tree, bindings, operations=("ceil", "floor", "trunc")):
    """Resolve unambiguous math imports in the module or function."""
    names = set()
    for stmt in tree.body:
        if isinstance(stmt, ast.Import):
            for alias in stmt.names:
                name = alias.asname or alias.name
                if alias.name == "math" and bindings[name] == 1:
                    names.update((name, op) for op in operations)
        elif isinstance(stmt, ast.ImportFrom) and stmt.module == "math" and not stmt.level:
            for alias in stmt.names:
                name = alias.asname or alias.name
                if alias.name in operations and bindings[name] == 1:
                    names.add((name,))
    return names


def _resolved(func, names):
    return ((isinstance(func, ast.Name) and (func.id,) in names)
            or (isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name)
                and (func.value.id, func.attr) in names))


def _integer_value(value, rounding):
    if isinstance(value, ast.BinOp) and isinstance(value.op, ast.Mod) and _small(value.right) and value.right.value > 1:
        return value.left
    if isinstance(value, ast.Call) and not value.keywords:
        func = value.func
        if not value.args and isinstance(func, ast.Attribute) and func.attr == "is_integer":
            return func.value
        if len(value.args) == 1 and _resolved(func, rounding):
            return value.args[0]
    return _cast(value)


def _returned_values(fn, rounding):
    """Follow a returned integer through containers, arithmetic and two local stores."""
    if not isinstance(fn.body[-1], ast.Return):
        return
    # A pure range check can reject the result after the division already ran.
    # Retain the assignment but check the order of the guards at the use site.
    stores = []
    for stmt in reversed(fn.body[:-1]):
        intervals = _rejected_intervals(stmt)
        if intervals and all(_interval(term) for term in intervals):
            continue
        stores.append(stmt)
        if len(stores) == 2:
            break
    pending = [(fn.body[-1].value, (), False, None)]
    seen = set()
    while pending:
        value, aliases, discrete, mode = pending.pop()
        key = value, discrete, mode
        if key in seen:
            continue
        seen.add(key)
        if isinstance(value, ast.Name) and len(aliases) < len(stores):
            prev = stores[len(aliases)]
            if (isinstance(prev, ast.Assign) and len(prev.targets) == 1
                    and isinstance(prev.targets[0], ast.Name) and prev.targets[0].id == value.id):
                pending.append((prev.value, aliases + (value.id,), discrete, mode))
        elif isinstance(value, ast.BinOp) and isinstance(value.op, ast.Div):
            if discrete:
                yield value, aliases, mode
        elif inner := _integer_value(value, rounding):
            mode = None
            if isinstance(value, ast.Call):
                if not value.args:
                    mode = "is_integer"
                elif (_resolved(value.func, rounding)
                      and not (isinstance(value.func, ast.Name) and value.func.id == "round")):
                    mode = "directed"
            pending.append((inner, aliases, True, mode))
        elif discrete:
            if isinstance(value, ast.Call) or isinstance(value, ast.BinOp) and isinstance(value.op, ast.Mult):
                yield value, aliases, mode
        else:
            if isinstance(value, (ast.List, ast.Tuple, ast.Set)):
                parts = value.elts
            elif isinstance(value, ast.Dict):
                parts = value.values
            elif isinstance(value, ast.Compare):
                parts = (value.left, *value.comparators)
            elif isinstance(value, ast.Subscript):
                parts = (value.slice,)
            elif isinstance(value, ast.Slice):
                parts = (value.lower, value.upper, value.step)
            elif isinstance(value, ast.JoinedStr):
                parts = value.values
            elif isinstance(value, ast.FormattedValue):
                parts = (value.value,)
            elif isinstance(value, ast.BinOp) and isinstance(value.op, (ast.Add, ast.Sub, ast.Mult, ast.Mod)):
                parts = (value.left, value.right)
            elif isinstance(value, ast.Call):
                parts = value.args
            else:
                continue
            pending.extend((part, aliases, False, None) for part in reversed(parts))


def _integer_expr(node, integers):
    """True for an integer polynomial with at least one potentially large input."""
    dynamic = False
    pending = [node]
    while pending:
        part = pending.pop()
        if isinstance(part, ast.Name) and part.id in integers:
            dynamic = True
        elif isinstance(part, ast.BinOp) and isinstance(part.op, (ast.Add, ast.Sub, ast.Mult)):
            if isinstance(part.op, ast.Mult) and (_small(part.left, 0) or _small(part.right, 0)):
                return False
            pending.extend((part.left, part.right))
        elif isinstance(part, ast.UnaryOp) and isinstance(part.op, (ast.UAdd, ast.USub)):
            pending.append(part.operand)
        elif not _small(part):
            return False
    return dynamic


def _call(node, name, bindings, count=1):
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == name and not bindings[name] and not node.keywords and len(node.args) == count)


def _clamp(value, names, bindings):
    """Recognize min(limit, max(0, x)) in either argument order."""
    if _call(value, "min", bindings, 2):
        for limit, lower in (value.args, value.args[::-1]):
            if isinstance(limit, ast.Name) and limit.id in names and _call(lower, "max", bindings, 2):
                for a, b in (lower.args, lower.args[::-1]):
                    if _small(a, 0) and isinstance(b, ast.Name) and b.id in names:
                        return limit.id


def _thresholds(fn, integers, writes):
    """Check integer ratios against explicit thresholds or stable integer inputs."""
    for i, stmt in enumerate(fn.body):
        test = stmt.test if isinstance(stmt, ast.If) else stmt.value if isinstance(stmt, ast.Return) else None
        if not (isinstance(test, ast.Compare) and len(test.ops) == 1
                and isinstance(test.ops[0], (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))):
            continue
        left, right = test.left, test.comparators[0]
        for ratio, limit in ((left, right), (right, left)):
            if not ((_small(limit) and limit.value)
                    or (isinstance(limit, ast.Constant) and type(limit.value) is float and 0 < limit.value < _EXACT)
                    or (isinstance(limit, ast.Name) and limit.id in integers)
                    or (isinstance(limit, ast.BinOp) and isinstance(limit.op, ast.Div)
                        and _small(limit.left) and limit.left.value and _small(limit.right) and limit.right.value)):
                continue
            if isinstance(ratio, ast.Name) and writes[ratio.id] == 1 and i:
                prev = fn.body[i - 1]
                if (isinstance(prev, ast.Assign) and len(prev.targets) == 1
                        and isinstance(prev.targets[0], ast.Name) and prev.targets[0].id == ratio.id):
                    ratio = prev.value
            if (isinstance(ratio, ast.BinOp) and isinstance(ratio.op, ast.Div)
                    and isinstance(ratio.right, ast.Name) and ratio.right.id in integers
                    and _integer_expr(ratio.left, integers)
                    and not (isinstance(ratio.left, ast.Name) and ratio.left.id == ratio.right.id)):
                yield ratio


def _inexact(value, roots, integers, strings, bindings):
    """Follow a conversion to binary64 only when the input type is known."""
    if not (isinstance(value, ast.Call) and len(value.args) == 1 and not value.keywords):
        return False
    arg = value.args[0]
    if _call(value, "float", bindings):
        return _integer_expr(arg, integers) or isinstance(arg, ast.Name) and arg.id in strings
    return _resolved(value.func, roots) and _integer_expr(arg, integers)


def _scaled(value, roots, integers, strings, bindings, ratios):
    """Require a conversion, a fractional scale or a stored ratio feeding an integer operation."""
    for data, scale in ((value.left, value.right), (value.right, value.left)):
        if _small(scale) and scale.value and _inexact(data, roots, integers, strings, bindings):
            return True
        if _integer_expr(data, integers):
            if isinstance(scale, ast.Name) and scale.id in ratios:
                return True
            if (isinstance(scale, ast.Constant) and type(scale.value) is float
                    and 0 < scale.value < _EXACT and not scale.value.is_integer()):
                return True
    return False


def _integer_call(value, bindings, collections, writes, integers):
    if _call(value, "sum", bindings):
        data = value.args[0]
        return isinstance(data, ast.Name) and data.id in collections and writes[data.id] == 1
    if _call(value, "max", bindings, 2) or _call(value, "min", bindings, 2):
        return any(_small(k, 0) and _integer_expr(expr, integers) for k, expr in (value.args, value.args[::-1]))
    return False


def _integer_return(fn, inputs, untyped, writes, bindings, values, roots, strings, collections):
    """Keep immutable integer expressions separate from weaker evidence of integer intent."""
    bounded = {_bounded_after(stmt, bindings) for stmt in fn.body}
    integral_result = isinstance(fn.returns, ast.Name) and fn.returns.id == "int"
    typed = {n for n in inputs if writes[n] == 1}
    unknown = {n for n in untyped - bounded if writes[n] == 1}
    arguments = typed | unknown
    integers = (arguments if integral_result else typed) - bounded
    yield from _thresholds(fn, typed - bounded, writes)
    if not values:
        return
    strings = {name for name in strings if writes[name] == 1}
    limits = _sum_limits(fn)
    literals, clamps, batches, ratios = set(), {}, set(), set()
    for stmt in fn.body:
        if not (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name)):
            continue
        name, value = stmt.targets[0].id, stmt.value
        if writes[name] != 1 or name in bounded:
            continue
        if _scale(value):
            literals.add(name)
        elif _integer_expr(value, integers):
            integers.add(name)
        elif (isinstance(value, ast.BinOp) and isinstance(value.op, ast.Sub)
              and _integer_expr(value, unknown)):
            unknown.add(name)
        elif _integer_call(value, bindings, collections, writes, integers):
            integers.add(name)
        elif (isinstance(value, ast.Call) and not value.args and not value.keywords
              and isinstance(value.func, ast.Attribute) and value.func.attr in ("strip", "lstrip", "rstrip")
              and isinstance(value.func.value, ast.Name) and value.func.value.id in strings):
            strings.add(name)
        elif (isinstance(value, ast.BinOp) and isinstance(value.op, ast.Div)
              and _integer_expr(value.left, typed) and _small(value.right) and value.right.value > 1):
            ratios.add(name)
        elif limit := _clamp(value, arguments, bindings):
            clamps[name] = limit
        elif (isinstance(value, ast.ListComp) and isinstance(value.elt, (ast.Subscript, ast.Attribute))
              and len(value.generators) == 1 and isinstance(value.generators[0].iter, ast.Name)
              and value.generators[0].iter.id in unknown):
            batches.add(name)

    seen = set()
    for expr, aliases, mode in values:
        predicate = mode == "is_integer"
        if expr in seen or any(writes[name] != 1 for name in aliases):
            continue
        seen.add(expr)
        if isinstance(expr, ast.Call):
            if _inexact(expr, roots, integers, strings, bindings):
                yield expr
            continue
        if isinstance(expr.op, ast.Mult):
            scales = integers | unknown if mode == "directed" else integers
            if _scaled(expr, roots, scales, strings, bindings, ratios):
                yield expr
            continue
        numerator, factor = expr.left, expr.right
        # A rounded mean uses the same collection in the sum and count.
        length = _call(factor, "len", bindings) and isinstance(factor.args[0], ast.Name)
        if length and _call(numerator, "sum", bindings):
            data = numerator.args[0]
            if isinstance(data, ast.Name) and data.id == factor.args[0].id and (data.id in batches or data.id in unknown):
                yield expr
            continue
        if isinstance(factor, ast.Name):
            if isinstance(numerator, ast.Name) and numerator.id == factor.id:
                continue
            if (isinstance(numerator, ast.BinOp) and isinstance(numerator.op, ast.Mult)
                    and any(isinstance(v, ast.Name) and clamps.get(v.id) == factor.id
                            and _small(scale) and scale.value > 1
                            for v, scale in ((numerator.left, numerator.right), (numerator.right, numerator.left)))):
                yield expr
                continue
            literal = factor.id in literals
            if (mode == "directed" and factor.id in unknown and isinstance(numerator, ast.BinOp)
                    and isinstance(numerator.op, ast.Sub) and _integer_expr(numerator, unknown)):
                yield expr
                continue
            if not (literal or factor.id in integers or factor.id in typed or predicate and factor.id in unknown):
                continue
        else:
            literal = length or _scale(factor)
            if not literal:
                continue
        # A bound on one operand says nothing about the exactness of their sum.
        pair = (isinstance(numerator, ast.BinOp) and isinstance(numerator.op, ast.Add)
                and isinstance(numerator.left, ast.Name) and numerator.left.id in typed
                and isinstance(numerator.right, ast.Name) and numerator.right.id in typed)
        if (pair and _small(factor) and factor.value > 1 and factor.value & (factor.value - 1) == 0
                and numerator.left.id in limits and numerator.right.id in limits
                and max(limits[numerator.left.id][0], limits[numerator.right.id][0]) < expr.lineno
                and limits[numerator.left.id][1] + limits[numerator.right.id][1] <= _EXACT):
            continue
        if (pair or _integer_expr(numerator, integers)
                or isinstance(numerator, ast.Name) and numerator.id in unknown and (predicate or literal)):
            yield expr


def _mapped_ratio(result, collections, integers, rounding, writes):
    """Keep the loop variable local to a single typed comprehension."""
    if not isinstance(result, (ast.ListComp, ast.SetComp, ast.GeneratorExp)) or len(result.generators) != 1:
        return
    gen = result.generators[0]
    if (gen.ifs or gen.is_async or not isinstance(gen.target, ast.Name) or writes[gen.target.id] != 1
            or not isinstance(gen.iter, ast.Name) or gen.iter.id not in collections or writes[gen.iter.id] != 1):
        return
    value = _integer_value(result.elt, rounding)
    if (isinstance(value, ast.BinOp) and isinstance(value.op, ast.Div)
            and _integer_expr(value.left, {gen.target.id})
            and (_scale(value.right) or isinstance(value.right, ast.Name) and value.right.id in integers
                 and writes[value.right.id] == 1)):
        yield value


def _ranking_ratio(result, rows, bindings, writes):
    """Require a direct ratio of two distinct integer fields in a typed tuple."""
    if isinstance(result, ast.Subscript):
        result = result.value
    if not (isinstance(result, ast.Call) and isinstance(result.func, ast.Name)
            and result.func.id in ("min", "max", "sorted") and not bindings[result.func.id]
            and len(result.args) == 1 and isinstance(result.args[0], ast.Name)
            and writes[result.args[0].id] == 1 and result.args[0].id in rows
            and len(result.keywords) == 1 and result.keywords[0].arg == "key"):
        return
    key = result.keywords[0].value
    if not (isinstance(key, ast.Lambda) and len(key.args.args) == 1 and not key.args.posonlyargs
            and not key.args.kwonlyargs and not key.args.vararg and not key.args.kwarg
            and isinstance(key.body, ast.BinOp) and isinstance(key.body.op, ast.Div)):
        return
    fields = rows[result.args[0].id]
    for part in (key.body.left, key.body.right):
        if not (isinstance(part, ast.Subscript) and isinstance(part.value, ast.Name)
                and part.value.id == key.args.args[0].arg and _small(part.slice, len(fields) - 1)
                and isinstance(fields[part.slice.value], ast.Name) and fields[part.slice.value].id == "int"):
            return
    if key.body.left.slice.value != key.body.right.slice.value:
        yield key.body


def _accumulation(fn, name, collections, writes):
    """Match a rounded accumulator of fractions from a list of integers."""
    if len(fn.body) < 3:
        return
    init, loop = fn.body[-3:-1]
    if not (isinstance(init, ast.Assign) and len(init.targets) == 1
            and isinstance(init.targets[0], ast.Name) and init.targets[0].id == name
            and isinstance(init.value, ast.Constant) and type(init.value.value) in (float, int)
            and init.value.value == 0 and isinstance(loop, ast.For) and not loop.orelse
            and isinstance(loop.iter, ast.Name) and loop.iter.id in collections and writes[loop.iter.id] == 1
            and isinstance(loop.target, ast.Name) and writes[loop.target.id] == 1 and len(loop.body) == 1):
        return
    step = loop.body[0]
    if (isinstance(step, ast.AugAssign) and isinstance(step.op, ast.Add)
            and isinstance(step.target, ast.Name) and step.target.id == name
            and isinstance(step.value, ast.BinOp) and isinstance(step.value.op, ast.Div)
            and isinstance(step.value.left, ast.Name) and step.value.left.id == loop.target.id
            and _small(step.value.right) and step.value.right.value > 1):
        yield step.value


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
    """Suggest precision probes. Integer intent alone does not establish a failing input."""
    bindings = None
    for fn in _function_declarations(tree):
        args = fn.args.posonlyargs + fn.args.args + fn.args.kwonlyargs
        inputs = {arg.arg for arg in args if isinstance(arg.annotation, ast.Name) and arg.annotation.id == "int"}
        untyped = _unannotated(fn)
        strings = {arg.arg for arg in args if isinstance(arg.annotation, ast.Name) and arg.annotation.id == "str"}
        lists = {arg.arg: arg.annotation.slice for arg in args if isinstance(arg.annotation, ast.Subscript)
                 and isinstance(arg.annotation.value, ast.Name) and arg.annotation.value.id == "list"}
        if not (inputs or untyped or strings or lists or any(isinstance(stmt, ast.Assert) for stmt in fn.body)):
            continue
        if bindings is None:
            bindings = _bindings(tree)
            if bindings["int"] or bindings["isinstance"] or bindings["*"]:
                return
            rounding = _rounding_names(tree, bindings)
            square_roots = _rounding_names(tree, bindings, ("sqrt",))
            if not bindings["round"]:
                rounding.add(("round",))
        imported = rounding | _rounding_names(fn, bindings)
        values = list(_returned_values(fn, imported))
        has_loop = _has_loop(fn)
        if not values and not has_loop and not inputs and not lists:
            continue
        writes = _bindings(fn)
        if bindings["list"]:
            lists.clear()
        collections = {name for name, item in lists.items() if isinstance(item, ast.Name) and item.id == "int"}
        if lists and isinstance(fn.body[-1], ast.Return):
            result = fn.body[-1].value
            yield from _mapped_ratio(result, collections, inputs, imported, writes)
            if not bindings["tuple"]:
                rows = {name: item.slice.elts for name, item in lists.items() if isinstance(item, ast.Subscript)
                        and isinstance(item.value, ast.Name) and item.value.id == "tuple" and isinstance(item.slice, ast.Tuple)}
                yield from _ranking_ratio(result, rows, bindings, writes)
        roots = square_roots | _rounding_names(fn, bindings, ("sqrt",))
        yield from _integer_return(fn, inputs, untyped, writes, bindings, values, roots,
                                   set() if bindings["str"] else strings, collections)
        if not has_loop:
            continue
        if collections and isinstance(fn.body[-1], ast.Return):
            result = _integer_value(fn.body[-1].value, imported)
            if isinstance(result, ast.Name) and writes[result.id] == 2:
                yield from _accumulation(fn, result.id, collections, writes)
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
