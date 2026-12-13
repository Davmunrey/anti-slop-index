# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compare the validation of one estimator's paired training and inference methods.

The default numeric validation can preserve an integer array. Whether a later
operation converts that array is outside this check.
https://scikit-learn.org/stable/modules/generated/sklearn.utils.validation.validate_data.html
https://scikit-learn.org/stable/modules/generated/sklearn.utils.check_array.html
https://numpy.org/doc/stable/user/basics.types.html
https://github.com/scikit-learn/scikit-learn/pull/35609
"""
import ast

from .verify_calls import _bindings


def _float_only(dtype):
    options = dtype.elts if isinstance(dtype, (ast.List, ast.Tuple)) else [dtype]
    return bool(options) and all(isinstance(item, ast.Attribute) and isinstance(item.value, ast.Name)
                                 and item.attr in ("float32", "float64") for item in options)


def _forwards(result, data):
    """The return must pass the validated input directly to an estimator method."""
    if not isinstance(result, ast.Return) or not isinstance(result.value, ast.Call):
        return False
    call = result.value
    if call.args and isinstance(call.args[0], ast.Call):
        call = call.args[0]  # A reduction of the model output.
    return (isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name)
            and call.func.value.id == "self" and bool(call.args)
            and isinstance(call.args[0], ast.Name) and call.args[0].id == data)


def _validation(fn, validator):
    args = fn.args.posonlyargs + fn.args.args
    if len(args) < 2 or args[0].arg != "self":
        return
    data = args[1].arg
    if _bindings(fn)[data] != 2:  # The parameter and its validated replacement.
        return
    for i, stmt in enumerate(fn.body):
        if not isinstance(stmt, (ast.Expr, ast.Assign)):
            return  # A guard or conversion may already handle integer input.
        if not (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
                and isinstance(stmt.targets[0], ast.Name) and stmt.targets[0].id == data):
            continue
        call = stmt.value
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                and call.func.id == validator and len(call.args) == 2
                and all(isinstance(a, ast.Name) for a in call.args)
                and [a.id for a in call.args] == ["self", data]):
            return
        keywords = {kw.arg: kw.value for kw in call.keywords}
        if keywords.keys() & {None, "skip_check_array", "validate_separately", "y"}:
            return
        return call, keywords, data, i


def _mismatch(train, infer, validator):
    if infer.decorator_list or any(not isinstance(d, ast.Call) or not isinstance(d.func, ast.Name)
                                   or d.func.id != "_fit_context" for d in train.decorator_list):
        return
    fit = _validation(train, validator)
    prediction = _validation(infer, validator)
    if not fit or not prediction or not _float_only(fit[1].get("dtype")):
        return
    call, keywords, data, i = prediction
    reset = keywords.get("reset")
    if ("dtype" not in keywords and isinstance(reset, ast.Constant) and reset.value is False
            and i == len(infer.body) - 2 and _forwards(infer.body[-1], data)):
        return call


def inspect_dtype(tree):
    """Only trust a single unshadowed direct import. Do not infer the result type."""
    names = [item.asname or item.name for node in tree.body
             if isinstance(node, ast.ImportFrom) and not node.level and node.module == "sklearn.utils.validation"
             for item in node.names if item.name == "validate_data"]
    if len(names) != 1:
        return
    bindings = _bindings(tree)
    if bindings["*"] or bindings[names[0]] != 1:
        return
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        methods = {fn.name: fn for fn in cls.body if isinstance(fn, ast.FunctionDef)}
        counts = _bindings(cls)
        for name in ("predict", "transform"):
            fit = "fit_" + name
            if fit in methods and name in methods and counts[fit] == counts[name] == 1:
                site = _mismatch(methods[fit], methods[name], names[0])
                if site:
                    yield site
