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


def _setup(stmt, params):
    """Counters and empty output lists cannot establish a nonempty input."""
    if not (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
            and isinstance(stmt.targets[0], ast.Name) and stmt.targets[0].id not in params):
        return False
    value = stmt.value
    return ((isinstance(value, ast.List) and not value.elts)
            or (isinstance(value, ast.Constant) and type(value.value) is int))


def _seed(body, params, allow_range):
    """A first element followed by a loop over the remaining elements."""
    offset = 0
    while offset < len(body) and _setup(body[offset], params):
        offset += 1
    body = body[offset:]
    if len(body) < 2 or not isinstance(body[0], (ast.Assign, ast.AnnAssign)):
        return
    value = body[0].value
    loop = next((stmt for stmt in body[1:] if not _setup(stmt, params)), None)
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


def _known(value, names):
    return isinstance(value, ast.Name) and value.id in names


def _separated(value, names, methods):
    """An explicit delimiter creates at least one piece, but each piece can be empty."""
    return (isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute)
            and value.func.attr in methods and _known(value.func.value, names)
            and not value.keywords and len(value.args) == 1 and isinstance(value.args[0], ast.Constant)
            and isinstance(value.args[0].value, (str, bytes)) and bool(value.args[0].value))


def _imports(tree, bindings):
    """Only trust unambiguous module-level standard library imports."""
    names = {}
    if bindings["*"]:
        return names
    for stmt in tree.body:
        if isinstance(stmt, ast.Import):
            for item in stmt.names:
                name = item.asname or item.name
                if bindings[name] == 1:
                    names[name] = item.name
        elif isinstance(stmt, ast.ImportFrom) and not stmt.level:
            for item in stmt.names:
                name = item.asname or item.name
                if bindings[name] == 1:
                    names[name] = f"{stmt.module}.{item.name}"
    return names


def _producer(func, imports):
    if isinstance(func, ast.Name):
        return imports.get(func.id)
    if isinstance(func, ast.Attribute) and _known(func.value, imports):
        return f"{imports[func.value.id]}.{func.attr}"


def _parallel(arg, names, bindings, checked):
    """zip and map stop with the shortest input, even if another input has a guard."""
    if not (isinstance(arg, ast.Call) and isinstance(arg.func, ast.Name)
            and arg.func.id in {"zip", "map"} and not bindings[arg.func.id] and not arg.keywords):
        return False
    inputs = arg.args[1:] if arg.func.id == "map" else arg.args
    return (all(_known(seq, names) for seq in inputs)
            and any(seq.id not in checked for seq in inputs))


def _selection(arg, names, bindings):
    """Materializing these expressions can produce no rows even from a full input."""
    if _plain_call(arg, "filter", 2) and not bindings["filter"]:
        return _known(arg.args[1], names) and not isinstance(arg.args[0], ast.Starred)
    if isinstance(arg, ast.BinOp) and isinstance(arg.op, (ast.Sub, ast.BitAnd)) and not bindings["set"]:
        return all(_plain_call(side, "set", 1) and _known(side.args[0], names)
                   for side in (arg.left, arg.right))
    return False


def _materialized(value, names, checked):
    """A filtered comprehension may be empty even over a nonempty split."""
    if not isinstance(value, (ast.ListComp, ast.GeneratorExp)) or len(value.generators) != 1:
        return False
    loop = value.generators[0]
    if loop.ifs:
        return (_known(loop.iter, names) or _separated(loop.iter, names, {"split", "rsplit"})
                or (isinstance(loop.iter, ast.Call) and isinstance(loop.iter.func, ast.Attribute)
                    and loop.iter.func.attr in {"split", "rsplit", "splitlines"}
                    and _known(loop.iter.func.value, names) and not loop.iter.args and not loop.iter.keywords))
    return _known(loop.iter, names) and loop.iter.id not in checked


