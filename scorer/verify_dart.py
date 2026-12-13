# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Suggest a null-result test when a Dart assertion can preempt a fallback.

See https://dart.dev/language/operators and https://github.com/flutter/flutter/pull/195715.
Only follow adjacent final locals. An external call's return contract is unknown.
"""
import re

_CALL = re.compile(r"(?:[a-z_$][\w$]*!?\.){0,3}[a-z_$][\w$]*")
_DIRECT = re.compile(r"(?:[a-zA-Z_$][\w$]*\.){0,3}[a-zA-Z_$][\w$]*")


def _local(node, name):
    """Match one explicitly nullable final local immediately before this statement."""
    previous = node.prev()
    while previous and previous.kind() == "comment":
        previous = previous.prev()
    if not previous or previous.kind() != "local_variable_declaration":
        return None, None
    decl = previous.child(0)
    parts = decl.children()
    if (len(parts) != 5 or parts[0].kind() != "final" or parts[1].kind() != "type"
            or not parts[1].text().endswith("?") or parts[2].text() != name):
        return None, None
    return previous, decl.field("value")


def _scope(node):
    for _ in range(16):
        node = node.parent()
        if not node or node.kind() == "local_function_declaration":
            return
        if node.kind() in ("source_file", "class_body"):
            return node


def _nullable_future(result):
    # Future<List<T?>> has nullable elements but a non-nullable result.
    parts = result.children()
    if len(parts) != 2 or parts[0].text() != "Future" or parts[1].kind() != "type_arguments":
        return False
    args = parts[1].named_children()
    return len(args) == 1 and args[0].kind() == "type" and args[0].text().endswith("?")


def _signatures(root):
    excluded, seen, awaited = set(), set(), {}
    for signature in root.find_all(kind="function_signature"):
        identifier = signature.field("name")
        if not identifier:
            continue
        name = identifier.text()
        result = signature.field("return_type")
        if not result or not result.text().endswith("?"):
            excluded.add(name)
        if name in seen:
            awaited.pop(name, None)
        elif result and _nullable_future(result):
            scope = _scope(signature)
            if scope:
                awaited[name] = scope
        seen.add(name)
    if awaited:
        # Keep only unambiguous calls. A local or parameter can hide the declaration.
        for ref in root.find_all(any=[{"kind": "identifier"}, {"kind": "type_identifier", "regex": "^Future$"}]):
            name = ref.text()
            parent = ref.parent()
            if name == "Future" and (parent.kind() == "type_alias" or parent.field("name") == ref):
                return excluded, {}
            if name in awaited and parent.kind() not in ("function_signature", "call_expression"):
                awaited.pop(name)
    return excluded, awaited


def _accepts_null(branch, name, excluded, awaited):
    """If the call yields null, the left test must be true before any other guard."""
    condition = branch.field("condition")
    if not condition or any(child.kind() == "case" for child in branch.children()):
        return False  # A pattern such as "case false" can reverse the test.
    if condition.kind() == "logical_or_expression":
        condition = condition.child(0)
    if (condition.kind() != "equality_expression" or condition.child(0).kind() != "identifier"
            or condition.child(1).text() != "==" or condition.child(2).kind() != "null_literal"):
        return False
    checked = condition.child(0).text()
    local, value = _local(branch, checked)
    if checked != name:
        if (not value or value.kind() != "null_aware_member_expression"
                or not value.field("object") or value.field("object").text() != name):
            return False
        _, value = _local(local, name)
    if not value:
        return False
    waits = value.kind() == "unary_expression" and value.child(0).kind() == "await_expression"
    if waits:
        value = value.child(0).child(1)
    if not value or value.kind() != "call_expression" or not value.field("function"):
        return False
    callee = value.field("function").text()
    if waits and callee in awaited:
        return awaited[callee] == _scope(value)
    return _CALL.fullmatch(callee) and callee.split(".")[-1] not in excluded


def _branch(node):
    """Accept only a direct return or first arguments of ordinary, eager calls."""
    for _ in range(3):
        parent = node.parent()
        if parent.kind() in ("return_statement", "expression_statement"):
            block = parent.parent()
            if block.kind() == "block" and block.child(1) == parent:
                branch = block.parent()
                if branch.kind() == "if_statement" and branch.field("consequence") == block:
                    return branch
            return
        if parent.kind() == "named_argument":
            node, parent = parent, parent.parent()
        if parent.kind() != "arguments" or parent.child(1) != node:
            return
        node = parent.parent()
        if (node.kind() != "call_expression" or not node.field("function")
                or not _DIRECT.fullmatch(node.field("function").text())):
            return


def inspect(root):
    # Declaring a local as nullable can widen a non-nullable return type.
    # Avoid calls with a same-file signature unless it explicitly permits null.
    excluded, awaited = _signatures(root)
    for fallback in root.find_all(kind="if_null_expression"):
        member = fallback.child(0)
        if member.kind() != "member_expression" or fallback.child(2).kind() != "string_literal":
            continue
        receiver = member.field("object")
        if (not receiver or receiver.kind() != "null_assertion_expression"
                or not receiver.field("value") or receiver.field("value").kind() != "identifier"):
            continue
        branch = _branch(fallback)
        if branch and _accepts_null(branch, receiver.field("value").text(), excluded, awaited):
            point = receiver.range().start
            yield {"rule": "DART001", "name": "nullable-call-fallback", "reference": None,
                   "line": point.line + 1, "column": point.column + 1,
                   "problem": "If the call returns null, the non-null assertion in this branch can throw "
                              "before the fallback runs.",
                   "fix": "Test a missing result and a populated one. If null should select the fallback, "
                          "use null-aware property access."}
