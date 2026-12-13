# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Suggest testing percentages and averages with a zero total or an empty input."""
import ast
from collections import Counter

from .verify_calls import _bindings, _fixed_tuple, _function_declarations


def _path(node):
    """Track only parameters and short attribute chains, never subscripts or calls."""
    parts = ()
    while isinstance(node, ast.Attribute) and len(parts) < 3:
        parts = (node.attr,) + parts
        node = node.value
    return (node.id,) + parts if isinstance(node, ast.Name) else ()


def _scaled(node):
    if (isinstance(node, ast.FormattedValue) and node.conversion == -1
            and isinstance(node.format_spec, ast.JoinedStr) and len(node.format_spec.values) == 1):
        spec = node.format_spec.values[0]
        if isinstance(spec, ast.Constant) and isinstance(spec.value, str) and spec.value.endswith("%"):
            return node.value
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


def _guard_alias(binding, stmt, module_bindings):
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
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "bool"
                and len(node.args) == 1 and not node.keywords):
            scope = module_bindings()
            if scope["bool"] or scope["*"]:
                return ()
            node = node.args[0]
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


def _input_length(node, references):
    """Only trust a direct len(parameter) before other code can validate or change it."""
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "len"
            and len(node.args) == 1 and not node.keywords and isinstance(node.args[0], ast.Name)
            and references[node.args[0].id] == 1):
        return (node.args[0].id,)
    return ()


def _paired_keys(amount, total, references):
    """Require the first two uses of one parameter to read distinct literal keys."""
    for node in (amount, total):
        if not (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
                and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str) and node.slice.value):
            return False
    return (amount.value.id == total.value.id and references[total.value.id] == 2
            and amount.slice.value != total.slice.value)


def _share(amount, total, references):
    """A first-use ratio such as success / (success + failure)."""
    if not (isinstance(amount, ast.Name) and isinstance(total.op, ast.Add)
            and isinstance(total.left, ast.Name) and isinstance(total.right, ast.Name)):
        return False
    parts = {total.left.id, total.right.id}
    return (len(parts) == 2 and amount.id in parts
            and all(references[name] == 1 + (name == amount.id) for name in parts))


def _source_name(node, origins, include_checked=False):
    """A nonempty input can still be filtered to zero or have all equal values."""
    if isinstance(node, ast.Name):
        source = origins.get(node.id)
        if source and (source[0] in ("input", "selection") or include_checked and source[0] == "nonzero"):
            return source[1]


def _iteration(node, origins, reduction=False):
    """A single pass over a known source. Don't infer through an arbitrary call."""
    if len(node.generators) != 1 or node.generators[0].is_async:
        return
    if any(isinstance(n, (ast.Call, ast.NamedExpr, ast.Await)) for n in ast.walk(node)):
        return
    return _source_name(node.generators[0].iter, origins, include_checked=reduction or bool(node.generators[0].ifs))


def _aggregate(node, origins, scope):
    """Follow a local reduction or a standalone call on a collection."""
    if isinstance(node, ast.Name):
        return origins.get(node.id)
    if not isinstance(node, ast.Call) or node.keywords:
        return
    if isinstance(node.func, ast.Attribute) and node.func.attr == "count" and len(node.args) == 1:
        arg = node.args[0]
        owner = _source_name(node.func.value, origins, include_checked=True)
        if owner and (isinstance(arg, ast.Name) or isinstance(arg, ast.Constant) and arg.value not in ("", b"")):
            return "count", owner
    if not isinstance(node.func, ast.Name):
        return
    name = node.func.id
    if len(node.args) == 2 and (name == "min" or scope()[("norm", name)]):
        pair = tuple(_source_name(arg, origins) for arg in node.args)
        if all(pair) and not scope()["*"] and (name != "min" or not scope()[name]):
            return "scale", *pair
    if (name in ("max", "min", "set", "abs", "int", "len") and len(node.args) == 1
            and not scope()["*"] and not scope()[name]):
        source = _source_name(node.args[0], origins, include_checked=name in ("min", "max", "int", "len"))
        if source:
            return "scale" if name == "int" else name, source


