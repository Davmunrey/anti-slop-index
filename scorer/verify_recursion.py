# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Look for integer inputs that re-enter a direct call with the same arguments."""
import ast
import operator
import re
from collections import Counter
from itertools import islice, product

from .verify_calls import _bindings

# Both front ends produce the same small language of comparisons, assignments
# and tail calls. There is no loop, function dispatch or source evaluation.
_SCALARS = (1, 2, 0)
_ARRAYS = ((0,), (1,))
_OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "%": operator.mod,
        "//": operator.floordiv, "<": operator.lt, "<=": operator.le, ">": operator.gt,
        ">=": operator.ge, "==": operator.eq, "!=": operator.ne, "[]": operator.getitem}
_PYTHON = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Mod: "%", ast.FloorDiv: "//",
           ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}
PROBLEM = "This recursive call can repeat the same arguments."
FIX = "Check that the base case covers small inputs and each call reduces the remaining work."


def _value(expr, env):
    if isinstance(expr, str):
        return env[expr]
    if type(expr) is int:
        return expr
    op, first, second = expr
    left, right = _value(first, env), _value(second, env)
    # No signed remainder or overflow differences between languages. Permit
    # arrays only as references passed through unchanged or read at index 0.
    expected = tuple if op == "[]" else int
    if type(right) is not int or type(left) is not expected:
        raise ValueError
    result = _OPS[op](left, right)
    if not 0 <= result <= 1000000:
        raise ValueError
    return result


def _path(block, env):
    for op, *operands in block:
        if op == "stop":
            return False
        if op == "call":
            node, args = operands
            return node, tuple(_value(a, env) for a in args)
        if op == "if":
            condition, yes, no = operands
            test = _value(condition, env)
            if type(test) is not bool:
                raise ValueError
            result = _path(yes if test else no, env)
            if result is not None:
                return result
        else:
            name, value = operands
            if name in env:
                raise ValueError
            env[name] = _value(value, env)


def _recursive(block):
    return any(s[0] == "call" or s[0] == "if" and (_recursive(s[2]) or _recursive(s[3])) for s in block)


def _witness(parameters, program):
    names = [name for name, _ in parameters]
    if not 1 <= len(set(names)) == len(names) <= 4 or not _recursive(program):
        return
    for sample in product(*(domain for _, domain in parameters)):
        try:
            result = _path(program, {name: sample[i] for i, name in enumerate(names)})
        except (KeyError, ValueError, ZeroDivisionError, IndexError):
            continue
        if result and result[1] == sample and all(type(v) is type(result[1][i]) for i, v in enumerate(sample)):
            return result[0], sample


def _py_expr(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Constant) and type(node.value) is int and 0 <= node.value <= 1000000:
        return node.value
    if isinstance(node, ast.BinOp):
        return _PYTHON[type(node.op)], _py_expr(node.left), _py_expr(node.right)
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        return _PYTHON[type(node.ops[0])], _py_expr(node.left), _py_expr(node.comparators[0])
    raise ValueError


def _py_block(body, name):
    for stmt in body:
        if isinstance(stmt, ast.If):
            yield ("if", _py_expr(stmt.test), list(_py_block(stmt.body, name)),
                   list(_py_block(stmt.orelse, name)))
        elif isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            yield "let", stmt.targets[0].id, _py_expr(stmt.value)
        elif isinstance(stmt, ast.Return):
            expr = stmt.value
            if (isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name)
                    and expr.func.id == name and not expr.keywords):
                yield "call", expr, tuple(map(_py_expr, expr.args))
            else:
                yield ("stop",)
            return
        else:
            raise ValueError


def inspect_recursion(tree):
    bindings = _bindings(tree)
    for fn in tree.body:
        if not isinstance(fn, ast.FunctionDef) or fn.decorator_list or bindings[fn.name] != 1 or bindings["*"]:
            continue
        args = fn.args
        params = args.posonlyargs + args.args
        if (args.vararg or args.kwarg or args.kwonlyargs or len(params) > 4
                or any(p.annotation and not (isinstance(p.annotation, ast.Name) and p.annotation.id == "int")
                       for p in params)):
            continue
        body = fn.body[1:] if ast.get_docstring(fn, clean=False) is not None else fn.body
        nodes = list(islice(ast.walk(fn), 257))
        if (len(nodes) > 256 or any(isinstance(n, (ast.Yield, ast.YieldFrom)) for n in nodes)
                or not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == fn.name
                           for n in nodes)):
            continue
        try:
            match = _witness([(p.arg, _SCALARS) for p in params], list(_py_block(body, fn.name)))
        except (ValueError, KeyError, RecursionError):
            continue
        if match:
            yield match


