# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Suggest tests when a synchronous array operation receives an async callback."""

_PREDICATES = {"filter", "some", "every", "find", "findLast", "findIndex", "findLastIndex"}
_SORT = {"sort", "toSorted"}
_REDUCE = {"reduce", "reduceRight"}
_METHODS = _PREDICATES | _SORT | _REDUCE | {"forEach", "map", "flatMap"}
_ARRAY_RESULTS = {"concat", "filter", "flat", "flatMap", "map", "slice", "sort", "toSorted", "toReversed"}
_FACTORIES = {"Array": {"from", "of"}, "Object": {"keys", "entries", "values"}}
_FUNCTIONS = {"arrow_function", "function_expression", "function_declaration"}
_ARRAY_MEMBERS = _METHODS | _ARRAY_RESULTS | {
    "at", "copyWithin", "entries", "fill", "includes", "indexOf", "join", "keys", "lastIndexOf", "length",
    "pop", "push", "reverse", "shift", "splice", "toLocaleString", "toSpliced", "toString", "unshift",
    "values", "with",
}


def _first(node):
    return next((c for c in node.named_children() if c.kind() != "comment"), None)


def _method(call):
    target = call.field("function")
    if target and target.kind() == "member_expression":
        prop = target.field("property")
        if prop and prop.kind() == "property_identifier":
            return target.field("object"), prop
    return None, None


def _bindings(root, language):
    """Require one unambiguous definition. Reject shadows and direct assignments."""
    result, custom = {}, set()
    kinds = ("identifier", "shorthand_property_identifier_pattern")
    if language != "javascript":
        kinds += ("type_identifier",)
    for node in root.find_all(any=[{"kind": k} for k in kinds]):
        name, parent = node.text(), node.parent()
        kind = parent.kind()
        if "\\" in name:
            return None  # An escaped spelling can alias a different literal name.
        if node.kind() == "type_identifier" and (kind == "generic_type" or parent.field("name") != node):
            continue
        if kind in ("member_expression", "subscript_expression"):
            outer = parent.parent()
            if kind == "member_expression" and parent.field("property").text() not in _ARRAY_MEMBERS:
                custom.add(name)
            if outer.kind() != "assignment_expression" or outer.field("left") != parent:
                continue
        if kind in ("spread_element", "return_statement", "binary_expression", "unary_expression", "new_expression"):
            continue
        if kind == "call_expression" and parent.field("function") == node:
            continue
        if kind == "arguments":
            _, method = _method(parent.parent())
            if not method or method.text() not in ("assign", "defineProperty", "defineProperties"):
                continue
        if kind == "variable_declarator" and parent.field("value") == node:
            continue
        binding = None
        if name not in result:
            if kind == "variable_declarator" and parent.field("name") == node:
                declaration = parent.parent()
                if declaration.field("kind") and declaration.field("kind").kind() == "const":
                    binding = declaration.parent(), parent
            elif kind in ("required_parameter", "optional_parameter") and parent.field("pattern") == node:
                binding = parent.parent().parent(), parent
            elif kind in ("function_declaration", "type_alias_declaration") and parent.field("name") == node:
                binding = parent.parent(), parent
            elif kind == "formal_parameters" and node.kind() == "identifier":
                binding = parent.parent(), node
            elif kind == "arrow_function" and parent.field("parameter") == node:
                binding = parent, node
        result[name] = binding
    for name in custom:
        binding = result.get(name)
        if binding and binding[1].kind() == "identifier":
            result[name] = None
    return result


def _declared_type(annotation, bindings):
    while annotation and annotation.kind() in ("type_annotation", "readonly_type", "parenthesized_type"):
        annotation = _first(annotation)
    if not annotation:
        return
    if annotation.kind() == "type_identifier" and bindings.get(annotation.text()):
        scope, definition = bindings[annotation.text()]
        if definition.kind() != "type_alias_declaration" or scope.kind() not in ("program", "export_statement"):
            return
        annotation = definition.field("value")
    if annotation.kind() in ("array_type", "tuple_type"):
        return "array"
    if annotation.kind() == "generic_type":
        name = annotation.field("name").text()
        if name in ("Array", "ReadonlyArray") and name not in bindings:
            return "array"
    if annotation.kind() == "function_type" and "Promise" not in bindings:
        result = annotation.field("return_type")
        if result and result.kind() == "generic_type" and result.field("name").text() == "Promise":
            return "async"