def _combined(node, origins, scope):
    left = _aggregate(node.left, origins, scope)
    right = _aggregate(node.right, origins, scope)
    if not left:
        return
    # Even a positive quantity can truncate to zero when rescaled.
    if (isinstance(node.op, ast.FloorDiv) and left[0] in ("input", "nonzero")
            and ((right and right[0] == "nonzero" and left[1] != right[1])
                 or (isinstance(node.right, ast.Constant) and type(node.right.value) is int and node.right.value > 1))):
        return "scale", left[1]
    if (left[0] == "len" and isinstance(node.op, ast.Sub) and isinstance(node.right, ast.Constant)
            and type(node.right.value) is int and node.right.value > 0):
        return "gaps", left[1]
    if left == right:
        if ((left[0] == "sum" and isinstance(node.op, ast.Sub))
                or (left[0] == "count" and isinstance(node.op, ast.Add))):
            return left
        return
    if not right:
        return
    if isinstance(node.op, ast.Sub) and left[0] == "max" and right == ("min", left[1]):
        return "spread", left[1]
    if left[0] == right[0] == "input":
        if isinstance(node.op, ast.Sub):
            return "span", left[1], right[1]
        if isinstance(node.op, ast.Add):
            return "parts", left[1], right[1]
        if isinstance(node.op, ast.Mult):
            return "product", left[1], right[1]
    if left[0] == right[0] == "set" and isinstance(node.op, (ast.BitAnd, ast.BitOr)):
        return "union" if isinstance(node.op, ast.BitOr) else "intersection", frozenset((left[1], right[1]))


def _origin(node, origins, inputs, scope):
    """Track a scalar's source, never its value. Copies share the same small record."""
    if isinstance(node, ast.BinOp):
        return _combined(node, origins, scope)
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == "get" and len(node.args) == 2 and not node.keywords
            and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)
            and isinstance(node.args[1], ast.Constant) and type(node.args[1].value) in (float, int)):
        owner = _source_name(node.func.value, origins)
        if owner:
            return "field", owner, node.args[0].value
    if not (isinstance(node, ast.Call) and len(node.args) == 1 and not node.keywords):
        return _aggregate(node, origins, scope)
    arg = node.args[0]
    if (_path(node.func) == ("int",) and isinstance(arg, ast.Name) and _path(inputs.get(arg.id)) == ("int",)
            and not scope()["int"] and not scope()["*"]):
        # Converting a guarded integer cannot truncate it to zero.
        return origins.get(arg.id)
    if not (isinstance(node.func, ast.Name) and node.func.id in ("len", "sum")):
        return _aggregate(node, origins, scope)
    name = node.func.id
    bindings = scope()
    if bindings["*"] or bindings[name]:
        return
    if name == "sum" and (owner := _mapping(arg, "values", origins)):
        return "values", owner
    if name == "len":
        group = _combined(arg, origins, scope) if isinstance(arg, ast.BinOp) else _aggregate(arg, origins, scope)
        if group and group[0] in ("intersection", "union"):
            return "size", group
        if group and group[0] == "selection":
            return "filtered", group[1]
    if name == "sum" and isinstance(arg, (ast.GeneratorExp, ast.ListComp)):
        source = _iteration(arg, origins, reduction=True)
    else:
        source = _source_name(arg, origins, include_checked=name == "sum")
    if source and (name == "sum" or not _fixed_tuple(inputs.get(source), bindings)):
        return name, source


def _unrounded(value, scope):
    if (isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == "round"
            and not value.keywords and (len(value.args) == 1 or
                (len(value.args) == 2 and isinstance(value.args[1], ast.Constant)))
            and not scope()["round"] and not scope()["*"]):
        return value.args[0]
    return value


