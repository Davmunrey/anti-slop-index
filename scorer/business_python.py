# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Predict one result from a small subset of Python syntax. Never load the target module."""
import ast
import operator
import warnings
from contextvars import ContextVar

from .verify_binding import mismatch, signature
from .verify_calls import _bindings

_BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg, ast.Not: operator.not_}
_COMPARE = {ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt,
            ast.GtE: operator.ge, ast.Eq: operator.eq, ast.NotEq: operator.ne}
_ALLOWED = (ast.If, ast.Return, ast.Assign, ast.Name, ast.Load, ast.Store, ast.Constant,
            ast.Call, ast.BinOp, ast.UnaryOp, ast.Compare, ast.IfExp, ast.BoolOp,
            ast.And, ast.Or, *_BINARY, *_UNARY, *_COMPARE)
_ERROR = "Cannot determine a bounded Python result for this example."


def _number(value):
    # This rejects strings, containers, infinities and NaN before arithmetic.
    if type(value) not in (int, float, bool) or not abs(value) <= 10**15:
        raise ValueError
    return value


# Recursive predictions re-enter through an analysis callback. Share this
# budget only for that call chain, including calls to sibling helpers.
_ACTIVE = ContextVar("business_call_budget", default=None)
_MAX_DEPTH = 8
_MAX_CALLS = 32


class _Budget:
    def __init__(self):
        self.depth = 0
        self.remaining = _MAX_CALLS


def _column(lines, node):
    prefix = lines[node.lineno - 1].encode()[:node.col_offset]
    return len(prefix.decode()) + 1


def _call_name(target):
    """Keep a module call distinct from a local function with the same name."""
    if isinstance(target, ast.Name):
        return target.id
    if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
        return target.value.id + "." + target.attr
    return None


def _resolve(lines, resolver):
    budget = _ACTIVE.get() or _Budget()

    def invoke(target, args, kwargs):
        if budget.depth >= _MAX_DEPTH or budget.remaining == 0:
            raise ValueError
        budget.depth += 1
        budget.remaining -= 1
        marker = _ACTIVE.set(budget)
        try:
            return _number(resolver(_call_name(target), args, kwargs, target.lineno, _column(lines, target)))
        finally:
            _ACTIVE.reset(marker)
            budget.depth -= 1

    return invoke


def _targets(tree, bindings, function):
    """Only direct top-level definitions and explicit imports can be resolved."""
    names = set()
    for stmt in tree.body:
        if isinstance(stmt, ast.FunctionDef) and not stmt.decorator_list:
            names.add(stmt.name)
        elif isinstance(stmt, ast.ImportFrom):
            names.update(alias.asname or alias.name for alias in stmt.names)
    names.difference_update((function, "list", "range"))
    return {name for name in names if bindings[name] == 1}


def _validate(body, bindings, targets):
    """Check every branch and return direct helper calls, including skipped ones."""
    calls = []
    pending = [(node, 1) for node in body]
    remaining = 512
    while pending:
        node, depth = pending.pop()
        remaining -= 1
        if remaining < 0 or depth > 32 or not isinstance(node, _ALLOWED):
            raise ValueError
        if isinstance(node, ast.Constant):
            _number(node.value)
        if isinstance(node, ast.Assign) and (len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name)):
            raise ValueError
        if isinstance(node, ast.Call):
            name = _call_name(node.func)
            if name in targets:
                keys = {k.arg for k in node.keywords}
                if (None in keys or len(keys) != len(node.keywords) or len(keys) + len(node.args) > 32
                        or any(isinstance(arg, ast.Starred) for arg in node.args)):
                    raise ValueError
                calls.append(node)
                pending.extend((arg, depth + 1) for arg in node.args)
                pending.extend((k.value, depth + 1) for k in node.keywords)
                continue
            # The inner range never becomes a callable or an intermediate result.
            if (bindings["list"] or bindings["range"] or name != "list"
                    or node.keywords or len(node.args) != 1):
                raise ValueError
            inner = node.args[0]
            if (not isinstance(inner, ast.Call) or not isinstance(inner.func, ast.Name)
                    or inner.func.id != "range" or inner.keywords or not 1 <= len(inner.args) <= 3):
                raise ValueError
            pending.extend((arg, depth + 1) for arg in inner.args)
        else:
            pending.extend((child, depth + 1) for child in ast.iter_child_nodes(node))
    return calls


def _value(node, env, resolve=None):
    if isinstance(node, ast.Constant):
        return _number(node.value)
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.Call) and _call_name(node.func) != "list":
        args = [_value(arg, env, resolve) for arg in node.args]
        kwargs = {k.arg: _value(k.value, env, resolve) for k in node.keywords}
        return resolve(node.func, args, kwargs)
    if isinstance(node, ast.UnaryOp):
        return _number(_UNARY[type(node.op)](_value(node.operand, env, resolve)))
    if isinstance(node, ast.BinOp):
        op = _BINARY[type(node.op)]
        return _number(op(_value(node.left, env, resolve), _value(node.right, env, resolve)))
    if isinstance(node, ast.Compare):
        left = _value(node.left, env, resolve)
        for i, op in enumerate(node.ops):
            right = _value(node.comparators[i], env, resolve)
            if not _COMPARE[type(op)](left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.IfExp):
        return _value(node.body if _value(node.test, env, resolve) else node.orelse, env, resolve)
    if isinstance(node, ast.BoolOp):
        for expr in node.values:
            answer = _value(expr, env, resolve)
            if bool(answer) == isinstance(node.op, ast.Or):
                break
        return answer
    raise ValueError