def _derived(value, names, bindings, imports, checked, iterators):
    """After an emptiness check, require an operation that can discard every item."""
    if _endpoint(value) and _separated(value.value, names, {"partition", "rpartition"}):
        return True
    if (isinstance(value, ast.Subscript) and isinstance(value.slice, ast.Slice) and value.slice.step is None
            and (_known(value.value, names) or _separated(value.value, names, {"split", "rsplit"}))):
        start, end = value.slice.lower, value.slice.upper
        return (_positive(start) or _known(start, checked.offsets)
                or (isinstance(start, ast.BinOp) and isinstance(start.op, ast.Add) and _positive(start.right)
                    and _known(start.left, checked.offsets or names))
                or (isinstance(end, ast.UnaryOp) and isinstance(end.op, ast.USub) and _positive(end.operand)))
    if isinstance(value, ast.ListComp):
        return _materialized(value, names, checked)
    if not isinstance(value, ast.Call):
        return False
    func = value.func
    producer = _producer(func, imports)
    if producer == "re.findall":
        return len(value.args) in {2, 3} and _known(value.args[1], names) and not value.keywords
    if producer in {"heapq.nlargest", "heapq.nsmallest"}:
        if len(value.args) != 2 or not _positive(value.args[0]) or any(kw.arg != "key" for kw in value.keywords):
            return False
        arg = value.args[1]
    elif len(value.args) == 1 and (producer == "collections.deque" or
                                  (isinstance(func, ast.Name) and func.id in {"sorted", "list", "tuple", "memoryview"}
                                   and not bindings["*"] and not bindings[func.id])):
        if value.keywords and not _known(func, {"sorted"}):
            return False
        arg = value.args[0]
    else:
        arg = None
    if arg is not None:
        return (_materialized(arg, names, checked) or _selection(arg, names, bindings)
                or _parallel(arg, names, bindings, checked) or _known(arg, iterators)
                or (_known(arg, names) and arg.id not in checked))
    if not isinstance(func, ast.Attribute):
        return False
    source = func.value
    if (isinstance(source, ast.Call) and not source.args and not source.keywords
            and isinstance(source.func, ast.Attribute) and source.func.attr in {"strip", "lstrip", "rstrip"}):
        source = source.func.value
        checked = ()  # Trimming can remove the last character.
    if not isinstance(source, ast.Name) or source.id not in names:
        return False
    if func.attr in {"split", "rsplit"}:
        # Splitting on an explicit delimiter always produces at least one piece.
        return (all(kw.arg == "maxsplit" for kw in value.keywords)
                and (not value.args or (isinstance(value.args[0], ast.Constant) and value.args[0].value is None)))
    if value.keywords:
        return False
    if func.attr == "get" and len(value.args) == 2:
        default = value.args[1]
        # A list fallback tells us nothing about the length of an existing value.
        return ((isinstance(default, ast.List) and _indexable_item(names.get(source.id), bindings))
                or (isinstance(default, ast.Tuple) and not default.elts)
                or (isinstance(default, ast.Constant) and default.value in ("", b"")))
    return not value.args and (func.attr in {"strip", "lstrip", "rstrip"} or
                               (func.attr == "splitlines" and source.id not in checked))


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
    element = item.value if isinstance(item, ast.Subscript) else item
    if _known(element, {"int", "float", "bool", "complex", "dict", "set", "Dict", "Mapping"}):
        return False
    return not _fixed_tuple(item, bindings)


def _unwrap(value):
    """Unwrap only eager string operations, never a conditional expression."""
    if isinstance(value, ast.UnaryOp) and isinstance(value.op, ast.Not):
        value = value.operand
    if isinstance(value, ast.Compare):
        if len(value.ops) == 1 and _endpoint(value.left) and _endpoint(value.comparators[0]):
            return value.left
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
    elif isinstance(stmt, ast.Return):
        expr = stmt.value
        if (isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute) and expr.func.attr == "join"
                and isinstance(expr.func.value, ast.Constant) and isinstance(expr.func.value.value, (str, bytes))
                and len(expr.args) == 1 and not expr.keywords):
            expr = expr.args[0]
        if not _iterates(expr, sources):
            return
        loop, value = expr.generators[0], expr.elt
        if loop.ifs:
            return
    else:
        return
    value = _unwrap(value)
    if _key(value):
        value = value.value
    if (isinstance(loop.iter, ast.Name) and isinstance(loop.target, ast.Name) and _endpoint(value)
            and isinstance(value.value, ast.Name) and value.value.id == loop.target.id
            and _rows(sources.get(loop.iter.id), bindings)):
        return value