def _mapping(node, method, origins):
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == method and not node.args and not node.keywords):
        return _source_name(node.func.value, origins)


def _mapping_share(value, origins):
    """Normalizing a nonempty mapping fails if the values sum to zero."""
    if len(value.generators) != 1:
        return
    loop = value.generators[0]
    target, expr = loop.target, value.value
    if (loop.ifs or loop.is_async or not isinstance(target, ast.Tuple) or len(target.elts) != 2
            or not all(isinstance(n, ast.Name) for n in target.elts)
            or not isinstance(value.key, ast.Name) or value.key.id != target.elts[0].id
            or not isinstance(expr, ast.BinOp) or not isinstance(expr.op, (ast.Div, ast.FloorDiv))
            or not isinstance(expr.left, ast.Name) or expr.left.id != target.elts[1].id
            or not isinstance(expr.right, ast.Name) or expr.right.id in {n.id for n in target.elts}):
        return
    owner = _mapping(loop.iter, "items", origins)
    if owner and origins.get(expr.right.id) == ("values", owner):
        return expr


def _product(node, origins):
    """Two independent factors, optionally scaled by a constant."""
    if not (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult)):
        return
    left, right = node.left, node.right
    if isinstance(left, ast.BinOp) and isinstance(left.op, ast.Mult) and isinstance(left.left, ast.Constant):
        left = left.right
    return {_source_name(left, origins), _source_name(right, origins)}


def _integer_count(amount, divisor, inputs, scope):
    """A plain numeric amount per integer unit, with both types declared."""
    top, bottom = inputs.get(amount), inputs.get(divisor)
    return (amount != divisor and isinstance(top, ast.Name) and top.id in ("int", "float")
            and isinstance(bottom, ast.Name) and bottom.id == "int"
            and not scope()["*"] and not scope()["int"] and not scope()[top.id])


def _partial_guard(stmt, origins, inputs):
    """Rejecting None or negative values still permits zero."""
    test = stmt.test
    if stmt.orelse or len(stmt.body) != 1 or not isinstance(stmt.body[0], (ast.Return, ast.Raise)):
        return False
    if (isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not)
            and isinstance(test.operand, ast.Name) and test.operand.id in inputs and len(origins) == len(inputs)):
        origins[test.operand.id] = ("nonzero", test.operand.id)
        return True
    if (not isinstance(test, ast.Compare) or len(test.ops) != 1
            or not isinstance(test.left, ast.Name)):
        return False
    name, op, bound = test.left.id, test.ops[0], test.comparators[0]
    if isinstance(bound, ast.Name):
        # A strict rejection leaves equality possible at both ends of a range.
        return isinstance(op, (ast.Lt, ast.Gt)) and name in inputs and bound.id in inputs
    if not isinstance(bound, ast.Constant):
        return False
    value = bound.value
    if isinstance(op, ast.Is) and value is None:
        return True
    if value == 0 and isinstance(op, (ast.Lt, ast.Gt)):
        if name in inputs and origins.get(name) == ("input", name):
            origins[name] = ("input", name, "numeric")
        return True
    if value == 0 and isinstance(op, ast.Eq) and name in origins and origins[name][0] == "span":
        # The difference is nonzero, so it must not be suggested as a divisor
        # through a copy or recomputation. Its starting value can still be zero.
        _, end, start = origins[name]
        origins.clear()
        origins.update({name: ("change", end, start), start: ("input", start)})
        return True
    # Until the first copy, ruling out zero for one input says nothing about another.
    excludes_zero = (value == 0 and isinstance(op, (ast.Eq, ast.LtE, ast.GtE))
                     or value == 1 and isinstance(op, ast.Lt))
    if excludes_zero and name in inputs and len(origins) == len(inputs):
        origins[name] = ("nonzero", name)
        return True
    return False


