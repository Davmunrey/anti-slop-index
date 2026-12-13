# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Suggest a host clock change test for one local zone offset calculation.

A locale string need not round-trip. The host offset can also vary by date.
https://tc39.es/ecma262/multipage/numbers-and-dates.html#sec-date.parse
https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Date/getTimezoneOffset
"""


def _parts(node):
    return [child for child in node.named_children() if child.kind() != "comment"]


def _binding(statement):
    if (statement and statement.kind() == "lexical_declaration"
            and statement.field("kind").kind() == "const"):
        parts = _parts(statement)
        if len(parts) == 1 and parts[0].field("name").kind() == "identifier":
            return parts[0].field("name").text(), parts[0].field("value")
    return None, None


def _builtins(root, language):
    # Reject possible shadows, including parameters, destructuring and imports.
    kinds = ["identifier", "shorthand_property_identifier_pattern"]
    if language != "javascript":
        kinds.append("type_identifier")
    for node in root.find_all(any=[{"kind": kind} for kind in kinds]):
        if "\\" in node.text():
            return False
        if node.text() in ("Date", "Math"):
            parent = node.parent()
            if parent.kind() == "new_expression" and parent.field("constructor") == node:
                continue
            if (parent.kind() != "member_expression" or parent.parent().kind() != "call_expression"
                    or parent.parent().field("function") != parent):
                return False
    return not (root.find(kind="with_statement")
                or root.find(kind="property_identifier", regex="^(Date|Math)$"))


def _scaled(node):
    """Peel only unit conversions and rounding. Stop at calls or control flow."""
    for _ in range(10):
        if node.kind() == "parenthesized_expression":
            node, = _parts(node)
        elif node.kind() == "unary_expression" and node.field("operator").kind() == "-":
            node = node.field("argument")
        elif (node.kind() == "binary_expression" and node.field("operator").kind() in ("*", "/")
              and node.field("right").text() in ("15", "30", "60", "1000", "60000")):
            node = node.field("left")
        elif node.kind() == "call_expression" and node.field("function").text() == "Math.round":
            node, = _parts(node.field("arguments"))
        else:
            break
    return node


def _offset(statement):
    # Require four adjacent statements so no write, alias or callback can
    # intervene between formatting, parsing and applying the host offset.
    label, display = _binding(statement)
    receiver, origin = _binding(statement.prev())
    delta, elapsed = _binding(statement.next())
    if not (origin and display and elapsed and len({label, receiver, delta}) == 3):
        return
    final = statement.next().next()
    if not final or final.range().end.index - statement.prev().range().start.index > 4096:
        return
    if not ((origin.kind() == "new_expression" and origin.field("constructor").text() == "Date")
            or origin.text() == "this.toDate()"):
        return
    if (display.kind() != "call_expression" or any(c.kind() in ("?.", "optional_chain") for c in display.children())
            or display.field("function").text() != receiver + ".toLocaleString"):
        return
    locale, options = _parts(display.field("arguments"))
    zone, = _parts(options)
    if (locale.kind() != "string" or options.kind() != "object" or zone.kind() != "pair"
            or zone.field("key").text() != "timeZone" or zone.field("value").kind() not in ("identifier", "string")):
        return
    difference = _scaled(elapsed)
    if (difference.kind() != "binary_expression" or difference.field("operator").kind() != "-"
            or difference.field("left").text() != receiver):
        return
    parsed = difference.field("right")
    if (parsed.kind() != "new_expression" or parsed.field("constructor").text() != "Date"
            or not parsed.field("arguments") or [arg.text() for arg in _parts(parsed.field("arguments"))] != [label]):
        return
    if final.kind() == "return_statement":
        result, = _parts(final)
    else:
        _, result = _binding(final)
    if (result and result.kind() == "binary_expression" and result.field("operator").kind() == "-"
            and result.field("right").text() == delta
            and _scaled(result.field("left")).text() == receiver + ".getTimezoneOffset()"):
        return parsed


def inspect(root, language):
    if not root.find(kind="property_identifier", regex="^getTimezoneOffset$") or not _builtins(root, language):
        return
    for prop in root.find_all(kind="property_identifier", regex="^toLocaleString$"):
        # Property, member, call, declarator, statement.
        parent = prop.parent()
        if parent.kind() != "member_expression" or parent.parent().kind() != "call_expression":
            continue
        declaration = parent.parent().parent()
        if declaration.kind() != "variable_declarator":
            continue
        try:
            site = _offset(declaration.parent())
        except ValueError:  # Wrong arity or an unsupported expression.
            continue
        if site:
            start = site.range().start
            yield {"rule": "JS-DATE001", "name": "local-offset-roundtrip",
                   "line": start.line + 1, "column": start.column + 1, "reference": None,
                   "problem": "Reparsing a display time can mix the host offset with the requested zone.",
                   "fix": "Test a fixed-offset zone across a host daylight saving change. Repeat on a UTC host."}
