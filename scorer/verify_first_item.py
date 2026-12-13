# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Suggest empty-input tests for Python sequence access."""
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


def _endpoint(node):
    return (_first(node) or (isinstance(node, ast.Subscript) and isinstance(node.slice, ast.UnaryOp)
                             and isinstance(node.slice.op, ast.USub) and _integer(node.slice.operand, 1)))


def _key(node):
    return (isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant)
            and isinstance(node.slice.value, str))


def _sequence(argument, bindings):
    annotation = argument.annotation
    if annotation is None:
        return True
    outer = annotation.value if isinstance(annotation, ast.Subscript) else annotation
    if not isinstance(outer, ast.Name):
        return False
    if outer.id == "str":
        return not bindings["str"] and not bindings["*"]
    return outer.id in {"list", "tuple", "List", "Sequence", "bytes", "bytearray"}


def _positive(node):
    return isinstance(node, ast.Constant) and type(node.value) is int and node.value > 0


def _derived(value, names, bindings, checked=False):
    """After an emptiness check, require an operation that can discard every item."""
    if (isinstance(value, ast.Subscript) and isinstance(value.value, ast.Name)
            and value.value.id in names and isinstance(value.slice, ast.Slice) and value.slice.step is None):
        end = value.slice.upper
        return _positive(value.slice.lower) or (
            isinstance(end, ast.UnaryOp) and isinstance(end.op, ast.USub) and _positive(end.operand))
    if isinstance(value, ast.ListComp):
        return _iterates(value, names) and (not checked or bool(value.generators[0].ifs))
    if not isinstance(value, ast.Call):
        return False
    func = value.func
    if isinstance(func, ast.Name) and func.id in {"sorted", "list", "tuple"} and len(value.args) == 1:
        if bindings["*"] or bindings[func.id] or (value.keywords and func.id != "sorted"):
            return False
        arg = value.args[0]
        if _iterates(arg, names):
            return not checked or bool(arg.generators[0].ifs)
        return not checked and isinstance(arg, ast.Name) and arg.id in names
    if not isinstance(func, ast.Attribute) or value.keywords:
        return False
    source = func.value
    if (isinstance(source, ast.Call) and not source.args and not source.keywords
            and isinstance(source.func, ast.Attribute) and source.func.attr == "strip"):
        source = source.func.value
    if not isinstance(source, ast.Name) or source.id not in names:
        return False
    if func.attr in {"split", "rsplit"}:
        # Splitting on an explicit delimiter always produces at least one piece.
        return not value.args or (isinstance(value.args[0], ast.Constant) and value.args[0].value is None)
    if func.attr == "get" and len(value.args) == 2:
        default = value.args[1]
        return ((isinstance(default, (ast.List, ast.Tuple)) and not default.elts)
                or (isinstance(default, ast.Constant) and default.value in ("", b"")))
    return not value.args and (func.attr in {"strip", "lstrip", "rstrip"} or
                               (func.attr == "splitlines" and not checked))


def _iterates(value, names):
    if not isinstance(value, (ast.ListComp, ast.GeneratorExp)) or len(value.generators) != 1:
        return False
    source = value.generators[0].iter
    return isinstance(source, ast.Name) and source.id in names


def _indexable_item(arg, bindings):
    """Exclude scalar elements and rows whose tuple type promises a first item."""
    if arg is None or not isinstance(arg.annotation, ast.Subscript):
        return True
    outer, item = arg.annotation.value, arg.annotation.slice
    if isinstance(item, ast.Tuple) and len(item.elts) == 2 and isinstance(outer, ast.Name):
        if outer.id in {"dict", "Dict", "Mapping", "MutableMapping"}:
            item = item.elts[1]
        elif outer.id == "tuple":
            item = item.elts[0]
    if isinstance(item, ast.Name) and item.id in {"int", "float", "bool", "complex", "dict", "set"}:
        return False
    return not _fixed_tuple(item, bindings)


def _unwrap(value):
    """Unwrap only eager string operations, never a conditional expression."""
    if isinstance(value, ast.UnaryOp) and isinstance(value.op, ast.Not):
        value = value.operand
    if isinstance(value, ast.Compare):
        return _character(value)
    if (isinstance(value, ast.Call) and not value.args and not value.keywords
            and isinstance(value.func, ast.Attribute) and value.func.attr in _CLASSIFIERS | {
                "upper", "lower", "casefold", "strip", "lstrip", "rstrip"}):
        return value.func.value
    return value


def _fraction(value, bindings):
    """len(xs) // k selects an item only when xs is nonempty."""
    if (isinstance(value, ast.BinOp) and isinstance(value.op, ast.FloorDiv)
            and _positive(value.right) and value.right.value > 1 and _plain_call(value.left, "len", 1)
            and not bindings["len"] and not bindings["*"] and isinstance(value.left.args[0], ast.Name)):
        return value.left.args[0].id