def _accumulated(loop, value, origins):
    """Match a quotient of two sums initialized to zero before the same loop."""
    targets = loop.target.elts if isinstance(loop.target, ast.Tuple) else [loop.target]
    if (not _source_name(loop.iter, origins) or loop.orelse
            or not all(isinstance(t, ast.Name) and t.id not in origins for t in targets)):
        return
    names = {t.id for t in targets}
    totals = set()
    for stmt in loop.body:
        if not (isinstance(stmt, ast.AugAssign) and isinstance(stmt.target, ast.Name)
                and isinstance(stmt.op, ast.Add) and origins.get(stmt.target.id) == ("zero",)):
            return
        for node in ast.walk(stmt.value):
            if (isinstance(node, (ast.Call, ast.NamedExpr, ast.Await))
                    or (isinstance(node, ast.Name) and node.id not in names)):
                return
        totals.add(stmt.target.id)
    if (isinstance(value, ast.BinOp) and isinstance(value.op, (ast.Div, ast.FloorDiv))
            and isinstance(value.left, ast.Name) and isinstance(value.right, ast.Name)
            and value.left.id != value.right.id and {value.left.id, value.right.id} <= totals):
        return value


def _per_row(loop, expr, origins):
    """Use only the current row. A filter, write or early exit stops the match."""
    if not isinstance(loop.target, ast.Tuple) or not all(isinstance(t, ast.Name) for t in loop.target.elts):
        return
    names = {t.id for t in loop.target.elts}
    if names.intersection(origins) or len(names) != len(loop.target.elts):
        return
    if isinstance(loop, ast.For):
        if loop.orelse or not 1 <= len(loop.body) <= 2 or not isinstance(loop.body[-1], ast.Assign):
            return
        expr = loop.body[-1].value
    if not (isinstance(expr, ast.BinOp) and isinstance(expr.op, (ast.Div, ast.FloorDiv))
            and isinstance(expr.left, ast.Name) and isinstance(expr.right, ast.Name)
            and expr.left.id in names and expr.left.id != expr.right.id):
        return
    if isinstance(loop, ast.For) and len(loop.body) == 2:
        # A missing lookup in a second mapping supplies the literal zero.
        stmt = loop.body[0]
        if not (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
                and _path(stmt.targets[0]) == (expr.right.id,) and expr.right.id not in origins
                and expr.right.id not in names and _mapping(loop.iter, "items", origins)):
            return
        call = stmt.value
        if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr == "get"
                and _source_name(call.func.value, origins) and len(call.args) == 2 and not call.keywords
                and isinstance(call.args[0], ast.Name) and call.args[0].id in names
                and isinstance(call.args[1], ast.Constant) and call.args[1].value == 0):
            return expr
    elif expr.right.id in names and _source_name(loop.iter, origins):
        return expr


def _normalized(value, origins, inputs, scope):
    """Dividing by a reduction of the iteration source can fail even in a nonempty loop."""
    if len(value.generators) != 1:
        return
    loop = value.generators[0]
    expr = value.elt
    if (loop.ifs or loop.is_async or not isinstance(loop.target, ast.Name)
            or not isinstance(expr, ast.BinOp) or not isinstance(expr.op, (ast.Div, ast.FloorDiv))
            or loop.target.id in origins):
        return
    owner = _source_name(loop.iter, origins, include_checked=True)
    divisor = _origin(expr.right, origins, inputs, scope)
    if not owner or not divisor or divisor[1:] != (owner,):
        return
    if divisor[0] in ("sum", "max", "min") and _path(expr.left) == (loop.target.id,):
        return expr
    top = expr.left
    if (divisor[0] == "spread" and isinstance(top, ast.BinOp) and isinstance(top.op, ast.Sub)
            and _path(top.left) == (loop.target.id,) and _aggregate(top.right, origins, scope) == ("min", owner)):
        return expr


