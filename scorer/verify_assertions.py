# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Explain S101 where the file and function names both suggest a test."""
import ast

from .behavior_trace import is_test


def _fixture(decorator):
    target = decorator.func if isinstance(decorator, ast.Call) else decorator
    return ((isinstance(target, ast.Name) and target.id == "fixture")
            or (isinstance(target, ast.Attribute) and target.attr == "fixture"))


def _test_assertions(tree, lines):
    """Match assertions in test functions and methods, excluding nested scopes."""
    functions = (ast.FunctionDef, ast.AsyncFunctionDef)
    for declaration in tree.body:
        methods = (declaration.body if isinstance(declaration, ast.ClassDef)
                   and declaration.name.startswith("Test") else [declaration])
        for fn in methods:
            if (not isinstance(fn, functions) or not fn.name.startswith("test_")
                    or any(_fixture(decorator) for decorator in fn.decorator_list)):
                continue
            pending = list(fn.body)
            while pending:
                node = pending.pop()
                if isinstance(node, ast.Assert):
                    line = lines[node.lineno - 1]
                    column = node.col_offset
                    if not line.isascii():
                        column = len(line.encode("utf-8")[:column].decode("utf-8"))
                    yield node.lineno, column + 1
                elif not isinstance(node, (*functions, ast.ClassDef)):
                    pending.extend(ast.iter_child_nodes(node))


def explain_test_assertions(filename, tree, lines, findings):
    """Keep the original rule, location, reference and blocking decision."""
    assertions = [issue for issue in findings if issue["rule"] == "S101"]
    if not assertions or not is_test(filename):
        return
    sites = set(_test_assertions(tree, lines))
    for issue in assertions:
        if (issue["line"], issue["column"]) in sites:
            issue["problem"] = ("The file and function names suggest a test. "
                                "Optimized Python can omit assertions.")
            issue["fix"] = ("Check that the test runner collects this case and fails on a wrong result. "
                            "Use an explicit check for runtime enforcement.")
