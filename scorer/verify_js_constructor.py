# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Add context to React diagnostics on guarded JavaScript constructors."""
import os

from .verify_calls import MAX_MODULE


def _constructor_sites(source):
    """Recognize top-level declarations that immediately retry without an instance."""
    from ast_grep_py import SgRoot
    root = SgRoot(source, "javascript").root()
    if root.find(kind="ERROR") or root.find(pattern="eval($$$ARGS)") or root.find(kind="with_statement"):
        return
    declarations = {}
    uncertain = set()
    for node in root.find_all(any=[{"kind": kind} for kind in (
            "function_declaration", "assignment_expression", "augmented_assignment_expression",
            "variable_declarator", "update_expression")]):
        target = node.field("name") or node.field("left") or node.field("argument")
        if not target or target.kind() != "identifier":
            continue
        name = target.text()
        if node.kind() != "function_declaration" or name in declarations:
            uncertain.add(name)
        else:
            declarations[name] = node
    for name in declarations.keys() - uncertain:
        fn = declarations[name]
        parent = fn.parent()
        if parent.kind() == "export_statement":
            parent = parent.parent()
        if parent != root or fn.child(0).kind() != "function":
            continue
        body = fn.field("body")
        parts = body.named_children()
        if not parts or parts[0].kind() != "if_statement" or parts[0].field("alternative"):
            continue
        guard = parts[0]
        pattern = "if (!(this instanceof $CTOR)) return new $CTOR($$$ARGS);"
        matched = guard.find(pattern=pattern)
        if (matched != guard or matched.get_match("CTOR").text() != name
                or len(body.find_all(kind="return_statement")) != 1
                or any(p.kind() != "identifier" or p.text() == name for p in fn.field("parameters").named_children())):
            continue
        # A nested scope, rendering syntax or dynamic binding makes attribution uncertain.
        nested = ("function_declaration", "function_expression", "method_definition", "class", "class_declaration",
                  "arrow_function", "generator_function", "generator_function_declaration", "jsx_element",
                  "jsx_self_closing_element")
        if body.find(any=[{"kind": kind} for kind in nested]):
            continue
        start = guard.range().end.index
        for access in body.find_all(kind="this"):
            point = access.range().start
            if point.index >= start:
                yield point.line + 1, point.column + 1


def explain_constructors(source, suffix, findings):
    """Retain every rule, location and blocking decision. Change only the fixed guidance."""
    candidates = [i for i in findings if i["rule"] == "react(no-this-in-sfc)"]
    if (not candidates or suffix not in (".js", ".jsx", ".cjs", ".mjs")
            or os.environ.get("ANTI_SLOP_AST") != "1" or len(source) > MAX_MODULE or not source.isascii()):
        return
    # Match exact parser and linter coordinates only for unambiguous ASCII columns.
    source = source.replace("\r\n", "\n")
    if "\r" in source:
        return
    try:
        sites = set(_constructor_sites(source))
    except (ImportError, OSError, SyntaxError, ValueError, RecursionError, OverflowError):
        return
    for issue in candidates:
        if (issue["line"], issue["column"]) in sites:
            issue["problem"] = ("An instanceof guard returns a new instance of the same name. "
                                "The React warning may be a false positive.")
            issue["fix"] = ("Check whether callers use this function as a constructor. "
                            "A function component should read props from its argument.")