def _ceiling(expr, origins, divisor):
    """Integer ceiling division, where the numerator adds one less than the divisor."""
    top = expr.left
    if (isinstance(expr.op, ast.FloorDiv) and isinstance(top, ast.BinOp) and isinstance(top.op, ast.Sub)
            and isinstance(top.right, ast.Constant) and top.right.value == 1
            and isinstance(top.left, ast.BinOp) and isinstance(top.left.op, ast.Add)):
        sources = {n.id for n in (top.left.left, top.left.right) if isinstance(n, ast.Name) and n.id in origins}
        return len(sources) == 2 and divisor in sources


def _derived_ratio(value, origins, inputs, scope):
    """Match means, weighted rates and changes over a span. Skip arbitrary quotients."""
    value = _unrounded(value, scope)
    if isinstance(value, (ast.DictComp, ast.ListComp, ast.SetComp)) and len(value.generators) == 1:
        loop = value.generators[0]
        if isinstance(loop.target, ast.Tuple) and not loop.ifs and not loop.is_async:
            expr = value.value if isinstance(value, ast.DictComp) else value.elt
            if (result := _per_row(loop, expr, origins)):
                return result
    if isinstance(value, ast.DictComp):
        return _mapping_share(value, origins)
    if isinstance(value, (ast.ListComp, ast.SetComp)):
        return _normalized(value, origins, inputs, scope)
    if (isinstance(value, ast.IfExp) and isinstance(value.body, ast.BinOp)
            and isinstance(value.test, ast.Name) and _path(value.body.left) == (value.test.id,)
            and _path(value.body.right) != (value.test.id,)):
        value = value.body
    if (isinstance(value, ast.Compare) and len(value.ops) == 1 and isinstance(value.left, ast.BinOp)
            and isinstance(value.left.op, ast.Mod) and isinstance(value.comparators[0], ast.Constant)
            and value.comparators[0].value == 0):
        value = value.left
    if (isinstance(value, ast.Call) and _path(value.func) == ("divmod",) and len(value.args) == 2
            and not value.keywords and not scope()["divmod"] and not scope()["*"]):
        value = ast.copy_location(ast.BinOp(left=value.args[0], op=ast.FloorDiv(), right=value.args[1]), value)
    if isinstance(value, ast.AugAssign):
        value = ast.copy_location(ast.BinOp(left=value.target, op=value.op, right=value.value), value)
    scaled = _scaled(value)
    expr = scaled or value
    if not (isinstance(expr, ast.BinOp) and isinstance(expr.op, (ast.Div, ast.FloorDiv, ast.Mod))):
        return
    numerator = expr.left if scaled else _scaled(expr.left)
    amount = _origin(numerator or expr.left, origins, inputs, scope)
    divisor = _origin(expr.right, origins, inputs, scope)
    if not divisor:
        return
    if divisor[0] == "parts" and _product(expr.left, origins) == set(divisor[1:]):
        return expr
    if divisor[0] in ("input", "scale") and isinstance(expr.right, ast.Name) and _ceiling(expr, origins, expr.right.id):
        return expr
    if divisor[0] in ("field", "scale") and isinstance(expr.left, ast.Constant) and expr.left.value == 1:
        return expr
    if not amount:
        return
    if (divisor[0] == "gaps" and amount == ("spread", divisor[1])
            and not _fixed_tuple(inputs.get(divisor[1]), scope())):
        return expr
    if isinstance(expr.op, ast.Mod) and amount[0] == "input":
        if _path(inputs.get(amount[1])) in (("str",), ("bytes",)):
            return
        if divisor[0] in ("len", "span", "filtered"):
            return expr
    if divisor[0] == "field" and amount[:2] == divisor[:2] and amount != divisor:
        return expr
    if divisor[0] == "size" and divisor[1][0] == "union" and amount == ("size", ("intersection", divisor[1][1])):
        return expr
    if divisor[0] == "abs" and amount[0] in ("span", "change") and amount[2] == divisor[1]:
        return expr
    if amount[0] in ("input", "nonzero") and divisor[0] in ("filtered", "product", "scale") and amount[1] not in divisor[1:]:
        return expr
    if divisor[0] in ("len", "filtered", "sum", "count"):
        if amount[0] in ("sum", "count") and amount[1] == divisor[1]:
            return expr
        if numerator and amount[0] == "input" and amount[1] != divisor[1]:
            return expr
    if divisor[0] == "span":
        if amount[0] == "span" and amount[2] == divisor[2]:
            return expr
        if amount[0] == "input" and amount[1] not in divisor[1:]:
            return expr
    if divisor[0] == "input":
        if amount[0] == "span" and amount[2] == divisor[1]:
            return expr
        if (amount[0] in ("input", "nonzero") and amount[1] != divisor[1]
                and (len(divisor) == 3 or _integer_count(amount[1], divisor[1], inputs, scope)
                     or isinstance(expr.op, ast.Mod) and len(amount) == 3)):
            return expr
    if not numerator:
        return
    if divisor[0] == "parts" and amount[0] == "input" and amount[1] in divisor[1:]:
        return expr
    if divisor[0] == "input" and amount[0] == "input" and amount != divisor:
        return expr


