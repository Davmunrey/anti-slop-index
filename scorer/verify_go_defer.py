# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Suggest a failure test when deferred cleanup writes only a local error.

Go sets result parameters before running deferred functions. A closure can
change a named result but assigning a local cannot replace an unnamed result.
https://go.dev/ref/spec#Defer_statements
https://go.dev/blog/defer-panic-and-recover
"""


def _parts(node):
    return [child for child in node.named_children() if child.kind() != "comment"]


def _only(node):
    child, = _parts(node)
    return child


def _statements(block):
    return _parts(_only(block))


def _local(statement, name):
    """Require a local declaration at function scope before registering the defer."""
    if statement.kind() == "short_var_declaration":
        left = _parts(statement.field("left"))
        return (left[-1].text() == name and _only(statement.field("right")).kind() == "call_expression")
    if statement.kind() == "var_declaration":
        spec = _only(statement)
        return (spec.kind() == "var_spec" and len(_parts(spec)) == 2 and spec.field("name").text() == name
                and spec.field("type") and spec.field("type").text() == "error")
    return False


def _write(stmt, name):
    """Allow a direct assignment or one on the success side of a nil check."""
    guarded = stmt.kind() == "if_statement"
    if guarded:
        test = stmt.field("condition")
        if (stmt.field("initializer") or test.kind() != "binary_expression"
                or test.field("left").text() != name or test.field("right").kind() != "nil"):
            return
        branch = {"==": "consequence", "!=": "alternative"}.get(test.field("operator").kind())
        block = branch and stmt.field(branch)
        if not block or block.kind() != "block":
            return
        stmt, = _statements(block)
    if (stmt.kind() == "assignment_statement" and stmt.field("operator").kind() == "="
            and _only(stmt.field("left")).text() == name and _only(stmt.field("right")).kind() == "call_expression"):
        return stmt, guarded


def _evidence(fn):
    body = fn.field("body")
    statements = _statements(body)
    returned, = body.find_all(kind="return_statement")
    deferred, = body.find_all(kind="defer_statement")
    closure, = body.find_all(kind="func_literal")
    if returned != statements[-1] or deferred not in statements:
        return
    value = _only(_only(returned))
    call = _only(deferred)
    if (value.kind() != "identifier" or call.kind() != "call_expression" or call.field("function") != closure
            or closure.field("result") or _parts(closure.field("parameters")) or _parts(call.field("arguments"))):
        return
    name = value.text()
    if name == "_" or not any(_local(stmt, name) for stmt in statements[:statements.index(deferred)]):
        return
    # Account for the declaration, final return, assignment and optional guard.
    # An additional use may log the failure, take its address or shadow the local.
    uses = sum(item.text() == name for item in fn.find_all(kind="identifier"))
    for stmt in _statements(closure.field("body")):
        write = _write(stmt, name)
        if write and uses == 3 + write[1]:
            return returned.range().start.line + 1, write[0].range().start.line + 1


def inspect(root):
    """Use only the optional Go tree. Leave multi-result functions and aliases alone."""
    if not root.find(kind="defer_statement") or root.find(kind="identifier", regex="^(nil|error)$"):
        return
    for declaration in root.find_all(any=[{"kind": k} for k in ("type_spec", "type_alias", "type_parameter_declaration")]):
        if any(name.text() == "error" for name in declaration.field_children("name")):
            return
    for fn in root.named_children():
        if fn.kind() not in ("function_declaration", "method_declaration"):
            continue
        result = fn.field("result")
        if (not result or result.kind() != "type_identifier" or result.text() != "error"
                or not fn.field("body") or fn.range().end.index - fn.range().start.index > 8192):
            continue
        try:
            evidence = _evidence(fn)
        except ValueError:  # Wrong arity, multiple returns or an ambiguous closure.
            continue
        if evidence:
            returned, assigned = evidence
            start = result.range().start
            yield {"rule": "GO-DEFER001", "name": "deferred-local-error", "reference": None,
                   "line": start.line + 1, "column": start.column + 1,
                   "problem": f"The return on line {returned} copies the error before the deferred assignment "
                              f"on line {assigned}. A later failure cannot replace this unnamed result.",
                   "fix": "Test a successful operation followed by a cleanup failure. If the caller needs that error, "
                          "return it directly or update a named error result."}