def _promise_factory(call, bindings):
    if call and call.kind() == "call_expression" and "Promise" not in bindings:
        obj, prop = _method(call)
        if prop and obj.kind() == "identifier" and obj.text() == "Promise":
            return prop.text()


def _returns_async(fn, bindings, depth):
    """Recognize transparent forwarding, including calls to local async helpers."""
    if any(c.kind() == "async" for c in fn.children()):
        return True
    body = fn.field("body")
    if body and body.kind() == "statement_block":
        if body.range().end.index - body.range().start.index > 1024:
            return False
        parts = [n for n in body.named_children() if n.kind() != "comment"]
        if len(parts) != 1 or parts[0].kind() != "return_statement":
            return False
        body = _first(parts[0])
    if body and body.kind() == "call_expression":
        if _promise_factory(body, bindings) in ("resolve", "reject", "all", "allSettled", "any", "race"):
            return True
        target = body.field("function")
        return target and target.kind() == "identifier" and _category(target, bindings, depth + 1) == "async"
    return False


def _category(node, bindings, depth=0):
    """Follow a short chain of immutable aliases and known array producers."""
    if not node or depth > 8:
        return None
    kind = node.kind()
    if kind == "array":
        return "array"
    if kind in _FUNCTIONS and _returns_async(node, bindings, depth):
        return "async"
    if kind == "await_expression" and _promise_factory(_first(node), bindings) in ("all", "allSettled"):
        return "array"
    if kind in ("parenthesized_expression", "non_null_expression", "as_expression"):
        return _category(_first(node), bindings, depth + 1)
    if kind == "identifier" and bindings.get(node.text()):
        scope, definition = bindings[node.text()]
        if scope.kind() == "export_statement":
            scope = scope.parent()
        span = scope.range()
        if not span.start.index <= node.range().start.index < span.end.index:
            return None
        if definition.kind() == "function_declaration":
            return _category(definition, bindings, depth + 1)
        if definition.kind() == "identifier" and any(c.kind() == "async" for c in scope.children()):
            # JavaScript parameters carry no type. Keep this weaker evidence
            # separate and qualify the advice at the call site.
            return "parameter"
        if definition.range().end.index <= node.range().start.index:
            declared = _declared_type(definition.field("type"), bindings)
            if declared:
                return declared
            if definition.kind() == "variable_declarator":
                return _category(definition.field("value"), bindings, depth + 1)
    if kind == "new_expression" and "Array" not in bindings:
        constructor = node.field("constructor")
        if constructor and constructor.kind() == "identifier" and constructor.text() == "Array":
            return "array"
    if kind == "call_expression":
        obj, prop = _method(node)
        if prop:
            if (obj.kind() == "identifier" and obj.text() not in bindings
                    and prop.text() in _FACTORIES.get(obj.text(), ())):
                return "array"
            if prop.text() in _ARRAY_RESULTS:
                receiver = _category(obj, bindings, depth + 1)
                if receiver in ("array", "parameter"):
                    return receiver


def _ordering(parent):
    """Distinguish a likely completion boundary from intentionally detached work."""
    if parent.kind() == "await_expression":
        return True
    if parent.kind() == "expression_statement":
        following = parent.next()
        if following and following.kind() == "return_statement":
            return True
        if following and following.kind() == "expression_statement":
            expr = _first(following)
            return expr and expr.kind() == "await_expression"
    return False


def _consumes_values(parent, bindings):
    """Distinguish synchronous value use from saving tasks for Promise.all."""
    if parent.kind() != "variable_declarator":
        return False
    name = parent.field("name")
    following = parent.parent().next()
    if (name.kind() != "identifier" or not following or following.kind() != "return_statement"
            or following.range().end.index - following.range().start.index > 1024):
        return False
    for use in following.find_all(kind="identifier"):
        if use.text() != name.text():
            continue
        target = use.parent()
        if target.kind() == "arguments":
            constructor = target.parent().field("constructor")
            return constructor and constructor.text() == "Set" and "Set" not in bindings
        if target.kind() == "member_expression" and target.field("object") == use:
            return target.field("property").text() in ("join", "flat")
    return False