def _rows(arg, bindings):
    return (arg and _sequence(arg, bindings) and _indexable_item(arg, bindings)
            and not _known(arg.annotation, {"str", "bytes", "bytearray"}))


def _append_loop(stmt, sources, outputs):
    """Read through a local filter loop with no fallback or secondary writes."""
    if not (isinstance(stmt, ast.For) and not stmt.orelse and _known(stmt.iter, sources)
            and len(stmt.body) == 1):
        return
    step = stmt.body[0]
    if isinstance(step, ast.If) and len(step.body) == 1 and not step.orelse:
        step = step.body[0]
    if not (isinstance(step, ast.Expr) and isinstance(step.value, ast.Call)):
        return
    call = step.value
    if not (isinstance(call.func, ast.Attribute) and call.func.attr in {"append", "extend"}
            and _known(call.func.value, outputs) and len(call.args) == 1 and not call.keywords):
        return
    # The loop target may shadow either sequence. Reject nested writes and arbitrary calls.
    for node in ast.walk(stmt):
        if (isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)
                and (node.id in outputs or node.id in sources)):
            return
        if (isinstance(node, ast.Call) and node is not call
                and not (isinstance(stmt.target, ast.Name) and isinstance(node.func, ast.Attribute)
                         and node.func.attr == "get" and _known(node.func.value, {stmt.target.id}))):
            return
    return call.func.value.id


def _mutation(stmt, sources):
    """Return the changed name and whether the operation can shrink its collection."""
    loop = isinstance(stmt, ast.While)
    membership = isinstance(stmt, ast.If)
    if loop or membership:
        if len(stmt.body) != 1 or stmt.orelse:
            return
        test, stmt = stmt.test, stmt.body[0]
    if not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
            and isinstance(stmt.value.func, ast.Attribute) and _known(stmt.value.func.value, sources)):
        return
    call = stmt.value
    name, method = call.func.value.id, call.func.attr
    if membership:
        if (isinstance(test, ast.Compare) and len(test.ops) == 1 and isinstance(test.ops[0], ast.In)
                and _known(test.comparators[0], {name}) and method == "remove" and not call.keywords
                and len(call.args) == 1 and isinstance(test.left, ast.Name) and _known(call.args[0], {test.left.id})):
            return name, True
        return
    if (not loop and not call.args and method in {"sort", "reverse"}
            and all(method == "sort" and kw.arg in {"key", "reverse"}
                    and isinstance(kw.value, (ast.Name, ast.Lambda, ast.Constant)) for kw in call.keywords)):
        return name, False
    if not loop and method == "clear" and not call.args and not call.keywords:
        return name, True
    if not _removal(call):
        return
    if loop and isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And) and len(test.values) == 2:
        test, condition = test.values
        item = condition.left if isinstance(condition, ast.Compare) else _unwrap(condition)
        if (isinstance(item, ast.Call) and isinstance(item.func, ast.Attribute) and item.func.attr == "get"
                and len(item.args) == 1 and isinstance(item.args[0], ast.Constant) and not item.keywords):
            item = item.func.value
        if not (_endpoint(item) and _known(item.value, {name})):
            return
    if not loop or _known(test, {name}):
        return name, True


def _offset(value, offsets):
    """A positive scale and a constant shift leave an index unbounded above."""
    while isinstance(value, ast.BinOp):
        if not (isinstance(value.op, (ast.Add, ast.Sub, ast.Mult)) and _positive(value.right)):
            return False
        value = value.left
    return _known(value, offsets)