def _block(body, env, resolve):
    for stmt in body:
        if isinstance(stmt, ast.Assign):
            env[stmt.targets[0].id] = _value(stmt.value, env, resolve)
        elif isinstance(stmt, ast.If):
            result = _block(stmt.body if _value(stmt.test, env, resolve) else stmt.orelse, env, resolve)
            if result is not None:
                return result
        else:
            expr = stmt.value
            if isinstance(expr, ast.Call) and _call_name(expr.func) == "list":
                args = [_value(arg, env, resolve) for arg in expr.args[0].args]
                if not all(type(arg) is int for arg in args):
                    raise ValueError
                items = range(*args)
                if len(items) > 1024:
                    raise ValueError
                return list(items), expr
            return _value(expr, env, resolve), expr
    return None


def _arguments(params, args, kwargs):
    positions = [arg.arg for arg in params.posonlyargs + params.args]
    names = positions + [arg.arg for arg in params.kwonlyargs]
    if (params.vararg or params.kwarg or len(names) != len(set(names)) or len(names) > 32
            or mismatch(signature(params), len(args), tuple(kwargs))):
        raise ValueError
    env = {positions[i]: value for i, value in enumerate(args)}
    env.update(kwargs)
    # Positional defaults are aligned to the right. Required keyword-only
    # arguments carry an empty AST slot instead of a default expression.
    offset = len(positions) - len(params.defaults)
    for i, node in enumerate(params.defaults + params.kw_defaults, offset):
        if node is None:
            continue
        if not (isinstance(node, ast.Constant) or
                isinstance(node, ast.UnaryOp) and isinstance(node.operand, ast.Constant)):
            raise TypeError
        env.setdefault(names[i], _value(node, {}))
    return env


def _body(node):
    return node.body[1:] if ast.get_docstring(node, clean=False) is not None else node.body


def _local_functions(tree, bindings):
    """Decline local calls if module setup could replace a function before use."""
    functions = {}
    for stmt in _body(tree):
        if isinstance(stmt, (ast.Import, ast.ImportFrom)):
            continue
        if not isinstance(stmt, ast.FunctionDef) or stmt.decorator_list:
            return {}
        # Calls in annotations or defaults can change bindings during definition.
        for header in (stmt.args, stmt.returns):
            if header and any(isinstance(node, ast.Call) for node in ast.walk(header)):
                return {}
        if bindings[stmt.name] == 1 and stmt.name not in ("list", "range"):
            functions[stmt.name] = stmt
    return functions


def _run(fn, args, kwargs, invoke):
    result = _block(_body(fn), _arguments(fn.args, args, kwargs), invoke)
    if result is None:
        raise ValueError
    return result


def _local(tree, bindings, lines, root, args, kwargs, imports):
    """Check the reachable definitions once, then evaluate only selected branches."""
    functions = _local_functions(tree, bindings)
    targets = functions.keys() | imports.keys()
    checked = {}

    def prepare(fn, active):
        if fn.name in active or len(active) > _MAX_DEPTH:
            raise ValueError
        if fn.name in checked:
            return checked[fn.name]
        if len(checked) > _MAX_CALLS:  # Includes the entry point.
            raise ValueError
        checked[fn.name] = signature(fn.args)
        for call in _validate(_body(fn), bindings, targets):
            name = _call_name(call.func)
            target = imports[name][0] if name in imports else prepare(functions[name], active + (fn.name,))
            if mismatch(target, len(call.args), tuple(k.arg for k in call.keywords)):
                raise ValueError
        return checked[fn.name]

    def resolve(name, positional, named, line, column):
        if name in imports:
            return imports[name][1](positional, named, line, column)
        return _run(functions[name], positional, named, invoke)[0]

    prepare(root, ())
    invoke = _resolve(lines, resolve)
    return _run(root, args, kwargs, invoke)


def predict(source: str, function: str, args: list, kwargs=None, resolver=None, *, imports=None):
    """Trusted snapshot analysis may supply verified import signatures and callbacks."""
    if kwargs is None:
        kwargs = {}
    try:
        if (type(source) is not str or len(source) > 131072 or len(source.encode()) > 131072
                or type(function) is not str or type(args) is not list or type(kwargs) is not dict
                or len(args) + len(kwargs) > 32
                or any(type(k) is not str or len(k) > 128 or not k.isidentifier() for k in kwargs)
                or any(type(arg) not in (int, bool) or abs(arg) > 10**9 for arg in (*args, *kwargs.values()))):
            raise ValueError
        source = source.replace("\r\n", "\n").replace("\r", "\n")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(source)
        bindings = _bindings(tree)
        if bindings["*"] or bindings[function] != 1:
            raise ValueError
        fn, = (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == function)
        if fn.decorator_list:
            raise ValueError
        lines = source.split("\n")
        if resolver is None:
            value, expr = _local(tree, bindings, lines, fn, args, kwargs, imports or {})
        else:
            _validate(_body(fn), bindings, _targets(tree, bindings, function))
            value, expr = _run(fn, args, kwargs, _resolve(lines, resolver))
        return value, expr.lineno, _column(lines, expr)
    except (ArithmeticError, KeyError, RecursionError, SyntaxError, TypeError, ValueError):
        raise ValueError(_ERROR) from None
