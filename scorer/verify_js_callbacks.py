# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Trace repeated callback invocations across bounded JS control paths."""

_FUNCTIONS = {"function_declaration", "function_expression", "arrow_function", "method_definition"}
_SKIP = {"comment", "empty_statement"}
_STRAIGHT = _SKIP | {"lexical_declaration", "variable_declaration"}
_BINDINGS = [{"kind": "identifier"}, {"kind": "shorthand_property_identifier_pattern"}]


def _parts(node):
    return [child for child in node.named_children() if child.kind() not in _SKIP]


def _call(node):
    if not node:
        return
    for _ in range(8):
        if node.kind() not in ("expression_statement", "return_statement", "parenthesized_expression",
                               "await_expression"):
            break
        parts = _parts(node)
        if len(parts) != 1:
            return
        node = parts[0]
    if node.kind() == "call_expression":
        target = node.field("function")
        args = node.field("arguments")
        if target and args and args.kind() == "arguments":
            return target, _parts(args)


def _direct_call(node):
    call = _call(node)
    if call and call[0].kind() == "identifier":
        return call


def _guarded_call(node):
    if node.kind() == "else_clause":
        children = _parts(node)
        if not children:
            return
        node = children[0]
    if node.kind() == "statement_block":
        parts = _parts(node)
        if not parts or any(item.kind() not in _STRAIGHT | {"expression_statement"} for item in parts[:-1]):
            return
        node = parts[-1]
    if node.kind() == "expression_statement":
        return _direct_call(node)


def _next(stmt):
    # Do not follow another branch, loop, handler or unknown transfer of control.
    for _ in range(8):
        stmt = stmt.next()
        if not stmt or stmt.kind() not in _STRAIGHT:
            return stmt


def _owns(fn, name):
    single = fn.field("parameter")
    if single:
        return single.text() == name
    params = fn.field("parameters")
    if not params or params.range().end.index - params.range().start.index > 1024:
        return False
    for param in _parts(params):
        # TypeScript wraps the binding even without an annotation.
        binding = param.field("pattern") or param.field("left") or param
        if binding.kind() == "identifier" and binding.text() == name:
            return True


def _completion_scope(body, name):
    # Reject assignments, shadowing and escapes. One exception is a direct
    # rejection handler paired with an inline fulfillment handler in then.
    scope = body
    for ref in body.find_all(any=_BINDINGS):
        if ref.text() != name:
            continue
        parent = ref.parent()
        if parent.kind() == "call_expression" and parent.field("function") == ref:
            continue
        if scope != body or parent.kind() != "arguments":
            return
        call = _call(parent.parent())
        if (_method(call) != "then" or len(call[1]) != 2 or call[1][1] != ref
                or call[1][0].kind() not in ("arrow_function", "function_expression")):
            return
        scope = call[1][0].field("body")
    return scope


def _stable(early, later, cache):
    # Both calls must be in the same allowed scope, even on a cache hit.
    name = early[0].text()
    owner = early[0]
    for _ in range(24):
        owner = owner.parent()
        if not owner or owner.kind() == "with_statement":
            return False
        if owner.kind() in _FUNCTIONS and _owns(owner, name):
            body = owner.field("body")
            if not body or body.range().end.index - body.range().start.index > 16384:
                return False
            key = body, name
            if key not in cache:
                cache[key] = _completion_scope(body, name)
            scope = cache[key]
            if scope is None or (scope != body and not _opposite_results(early, later)):
                return False
            bounds = scope.range()
            return all(bounds.start.index <= call[0].range().start.index < bounds.end.index
                       for call in (early, later))
    return False


def _completions(name, early, later):
    # A visitor, emitter or progress callback may legitimately run many times.
    # Prefer the error-first convention over guessing from arbitrary arguments.
    named = name.lower() in {"callback", "cb", "next", "done", "finish", "complete"}
    if not early:
        return named
    error = early[0]
    ctor = error.field("constructor")
    strong = (error.kind() == "new_expression" and ctor and ctor.text().endswith("Error")
              or error.kind() == "identifier" and error.text().lower() in {"err", "error"})
    if later and later[0].kind() in ("null", "undefined"):
        return named or strong
    return named and (strong or not later or error.kind() == "null")