class _Protection:
    """Aliases share an identity. A destructive operation invalidates all its earlier guards."""

    def __init__(self, names):
        self.identity = {name: object() for name in names}
        self.nonempty = set()
        self.offsets = set()

    def __contains__(self, name):
        return self.identity.get(name) in self.nonempty

    def guard(self, test, allow_len):
        # Exiting on any empty input checks them all. A lower bound on
        # an offset says nothing about whether a slice starts past the end.
        tests = test.values if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.Or) else (test,)
        for term in tests:
            seq = _empty(term, allow_len)
            if _known(seq, self.identity):
                self.nonempty.add(self.identity[seq.id])
            elif (isinstance(term, ast.Compare) and _known(term.left, self.identity) and len(term.ops) == 1
                  and isinstance(term.ops[0], (ast.Lt, ast.LtE))
                  and (_integer(term.comparators[0], 0) or _positive(term.comparators[0]))):
                self.offsets.add(term.left.id)
            else:
                return False
        return True

    def shrink(self, name):
        self.nonempty.discard(self.identity[name])


def _removal(call):
    if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and not call.keywords):
        return False
    return ((call.func.attr == "popleft" and not call.args) or
            (call.func.attr == "pop" and (not call.args or (len(call.args) == 1 and _integer(call.args[0], 0)))))


def _deque(arg, imports):
    annotation = arg.annotation
    outer = annotation.value if isinstance(annotation, ast.Subscript) else annotation
    return _producer(outer, imports) in {"collections.deque", "typing.Deque"}


def _mutable(arg, call, imports):
    """Accept only known mutable annotations. A mapping pop has a different contract."""
    if _deque(arg, imports):
        return not call.args
    outer = arg.annotation.value if isinstance(arg.annotation, ast.Subscript) else arg.annotation
    return call.func.attr == "pop" and _known(outer, {"list", "List", "bytearray", "MutableSequence"})


def _returns(body, index, target):
    """Limit ambiguous untyped pops to values consumed immediately by the caller."""
    if index + 1 >= len(body) or not isinstance(body[index + 1], ast.Return):
        return False
    value = body[index + 1].value
    if isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute):
        value = value.func.value
    return _known(value, {target})


def _eager(value, bindings):
    """Return a required endpoint inside a size, truth, numeric or bitwise expression."""
    if (isinstance(value, ast.Call) and _known(value.func, {"len", "bool"})
            and not bindings[value.func.id] and not bindings["*"] and len(value.args) == 1 and not value.keywords):
        value = value.args[0]
    if isinstance(value, ast.BinOp):
        if _endpoint(value.left) and (_endpoint(value.right) or _positive(value.right)):
            return value.left
        if _positive(value.left) and _endpoint(value.right):
            return value.right
    elif _endpoint(value):
        return value