_FUNCTION = {"java": "method_declaration", "csharp": "method_declaration", "go": "function_declaration",
             "typescript": "function_declaration", "tsx": "function_declaration", "javascript": "function_declaration"}
_PARAMS = {"java": r"(int|long|int\[\])\s+(\w+)", "csharp": r"(int|long)\s+(\w+)",
           "go": r"(\w+)\s+(int|int32|int64)", "javascript": r"(\w+)",
           "typescript": r"(\w+)\s*:\s*number", "tsx": r"(\w+)\s*:\s*number"}


def _children(node):
    return [c for c in node.named_children() if not c.kind().endswith("comment")]


def _expr(node, lang):
    kind = node.kind()
    if kind == "identifier":
        return node.text()
    if (kind in ("decimal_integer_literal", "integer_literal", "int_literal", "number")
            and re.fullmatch(r"0|[1-9][0-9]{0,5}", node.text())):
        return int(node.text())
    if kind in ("parenthesized_expression", "argument"):
        child, = _children(node)
        if kind == "argument" and child.text() != node.text():
            raise ValueError
        return _expr(child, lang)
    if kind == "array_access" and lang == "java":
        return "[]", _expr(node.field("array"), lang), _expr(node.field("index"), lang)
    if kind == "binary_expression":
        op = node.field("operator").text()
        if op == "/" and lang in ("java", "go", "csharp"):
            op = "//"
        op = {"===": "==", "!==": "!="}.get(op, op)
        if op in _OPS:
            return op, _expr(node.field("left"), lang), _expr(node.field("right"), lang)
    raise ValueError


def _block(node, lang, name):
    kind = node.kind()
    if kind in ("block", "statement_block", "statement_list", "else_clause"):
        for child in _children(node):
            yield from _block(child, lang, name)
    elif kind == "if_statement" and not node.field("initializer"):
        other = node.field("alternative")
        yield ("if", _expr(node.field("condition"), lang), list(_block(node.field("consequence"), lang, name)),
               list(_block(other, lang, name)) if other else [])
    elif kind == "local_variable_declaration" and lang == "java":
        typ, var = _children(node)
        if typ.text() != "int":
            raise ValueError
        yield "let", var.field("name").text(), _expr(var.field("value"), lang)
    elif kind == "return_statement":
        expr, = _children(node)
        if expr.kind() == "expression_list":
            expr, = _children(expr)
        target = expr.field("name") if lang == "java" else expr.field("function")
        if (expr.kind() in ("method_invocation", "invocation_expression", "call_expression")
                and target and target.text() == name and not expr.field("object")):
            yield "call", expr, tuple(_expr(a, lang) for a in _children(expr.field("arguments")))
        else:
            yield ("stop",)
    else:
        raise ValueError


def suggestion(values):
    inputs = ", ".join("a singleton array containing " + str(x[0]) if isinstance(x, tuple) else str(x)
                       for x in values)
    return f"Test arguments ({inputs}). " + FIX


def parsed(root, lang):
    """Report one fixed point per unambiguous declaration with simple parameters."""
    if lang not in _FUNCTION:
        return
    if lang == "go" and root.find_all(any=[{"kind": "type_spec"}, {"kind": "type_alias"}]):
        return
    functions = [fn for fn in root.find_all(any=[{"kind": _FUNCTION[lang]}]) if fn.field("name")]
    counts = Counter(fn.field("name").text() for fn in functions)
    for fn in functions:
        name = fn.field("name").text()
        if (counts[name] != 1 or not fn.field("body") or not fn.field("parameters")
                or fn.range().end.index - fn.range().start.index > 4096):
            continue
        try:
            params = []
            for item in _children(fn.field("parameters")):
                param = re.fullmatch(_PARAMS[lang], item.text())
                if not param:
                    raise ValueError
                key = param[2] if lang in ("java", "csharp") else param[1]
                params.append((key, _ARRAYS if param[1] == "int[]" else _SCALARS))
            if name in dict(params) or len(params) > 4:
                continue
            program = list(_block(fn.field("body"), lang, name))
            match = _witness(params, program)
        except (ValueError, AttributeError, RecursionError):
            continue
        if match:
            site, values = match
            location = site.range().start
            yield {"rule": "RECURSE001", "name": "recursive-fixed-point", "line": location.line + 1,
                       "column": location.column + 1, "problem": PROBLEM,
                       "fix": suggestion(values), "reference": None}