def _remember(stmt, origins, inputs, scope):
    """Follow a prefix of fresh assignments only. Stop at guards, writes and escapes."""
    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
        return True
    if isinstance(stmt, ast.If):
        return _partial_guard(stmt, origins, inputs)
    if (isinstance(stmt, ast.AugAssign) and isinstance(stmt.target, ast.Name)
            and isinstance(stmt.op, ast.Sub) and origins.get(stmt.target.id) == ("nonzero", stmt.target.id)
            and _source_name(stmt.value, origins)):
        origins[stmt.target.id] = ("scale", stmt.target.id)
        return True
    if (isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.Constant) and stmt.value.value == 0
            and all(isinstance(t, ast.Name) and t.id not in origins for t in stmt.targets)):
        for t in stmt.targets:
            origins[t.id] = ("zero",)
        return True
    if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
        target = stmt.targets[0]
    elif isinstance(stmt, ast.AnnAssign):
        target = stmt.target
    else:
        return False
    if not isinstance(target, ast.Name) or target.id in origins:
        return False
    value = stmt.value
    if isinstance(value, ast.Dict) and not value.keys:
        origins[target.id] = ("mapping",)
        return True
    if (isinstance(value, ast.Subscript) and isinstance(value.slice, ast.Constant)
            and isinstance(value.slice.value, str) and value.slice.value and _source_name(value.value, origins)):
        origins[target.id] = ("field", _source_name(value.value, origins), value.slice.value)
        return True
    if isinstance(value, ast.ListComp):
        # A filter can drop all rows. A plain projection preserves the length.
        source = _iteration(value, origins)
        if not source or (not value.generators[0].ifs and _fixed_tuple(inputs.get(source), scope())):
            return False
        origins[target.id] = ("selection" if value.generators[0].ifs else "input", target.id)
        return True
    origin = _origin(value, origins, inputs, scope)
    if not origin:
        return False
    origins[target.id] = origin
    return True


def _ratios(value, inputs, excluded, checked, counters, references):
    nodes = list(ast.walk(value))
    # Do not speculate about short-circuit evaluation or deferred code.
    if any(isinstance(n, (ast.BoolOp, ast.IfExp, ast.Lambda, ast.comprehension, ast.NamedExpr)) for n in nodes):
        return
    scaled = {_scaled(n) for n in nodes}
    for expr in nodes:
        if not isinstance(expr, ast.BinOp) or not isinstance(expr.op, (ast.Div, ast.FloorDiv)):
            continue
        numerator = expr.left if expr in scaled else _scaled(expr.left)
        if isinstance(expr.right, ast.BinOp) and _share(numerator, expr.right, references):
            yield expr
            continue
        if isinstance(expr.right, ast.Subscript):
            # Only a complete percentage, without surrounding calls or arithmetic.
            if (value is expr or _scaled(value) is expr) and _paired_keys(numerator, expr.right, references):
                yield expr
            continue
        divisor = _path(expr.right) or _input_length(expr.right, references)
        if (not divisor or divisor[0] not in inputs or divisor in checked
                or any(divisor[:i] in excluded for i in range(1, len(divisor) + 1))):
            continue
        amount = _path(numerator)
        if (amount and amount != divisor) or (divisor in counters and _elapsed(expr.left)):
            yield expr