def _branches(stmt):
    if stmt.kind() == "try_statement":
        handler = stmt.field("handler")
        if handler and not stmt.field("finalizer"):
            yield _guarded_call(handler.field("body"))
    elif stmt.kind() == "if_statement":
        for field in ("consequence", "alternative"):
            arm = stmt.field(field)
            if arm:
                yield _guarded_call(arm)
    else:
        parts = _parts(stmt)
        if len(parts) == 1 and parts[0].kind() == "binary_expression":
            op = parts[0].field("operator")
            left, right = parts[0].field("left"), parts[0].field("right")
            if op and op.kind() in ("&&", "||") and left and right and left.find(kind="identifier"):
                yield _direct_call(right)


def _method(call):
    if call and call[0].kind() == "member_expression":
        return call[0].field("property").text()


def _inline(fn):
    """Match a terminal completion inside an inline handler, not a nested branch."""
    if fn.kind() not in ("arrow_function", "function_expression"):
        return
    body = fn.field("body")
    if body.kind() != "statement_block":
        return _direct_call(body)
    parts = _parts(body)
    if not parts or len(parts) > 5:
        return
    for part in parts[:-1]:
        if part.kind() != "if_statement" or part.field("alternative"):
            return
        if part.field("consequence").kind() != "expression_statement":
            return
    return _direct_call(parts[-1])


def _opposite_results(early, later):
    # Repeated progress notifications can be intentional. Require a clear
    # error-first pair with one success and one constructed error.
    if not early or not early[1] or not later[1]:
        return False
    success, error = early[1][0], later[1][0]
    if error.kind() == "null":
        success, error = error, success
    ctor = error.field("constructor")
    return (success.kind() == "null" and error.kind() == "new_expression"
            and ctor and ctor.kind() == "identifier" and ctor.text().endswith("Error"))


def _tests_item(binding, condition):
    # A direct truth test or comparison must read the loop variable.
    parts = _parts(condition)
    if binding.kind() != "identifier" or len(parts) != 1:
        return False
    item = parts[0]
    if item.kind() == "binary_expression":
        if item.field("operator").kind() not in ("==", "===", "!=", "!==", "<", ">", "<=", ">="):
            return False
        item = item.field("left")
    elif item.kind() == "unary_expression" and item.field("operator").kind() == "!":
        item = item.field("argument")
    if item.kind() == "member_expression":
        item = item.field("object")
    return item.kind() == "identifier" and item.text() == binding.text()


def _iteration(stmt, later):
    # A break escapes the loop but not the enclosing function. A return
    # inside forEach likewise exits only the visitor.
    if stmt.kind() == "expression_statement":
        call = _call(stmt)
        if _method(call) != "forEach" or not call[1] or call[1][0].kind() not in _FUNCTIONS:
            return
        body = call[1][0].field("body")
    else:
        body = stmt.field("body")
    if body.kind() != "statement_block":
        return
    items = _parts(body)
    if not items or items[0].kind() != "if_statement":
        return
    branch = items[0].field("consequence")
    parts = _parts(branch) if branch.kind() == "statement_block" else [branch]
    if stmt.kind() == "expression_statement":
        if len(parts) == 1 and parts[0].kind() in ("return_statement", "expression_statement"):
            yield _direct_call(parts[0]), later, "iteration"
    elif (len(parts) == 2 and parts[0].kind() == "expression_statement"
          and parts[1].kind() == "break_statement" and not _parts(parts[1])):
        yield _direct_call(parts[0]), later, "iteration"
    elif (stmt.kind() == "for_in_statement" and stmt.field("operator").kind() == "of"
          and len(items) == 1 and not items[0].field("alternative")
          and len(parts) == 1 and parts[0].kind() == "expression_statement"):
        early = _direct_call(parts[0])
        if (_opposite_results(early, later)
                and _tests_item(stmt.field("left"), items[0].field("condition"))):
            yield early, later, "loop"


def _handlers(first, second):
    if not (first and second and first[1] and second[1]):
        return
    if first[0].kind() == "identifier" and first[0].text() == "setTimeout":
        yield _inline(first[1][0]), _inline(second[1][-1]), "timer"
    elif _method(first) == _method(second) == "once" and len(first[1]) == len(second[1]) == 2:
        obj, other = first[0].field("object"), second[0].field("object")
        if obj.kind() == other.kind() == "identifier" and obj.text() == other.text():
            events = {call[1][0].text()[1:-1] for call in (first, second) if call[1][0].kind() == "string"}
            if len(events) == 2 and "error" in events:
                yield _inline(first[1][1]), _inline(second[1][1]), "listeners"


