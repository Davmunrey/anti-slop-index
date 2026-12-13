# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Suggest a nested array test for recursive copies through Object.entries.

https://tc39.es/ecma262/multipage/fundamental-objects.html#sec-object.entries
https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Operators/typeof
"""


def _parts(node):
    return [child for child in node.named_children() if child.kind() != "comment"]


def _match(node, pattern, **names):
    if not node:
        return False
    match = node.find(pattern=pattern)
    return match == node and all(match.get_match(key).kind() == "identifier"
                                 and match.get_match(key).text() == value for key, value in names.items())


def _typeof(stmt, name, hook=False):
    if (stmt.kind() != "if_statement" or not stmt.field("condition") or not stmt.field("consequence")
            or stmt.field("consequence").kind() != "statement_block"):
        return False
    value = "$V.toJSON" if hook else "$V"
    kind = "function" if hook else "object"
    return any(_match(stmt.field("condition"), f"(typeof {value} === {quote}{kind}{quote})", V=name)
               for quote in ("'", '"'))


def _writes(stmt, out, key, value, fn=None):
    if stmt.kind() != "expression_statement" or len(_parts(stmt)) != 1:
        return False
    expression = _parts(stmt)[0]
    names = dict(O=out, K=key, V=value)
    if not fn:
        return _match(expression, "$O[$K] = $V", **names)
    return any(_match(expression, "$O[$K] = $F(" + args + ")", F=fn, **names)
               for args in ("$V", "$V, $K"))


def _recursive(branch, out, key, value, fn):
    # A final continue keeps the plain assignment from undoing the recursive one.
    parts = _parts(branch)
    if len(parts) < 2 or parts[-1].kind() != "continue_statement" or _parts(parts[-1]):
        return False
    step = parts[-2]
    # Permit a serializer to try a toJSON hook and an optional tag first.
    # Do not follow unrelated predicates that might handle arrays separately.
    if _typeof(step, value, hook=True):
        if not step.field("alternative") or len(parts) > 3:
            return False
        fallback = _parts(step.field("alternative"))
        if len(fallback) != 1:
            return False
        step = fallback[0]
        if len(parts) == 3:
            tag = parts[0].find(pattern="const $TAG = $F($V)")
            if (tag != parts[0] or tag.get_match("TAG").kind() != "identifier"
                    or tag.get_match("V").text() != value):
                return False
            label = tag.get_match("TAG").text()
            if (label in (fn, out, key, value) or step.kind() != "if_statement" or not step.field("alternative")
                    or not _match(step.field("condition"), "($T && $P($V))", T=label, V=value)):
                return False
            selected = step.field("consequence")
            chosen = _parts(selected) if selected else []
            fallback = _parts(step.field("alternative"))
            if len(chosen) != 1 or not _writes(chosen[0], out, key, label) or len(fallback) != 1:
                return False
            step = fallback[0]
        body = _parts(step)
        return step.kind() == "statement_block" and len(body) == 1 and _writes(body[0], out, key, value, fn)
    if len(parts) != 2:
        return False
    return _writes(step, out, key, value, fn)


def _site(loop):
    block = loop.parent()
    fn = block.parent()
    if (not fn or fn.kind() != "function_declaration" or not fn.field("name") or not fn.field("parameters")
            or fn.range().end.index - fn.range().start.index > 4096):
        return
    bindings = [loop.get_match(k) for k in ("K", "V", "SRC")]
    if any(n.kind() != "identifier" for n in bindings):
        return
    key, value, source = (n.text() for n in bindings)
    params = _parts(fn.field("parameters"))
    if not params or (params[0].field("pattern") or params[0]).text() != source:
        return
    body = _parts(block)
    if len(body) == 4 and _typeof(body[0], source, hook=True) and not body[0].field("alternative"):
        body = body[1:]
    if len(body) != 3 or body[1] != loop:
        return
    decl = body[0].find(pattern="const $O = {}")
    if decl != body[0] or decl.get_match("O").kind() != "identifier":
        return
    out, name = decl.get_match("O").text(), fn.field("name").text()
    if len({key, value, source, out, name, "Object"}) != 6 or not _match(body[2], "return $O", O=out):
        return
    # Skip a shadowed function or an explicit array case, even if it is
    # handled in a different branch of this function.
    if (fn.find(kind="identifier", regex="^Array$") or fn.find(kind="array")
            or any(ref.text() == name for kind in ("identifier", "shorthand_property_identifier_pattern")
                   for ref in fn.field("parameters").find_all(kind=kind))):
        return
    steps = _parts(loop.field("body"))
    if len(steps) != 2 or not _writes(steps[1], out, key, value):
        return
    guard = steps[0]
    if _match(guard, "if ($V) { $$$ }", V=value):
        inner = _parts(guard.field("consequence"))
        if not inner or any(s.kind() != "expression_statement" or not s.find(kind="call_expression")
                            for s in inner[1:]):
            return
        guard = inner[0]
    if (_typeof(guard, value) and not guard.field("alternative")
            and _recursive(guard.field("consequence"), out, key, value, name)):
        return decl.get_match("O").range().start


def inspect(root, language):
    """Report a possible change in shape without assuming the input schema."""
    if language not in ("javascript", "typescript", "tsx"):
        return
    checked = False
    loops = root.find_all(pattern="for (const [$K, $V] of Object.entries($SRC)) { $$$ }")
    for loop in loops[:64]:
        site = _site(loop)
        if site is None:
            continue
        if not checked:
            if (root.find(kind="with_statement")
                    or root.find(kind="shorthand_property_identifier_pattern", regex="^Object$")):
                return
            for ref in root.find_all(kind="identifier", regex="^Object$"):
                if ref.parent().kind() != "member_expression" or ref.parent().parent().kind() != "call_expression":
                    return
            checked = True
        yield {"rule": "JS-COPY001", "name": "recursive-array-copy",
               "line": site.line + 1, "column": site.column + 1, "reference": None,
               "problem": "A nested array reaching this recursive copy becomes a plain object with numeric keys.",
               "fix": "Test a nested array and an empty one. To preserve them, start array copies with []."}