def inspect_denominators(tree):
    """Inspect straight-line calculations and immediate returns after simple sum loops."""
    bindings = None

    def module_bindings():
        # Check for shadowed builtins only when a possible match needs them.
        nonlocal bindings
        if bindings is None:
            bindings = _bindings(tree)
            for node in tree.body:
                if isinstance(node, ast.ImportFrom) and node.module == "math" and not node.level:
                    for alias in node.names:
                        name = alias.asname or alias.name
                        if alias.name == "hypot" and bindings[name] == 1:
                            bindings[("norm", name)] = 1
        return bindings

    for fn in _function_declarations(tree):
        inputs = {arg.arg: arg.annotation for arg in fn.args.posonlyargs + fn.args.args + fn.args.kwonlyargs}
        origins = {name: ("input", name) for name in inputs}
        references = Counter()
        excluded, checked, counters = set(), set(), set()
        for i, stmt in enumerate(fn.body):
            if isinstance(stmt, ast.For) and origins and i + 1 < len(fn.body):
                following = fn.body[i + 1]
                if (result := _per_row(stmt, None, origins)):
                    yield result
                if isinstance(following, ast.Return):
                    result = _accumulated(stmt, _unrounded(following.value, module_bindings), origins)
                    if result:
                        yield result
                break
            if not isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.Return, ast.Expr,
                                     ast.Assert, ast.If, ast.Pass)):
                break
            nodes = list(ast.walk(stmt))
            # Count the current statement too. Another use could mutate the input.
            references.update(n.id for n in nodes if isinstance(n, ast.Name) and n.id in inputs)
            if isinstance(stmt, ast.AugAssign) and origins and isinstance(stmt.op, (ast.Div, ast.FloorDiv, ast.Mod)):
                result = _derived_ratio(stmt, origins, inputs, module_bindings)
                if result:
                    yield result
            if isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.Return)) and stmt.value is not None:
                # A guard on a copy is local to the next expression. An intervening call
                # or update could invalidate the value before the division.
                alias = _guard_alias(fn.body[i - 2], fn.body[i - 1], module_bindings) if i >= 2 else ()
                protected = checked
                if alias and not any(isinstance(n, ast.Call) for n in ast.walk(_unrounded(stmt.value, module_bindings))):
                    protected = checked | {alias}
                derived = _derived_ratio(stmt.value, origins, inputs, module_bindings) if origins else None
                for expr in _ratios(stmt.value, inputs, excluded, protected, counters, references):
                    if isinstance(expr.right, ast.Call):
                        scope = module_bindings()
                        if scope["len"] or scope["*"] or _fixed_tuple(inputs[expr.right.args[0].id], scope):
                            continue
                    yield expr
                    if expr is derived:
                        derived = None
                if derived:
                    yield derived
            if origins and not _remember(stmt, origins, inputs, module_bindings):
                origins.clear()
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
            if isinstance(stmt, ast.Expr) or any(isinstance(n, (ast.Return, ast.Raise, ast.Assert)) for n in nodes):
                checked.update(_path(n) for n in nodes if isinstance(n, (ast.Name, ast.Attribute)))
            for n in nodes:
                if isinstance(n, (ast.Name, ast.Attribute)) and isinstance(n.ctx, (ast.Store, ast.Del)):
                    excluded.add(_path(n))
