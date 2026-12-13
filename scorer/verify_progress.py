# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Look for a repeating integer state at the head of a Python while loop.

The language reference defines the repeated test. QuixBugs illustrates how a
bit operation or a midpoint update can leave that test unchanged.
https://docs.python.org/3/reference/compound_stmts.html#the-while-statement
https://github.com/jkoppel/QuixBugs/tree/4257f44b0ff1181dedaedee6a447e133219fcebf/python_programs
"""
import ast
import operator
from itertools import islice, product

from .verify_calls import _bindings, _function_declarations

# Only built-in integers and a symbolic one-element sequence enter the model.
# No source calls, attributes, imports, bytecode or user-defined objects.
_ARITHMETIC = {ast.Add: operator.add, ast.Sub: operator.sub, ast.BitAnd: operator.and_,
               ast.BitOr: operator.or_, ast.BitXor: operator.xor, ast.FloorDiv: operator.floordiv,
               ast.Mod: operator.mod}
_COMPARE = {ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt,
            ast.GtE: operator.ge, ast.Eq: operator.eq, ast.NotEq: operator.ne}
_MAX_NODES = 128
_INTS = (0, 1, 2, 3)


def _literal(node):
    return isinstance(node, ast.Constant) and type(node.value) is int and node.value.bit_length() <= 63


def _integer(node, state):
    if _literal(node):
        return node.value
    if isinstance(node, ast.Name) and type(state[node.id]) is int:
        return state[node.id]
    if isinstance(node, ast.BinOp):
        return _ARITHMETIC[type(node.op)](_integer(node.left, state), _integer(node.right, state))
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and state[node.value.id] == (1,):
        return (1,)[_integer(node.slice, state)]
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "len"
            and not node.keywords and len(node.args) == 1 and isinstance(node.args[0], ast.Name)
            and state[node.args[0].id] == (1,)):
        return 1
    raise ValueError


def _test(node, state):
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        return _COMPARE[type(node.ops[0])](_integer(node.left, state), _integer(node.comparators[0], state))
    if isinstance(node, ast.BoolOp):
        combine = all if isinstance(node.op, ast.And) else any
        return combine(_test(part, state) for part in node.values)
    return bool(_integer(node, state))


def _updates(body, state):
    """Stop a candidate path at any exit, unsupported statement or unknown effect."""
    for stmt in body:
        if isinstance(stmt, ast.If):
            yield from _updates(stmt.body if _test(stmt.test, state) else stmt.orelse, state)
        elif (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
              and isinstance(stmt.targets[0], ast.Name)):
            name = stmt.targets[0].id
            state[name] = _integer(stmt.value, state)
            yield name, stmt
        elif isinstance(stmt, ast.AugAssign) and isinstance(stmt.target, ast.Name):
            name = stmt.target.id
            state[name] = _ARITHMETIC[type(stmt.op)](_integer(stmt.target, state), _integer(stmt.value, state))
            yield name, stmt
        else:
            raise ValueError


def _seeds(fn, before):
    args = fn.args.posonlyargs + fn.args.args + fn.args.kwonlyargs
    if len(args) > 2:
        return
    sized = {node.args[0].id for stmt in before for node in ast.walk(stmt)
             if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "len"
             and node.args and isinstance(node.args[0], ast.Name)}
    choices = []
    for arg in args:
        sequence = arg.arg in sized
        if arg.annotation:
            kind = arg.annotation
            if (sequence and isinstance(kind, ast.Subscript)
                    and isinstance(kind.slice, ast.Name) and kind.slice.id == "int"):
                kind = kind.value
            if not isinstance(kind, ast.Name) or kind.id not in (("list", "tuple") if sequence else ("int",)):
                return
        choices.append(((1,),) if sequence else _INTS)
    for values in product(*choices):
        yield {arg.arg: values[i] for i, arg in enumerate(args)}


def _fixed_point(fn, before, loop):
    tested = {item.id for item in ast.walk(loop.test) if isinstance(item, ast.Name)}
    # An increment of a private counter can continue indefinitely. Ignore it only
    # when nothing reads it and no other loop statement can change its type.
    reads = {n.id for n in ast.walk(loop) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    writes = _bindings(loop)
    counters = {stmt.target.id for stmt in loop.body
                if isinstance(stmt, ast.AugAssign) and isinstance(stmt.target, ast.Name)
                and isinstance(stmt.op, (ast.Add, ast.Sub)) and _literal(stmt.value)
                and writes[stmt.target.id] == 1 and stmt.target.id not in reads}
    for state in _seeds(fn, before):
        try:
            for _ in _updates(before, state):
                pass
            for _ in range(3):
                if not _test(loop.test, state):
                    break
                previous = state.copy()
                site = None
                for name, stmt in _updates(loop.body, state):
                    if name in tested:
                        site = stmt
                if site and all(k in counters or previous.get(k) == v for k, v in state.items()):
                    # At equal bounds an inclusive comparison can be the fault,
                    # even when the update is correct for a half-open interval.
                    test = loop.test
                    if (isinstance(test, ast.Compare) and isinstance(test.ops[0], (ast.LtE, ast.GtE))
                            and _integer(test.left, state) == _integer(test.comparators[0], state)):
                        return test
                    return site
        except (ValueError, KeyError, ZeroDivisionError, IndexError):
            continue


def inspect_progress(tree):
    """Yield one update per small loop with a concrete repeating test state."""
    bindings = None
    for fn in _function_declarations(tree):
        loop = next((stmt for stmt in fn.body if isinstance(stmt, ast.While)), None)
        if loop is None or sum(1 for _ in islice(ast.walk(fn), _MAX_NODES + 1)) > _MAX_NODES:
            continue
        if bindings is None:
            bindings = _bindings(tree)
        if bindings["*"] or bindings["len"]:
            return
        before = fn.body[:fn.body.index(loop)]
        if before and isinstance(before[0], ast.Expr) and isinstance(before[0].value, ast.Constant):
            before = before[1:]
        site = _fixed_point(fn, before, loop)
        if site:
            yield site