def _row_read(stmt, sources, bindings):
    """Each row can be empty, even when the outer collection has rows."""
    if isinstance(stmt, ast.For):
        loop, first = stmt, stmt.body[0]
        if not isinstance(first, (ast.Expr, ast.Return, ast.Assign)):
            return
        value = first.value
        if (isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute)
                and value.func.attr == "append" and len(value.args) == 1 and not value.keywords):
            value = value.args[0]
    elif isinstance(stmt, ast.Return) and _iterates(stmt.value, sources):
        loop, value = stmt.value.generators[0], stmt.value.elt
        if loop.ifs:
            return
    else:
        return
    value = _unwrap(value)
    if (isinstance(loop.iter, ast.Name) and isinstance(loop.target, ast.Name) and _endpoint(value)
            and isinstance(value.value, ast.Name) and value.value.id == loop.target.id):
        arg = sources.get(loop.iter.id)
        if not arg or not _sequence(arg, bindings):
            return
        if isinstance(arg.annotation, ast.Name) and arg.annotation.id in {"str", "bytes", "bytearray"}:
            return
        if not _indexable_item(arg, bindings):
            return
        return value


def _flow(body, arguments, fixed, bindings):
    """Follow straight-line copies. A check on the input need not cover its filtered result."""
    # Preserve the input annotation through aliases. None marks a local producer.
    sources = {a.arg: a for a in arguments if a.arg not in fixed and a.arg not in {"self", "cls"}}
    guarded = None
    if (len(body) > 1 and isinstance(body[0], ast.If) and not body[0].orelse
            and isinstance(body[0].body[0], (ast.Return, ast.Raise))
            and isinstance(body[1], (ast.Assign, ast.AnnAssign, ast.Return))):
        guarded = _empty(body[0].test, not bindings["len"] and not bindings["*"])
        read = _unwrap(body[1].value)
        candidate = read.value if _endpoint(read) else body[1].value
        if not (isinstance(guarded, ast.Name) and guarded.id in sources
                and _derived(candidate, {guarded.id}, bindings, checked=True)):
            return
        body = body[1:]
    position = None
    for i, stmt in enumerate(body):
        row = _row_read(stmt, sources, bindings)
        if row:
            return row
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            target = stmt.targets[0].id
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            target = stmt.target.id
        elif isinstance(stmt, (ast.Return, ast.While)):
            target = None
        else:
            return
        value = stmt.test if isinstance(stmt, ast.While) else stmt.value
        access = _unwrap(value)
        if isinstance(access, ast.Subscript) and isinstance(access.value, ast.Name) and access.value.id in sources:
            root, index = access.value.id, access.slice
            calculated = (isinstance(index, ast.Name) and position == (index.id, root))
            if ((calculated or _fraction(index, bindings) == root)
                    and (sources[root] is None or _sequence(sources[root], bindings))):
                return access
        position = None
        if isinstance(access, ast.Subscript) and isinstance(access.slice, ast.Slice):
            access = access.value
        record = _key(access)
        if record:
            access = access.value
        if _endpoint(access):
            base = access.value
            if _derived(base, sources, bindings):
                return access
            if (_key(base) and isinstance(base.value, ast.Name) and base.value.id in sources
                    and (record or (target is None and access is value))
                    and _indexable_item(sources[base.value.id], bindings)):
                return access
            if isinstance(base, ast.Name) and base.id in sources:
                arg = sources[base.id]
                if arg is None:
                    return access
                consumed = (i + 1 < len(body) and isinstance(body[i + 1], ast.Return)
                            and _iterates(body[i + 1].value, {target}))
                if ((access is value or isinstance(stmt, ast.While)) and _sequence(arg, bindings)
                        and (target is None or consumed)):
                    return access
            return
        if target is None:
            return
        if (root := _fraction(value, bindings)) and root in sources and target not in sources:
            position = (target, root)
        elif isinstance(value, ast.Name) and value.id in sources:
            sources[target] = sources[value.id]
        elif _derived(value, sources, bindings):
            if guarded is not None:
                del sources[guarded.id]
                guarded = None
            sources[target] = None
        elif isinstance(value, ast.List) and not value.elts and target not in sources:
            continue  # Output accumulator before a loop.
        else:
            return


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
            # Rejecting a character does not reject the empty string.
            test = stmt.test
            if (not stmt.orelse and isinstance(stmt.body[0], (ast.Return, ast.Raise))
                    and isinstance(test, ast.Compare) and len(test.ops) == 1 and isinstance(test.ops[0], ast.In)
                    and isinstance(test.left, ast.Constant) and isinstance(test.left.value, str) and test.left.value
                    and isinstance(test.comparators[0], ast.Name)):
                continue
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
    """Yield the subscript, never the enclosing assignment or method call."""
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
            access = _flow(body, arguments, fixed, bindings)
            if access:
                yield access
        # A nonempty tuple can still contain an empty string at index zero.
        yield from _characters(body, params, fixed, set(), allow_len)