def _uses_pending(callback):
    """Require direct arithmetic on the accumulator, with no preceding uses."""
    params, body = callback.field("parameters"), callback.field("body")
    if not params or not body or body.range().end.index - body.range().start.index > 4096:
        return False
    first = _first(params)
    if first and first.kind() == "required_parameter":
        first = first.field("pattern")
    if not first or first.kind() != "identifier":
        return False
    refs = [n for n in body.find_all(kind="identifier") if n.text() == first.text()]
    if len(refs) != 1:
        return False
    expr = refs[0].parent()
    if expr.kind() != "binary_expression" or expr.field("operator").text() not in ("+", "-", "*", "/", "%"):
        return False
    # Stay in the callback. A nested function can rebind the same name.
    while expr != body and expr.kind() in ("binary_expression", "parenthesized_expression", "return_statement"):
        expr = expr.parent()
    return expr == body


def inspect(root, language):
    """Distinguish known arrays from possible array arguments in async functions."""
    if language not in ("javascript", "typescript", "tsx"):
        return
    source = root.text()
    if "async" not in source and "Promise" not in source:
        return
    bindings = _bindings(root, language)
    if bindings is None:
        return
    for call in root.find_all(kind="call_expression"):
        obj, prop = _method(call)
        if not prop or prop.text() not in _METHODS:
            continue
        args = call.field("arguments")
        if not args or args.kind() != "arguments":
            continue
        callback = _first(args)
        if _category(callback, bindings) != "async":
            continue
        receiver = _category(obj, bindings)
        parent = call.parent()
        while parent.kind() == "parenthesized_expression":
            parent = parent.parent()
        direct = parent.kind() in ("return_statement", "arrow_function", "variable_declarator")
        # A custom method can legitimately return a promise. Avoid assuming
        # native array behavior for an awaited call on an untyped parameter.
        method = prop.text()
        discarded = method in ("map", "flatMap", "forEach") and parent.kind() == "expression_statement"
        if receiver != "array":
            if receiver != "parameter" or language != "javascript" or not (direct or discarded):
                continue
            if method not in _REDUCE and sum(c.kind() != "comment" for c in args.named_children()) > 1:
                continue
        if method in _PREDICATES:
            problem = "An array predicate treats the returned promise as true even when it resolves to false."
            fix = "Test a callback that resolves to false. Await the results before testing each value."
        elif method in _SORT:
            problem = "An array comparator needs a number immediately. A promise cannot supply that result."
            fix = "Resolve the sort keys first, then compare the resolved keys synchronously."
        elif method in _REDUCE and _uses_pending(callback):
            problem = "After the first iteration, array reduction passes a promise into the arithmetic."
            fix = "Test several items. Await the accumulator before using its value or use a sequential loop."
        elif method in ("map", "flatMap") and _ordering(parent):
            problem = "This operation creates an array of promises. The next step can run before they settle."
            fix = "Await Promise.all on the mapped tasks before consuming the results."
        elif method in ("map", "flatMap") and _consumes_values(parent, bindings):
            problem = "This code works with promises before the mapped values are available."
            fix = "Resolve all mapped results before joining, flattening or deduplicating the values."
        elif method == "forEach" and (_ordering(parent) or direct):
            problem = "Array forEach returns undefined without waiting for async callbacks."
            fix = "Use an awaited loop for ordered work or await Promise.all over mapped tasks for parallel work."
        else:
            continue
        if receiver == "parameter":
            problem = "Check whether this argument uses the standard array contract. " + problem
        location = callback.range().start
        yield {"rule": "JS-ASYNC001", "name": "async-array-callback", "line": location.line + 1,
               "column": location.column + 1, "problem": problem, "fix": fix, "reference": None}