def _overlap(first, second):
    # A type test and a falsy test can both accept "", 0, or false.
    one, two = first.field("condition"), second.field("condition")
    for a, b in ((one, two), (two, one)):
        typed, falsy = _parts(a), _parts(b)
        if not (typed and falsy and typed[0].kind() == "binary_expression"
                and falsy[0].kind() == "unary_expression" and falsy[0].field("operator").kind() == "!"):
            continue
        left, right = typed[0].field("left"), typed[0].field("right")
        if (typed[0].field("operator").kind() in ("==", "===") and left.kind() == "unary_expression"
                and left.field("operator").kind() == "typeof" and left.field("argument").kind() == "identifier"
                and left.field("argument").text() == falsy[0].field("argument").text()
                and right.kind() == "string" and right.text()[1:-1] in ("string", "number", "boolean", "bigint")):
            return True
    return False


def _pairs(stmt):
    following = _next(stmt)
    kind = stmt.kind()
    if kind in ("switch_case", "switch_default"):
        parts = stmt.field_children("body")
        if (parts and parts[-1].kind() == "expression_statement" and following
                and following.kind() in ("switch_case", "switch_default")):
            yield _direct_call(parts[-1]), _direct_call(following.field("body")), "switch"
        return
    if stmt.parent().kind() != "statement_block":
        return
    if kind == "if_statement":
        condition = stmt.field("condition")
        if not condition or not condition.find(any=[{"kind": "identifier"}, {"kind": "this"}]):
            return
    if kind in ("expression_statement", "return_statement"):
        call = _call(stmt)
        if _method(call) == "then" and len(call[1]) == 1:
            inner = _call(call[0].field("object"))
            if _method(inner) == "catch" and len(inner[1]) == 1:
                yield _inline(inner[1][0]), _inline(call[1][0]), "promise"
        if kind == "return_statement":
            return
        yield from _handlers(call, _call(following))
    later = _direct_call(following)
    if kind in ("for_in_statement", "for_statement", "while_statement", "expression_statement") and later:
        yield from _iteration(stmt, later)
    if kind in ("if_statement", "try_statement", "expression_statement"):
        if later:
            for early in _branches(stmt):
                yield early, later, "branch"
        if kind == "if_statement" and following:
            if following.kind() == "if_statement":
                left = _guarded_call(following.field("consequence"))
                alt = following.field("alternative")
                right = _guarded_call(alt) if alt else None
                if left and right and left[0].text() == right[0].text():
                    yield _guarded_call(stmt.field("consequence")), left, "branch"
                elif left and _overlap(stmt, following):
                    yield _guarded_call(stmt.field("consequence")), left, "overlap"
            call = _call(following)
            if call and call[1]:
                yield _guarded_call(stmt.field("consequence")), _inline(call[1][-1]), "continuation"


_FIX = {
    "branch": "Test this branch. If the callback should run once, return here or use an else branch.",
    "loop": "Test a matching item. Return after completing it or the callback after the loop can run too.",
    "iteration": "Test an early exit. A break or a return inside a visitor can still reach the final callback.",
    "promise": "Test rejection. Returning normally from catch also runs the next fulfillment handler.",
    "continuation": "Test the early result. Return before scheduling another completion handler.",
    "switch": "Test this case. Return after completing it or break before the next case.",
    "overlap": "Test a falsy value of the checked type. Both conditions can succeed.",
    "timer": "Test a late result. Cancel the timer and share one completion guard with the handler.",
    "listeners": "Test both events. A separate once listener for each event can still complete twice.",
}


def inspect(root, language):
    """Suggest testing both paths without including callback names or values."""
    if language not in ("javascript", "typescript", "tsx"):
        return
    cache = {}
    kinds = ("if_statement", "expression_statement", "try_statement", "return_statement",
             "switch_case", "switch_default", "for_in_statement", "for_statement", "while_statement")
    for stmt in root.find_all(any=[{"kind": k} for k in kinds]):
        for early, later, path in _pairs(stmt):
            if (early and later and early[0].text() == later[0].text()
                    and _completions(early[0].text(), early[1], later[1]) and _stable(early, later, cache)):
                loc = early[0].range().start
                end = later[0].range().start.line + 1
                yield {"rule": "JS-CALLBACK001", "name": "callback-fallthrough",
                       "line": loc.line + 1, "column": loc.column + 1, "reference": None,
                       "problem": f"This callback can run twice. Check the other invocation on line {end}.",
                       "fix": _FIX[path]}
                break