def _flow(body, arguments, fixed, bindings, imports):
    """Follow straight-line copies. A check on the input need not cover its filtered result."""
    # Preserve the input annotation through aliases. None marks a local producer.
    sources = {a.arg: a for a in arguments if a.arg not in fixed and a.arg not in {"self", "cls"}}
    checked = _Protection(sources)
    position = None
    outputs = set()
    iterators = set()
    for i, stmt in enumerate(body):
        if (isinstance(stmt, ast.If) and not stmt.orelse
                and isinstance(stmt.body[0], (ast.Return, ast.Raise))):
            if not checked.guard(stmt.test, not bindings["len"] and not bindings["*"]):
                return
            continue
        row = _row_read(stmt, sources, bindings)
        if row:
            return row
        if mutation := _mutation(stmt, sources):
            changed, shrinking = mutation
            arg = sources[changed]
            if arg is not None and not (_sequence(arg, bindings) or _deque(arg, imports)):
                return
            if shrinking:
                checked.shrink(changed)
            sources[changed] = None
            position = None
            continue
        if output := _append_loop(stmt, sources, outputs):
            sources[output] = None
            checked.identity[output] = object()
            outputs.remove(output)
            position = None
            continue
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            target = stmt.targets[0].id
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            target = stmt.target.id
        elif isinstance(stmt, (ast.Return, ast.While)):
            target = None
        else:
            return
        value = stmt.test if isinstance(stmt, ast.While) else stmt.value
        outputs.discard(target)
        if _removal(value) and _known(value.func.value, sources):
            root = value.func.value.id
            arg = sources[root]
            if arg and arg.annotation and not _mutable(arg, value, imports):
                return
            if root not in checked:
                if arg and not arg.annotation and target is not None and not _returns(body, i, target):
                    return
                return value
            if target is None or target in sources:
                return
            checked.shrink(root)
            checked.offsets.discard(target)
            iterators.discard(target)
            position = None
            continue
        eager = _eager(value, bindings)
        access = eager or _unwrap(value)
        if isinstance(access, ast.Subscript) and isinstance(access.value, ast.Name) and access.value.id in sources:
            root, index = access.value.id, access.slice
            calculated = (isinstance(index, ast.Name) and position == (index.id, root))
            if root in checked and _endpoint(access):
                if target is not None and access is value and _rows(sources[root], bindings):
                    sources[target] = None
                    checked.identity[target] = object()
                    checked.offsets.discard(target)
                    iterators.discard(target)
                    position = None
                    continue
                return
            if (root not in checked and (calculated or _fraction(index, bindings) == root)
                    and (sources[root] is None or _sequence(sources[root], bindings))):
                return access
        position = None
        if isinstance(access, ast.Subscript) and isinstance(access.slice, ast.Slice):
            access = access.value
        record = _key(access)
        if record:
            access = access.value
        if _endpoint(access) and not _separated(access.value, sources, {"partition", "rpartition"}):
            base = access.value
            if _derived(base, sources, bindings, imports, checked, iterators):
                return access
            if (_key(base) and isinstance(base.value, ast.Name) and base.value.id in sources
                    and (record or (target is None and access is value))
                    and _indexable_item(sources[base.value.id], bindings)):
                return access
            if isinstance(base, ast.Name) and base.id in sources:
                arg = sources[base.id]
                if base.id in checked:
                    return
                if arg is None or (eager and eager is not value and _sequence(arg, bindings)):
                    return access
                consumed = False
                if i + 1 < len(body) and isinstance(body[i + 1], ast.Return):
                    expr = body[i + 1].value
                    consumed = (_iterates(expr, {target}) or
                                (_iterates(expr, {base.id}) and not _known(expr.generators[0].target, {target})
                                 and any(_known(n, {target}) for n in ast.walk(expr.elt))))
                if ((access is value or isinstance(stmt, ast.While)) and _sequence(arg, bindings)
                        and (target is None or consumed)):
                    return access
            return
        if target is None:
            return
        if target not in sources and isinstance(value, ast.BinOp) and _offset(value, checked.offsets):
            checked.offsets.add(target)
            iterators.discard(target)
            continue
        checked.offsets.discard(target)
        if (root := _fraction(value, bindings)) and root in sources and target not in sources:
            position = (target, root)
        elif (_plain_call(value, "len", 1) and not bindings["len"] and not bindings["*"]
              and _known(value.args[0], sources) and target not in sources):
            pass  # Measuring a sequence does not establish that it has an element.
        elif isinstance(value, ast.Name) and value.id in sources:
            sources[target] = sources[value.id]
            checked.identity[target] = checked.identity[value.id]
        elif isinstance(value, ast.GeneratorExp) and _materialized(value, sources, checked) and target not in sources:
            iterators.add(target)
            continue
        elif _derived(value, sources, bindings, imports, checked, iterators):
            checked.identity[target] = object()
            sources[target] = None
        elif isinstance(value, ast.List) and not value.elts and target not in sources:
            outputs.add(target)
        else:
            return
        iterators.discard(target)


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
    """Yield the subscript or removal call that requires a nonempty sequence."""
    bindings = _bindings(tree)
    imports = _imports(tree, bindings)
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
            access = _flow(body, arguments, fixed, bindings, imports)
            if access:
                yield access
        # A nonempty tuple can still contain an empty string at index zero.
        yield from _characters(body, params, fixed, set(), allow_len)
