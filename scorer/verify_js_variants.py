# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Follow array and string alternatives through local guards and assignments."""

_ARRAY = frozenset({"array"})
_TEXT = frozenset({"string"})
_EMPTY = frozenset({"missing"})
_BOTH = _ARRAY | _TEXT
_TEXT_METHODS = {"split", "trim", "replace", "replaceAll", "toLowerCase", "toUpperCase", "charAt", "match"}
_ARRAY_METHODS = {"map", "filter", "flatMap", "flat", "reduce", "forEach", "some", "every", "join", "push"}
_FUNCTIONS = {"function_declaration", "function_expression", "arrow_function", "method_definition"}
_WRITES = ("assignment_expression", "augmented_assignment_expression", "update_expression")


def _children(node):
    return [child for child in node.named_children() if child.kind() != "comment"]


def _unwrap(node):
    while node.kind() == "parenthesized_expression":
        node, = _children(node)
    return node


def _join(a, b):
    if a is None:
        return b
    if b is None:
        return a
    # Keep a concrete counterexample even when the other path has no type information.
    return {k: a.get(k, frozenset()) | b.get(k, frozenset()) for k in a.keys() | b.keys()}


def _guard(node, env, truth):
    node = _unwrap(node)
    if node.kind() == "unary_expression" and node.field("operator").kind() == "!":
        return _guard(node.field("argument"), env, not truth)
    if node.kind() == "call_expression" and node.field("function").text() == "Array.isArray":
        args = _children(node.field("arguments"))
        if len(args) == 1 and args[0].kind() == "identifier":
            key = args[0].text()
            env[key] = _ARRAY if truth else env.get(key, frozenset()) - _ARRAY
    elif node.kind() == "identifier" and truth:
        key = node.text()
        env[key] = env.get(key, frozenset()) - _EMPTY
    elif node.kind() == "member_expression" and truth and node.field("property").text() == "length":
        # A nonempty check invalidates the empty-array witness.
        env.pop(node.field("object").text(), None)
    elif node.kind() == "binary_expression":
        left, right, op = node.field("left"), node.field("right"), node.field("operator").kind()
        if (op == "&&" and truth) or (op == "||" and not truth):
            _guard(left, env, truth)
            _guard(right, env, truth)
        elif (left.kind() == "member_expression" and left.field("property").text() == "length"
              and right.kind() == "number" and truth == (op in (">", ">=", "!=", "!=="))):
            env.pop(left.field("object").text(), None)
        elif op in ("==", "===", "!=", "!=="):
            if right.kind() in ("unary_expression", "identifier"):
                left, right = right, left
            equal = truth == op.startswith("=")
            if (left.kind() == "unary_expression" and left.field("operator").kind() == "typeof"
                    and left.field("argument").kind() == "identifier" and right.text() in ("'string'", '"string"')):
                key = left.field("argument").text()
                env[key] = _TEXT if equal else env.get(key, frozenset()) - _TEXT
            elif (left.kind() == "identifier" and right.kind() in ("null", "undefined") and not equal
                  and (right.kind() == "undefined" or op in ("==", "!="))):
                key = left.text()
                env[key] = env.get(key, frozenset()) - _EMPTY
    return env


def _value(node, env):
    node = _unwrap(node)
    kind = node.kind()
    if kind == "identifier":
        return env.get(node.text(), frozenset())
    if kind == "array":
        return _ARRAY if not _children(node) else frozenset()
    if kind in ("string", "template_string"):
        return _TEXT
    if kind == "ternary_expression":
        cond = node.field("condition")
        a = _value(node.field("consequence"), _guard(cond, env.copy(), True))
        b = _value(node.field("alternative"), _guard(cond, env.copy(), False))
        return a | b
    if (kind == "subscript_expression" and node.field("index").text() == "0"
            and _value(node.field("object"), env) == _ARRAY):
        return _EMPTY
    if kind == "call_expression":
        target = node.field("function")
        if target.text() == "String":
            return _TEXT
        if target.kind() == "member_expression" and target.field("property").text() in ("map", "filter", "slice"):
            return _value(target.field("object"), env)
    return frozenset()


def _issue(site, variants, method):
    if "array" in variants and method in _TEXT_METHODS:
        problem = "An array can reach a string method."
        fix = "Test a list of two strings. Validate or normalize the value before using a string method."
    elif "string" in variants and method in _ARRAY_METHODS:
        problem = "A string can reach an array method."
        fix = "Test a single string as well as a list. Narrow the type before using an array method."
    elif "missing" in variants and method in _TEXT_METHODS | _ARRAY_METHODS and not site.field("optional_chain"):
        problem = "Reading the first item of an empty array can leave this receiver undefined."
        fix = "Test an empty list. Check the first item after the lookup and before calling the method."
    else:
        return
    point = site.range().start
    yield {"rule": "JS-VARIANT001", "name": "receiver-type", "line": point.line + 1, "column": point.column + 1,
           "problem": problem, "fix": fix, "reference": None}


def _uses(node, env):
    kind = node.kind()
    if kind in _FUNCTIONS:
        return
    if kind == "call_expression":
        fn = node.field("function")
        # JS and TS grammars expose the optional method call differently.
        if fn.kind() == "member_expression" and not any(
                n.kind() in ("?.", "optional_chain") for n in node.children()):
            receiver = fn.field("object")
            if receiver.kind() == "identifier" and receiver.text() in env:
                yield from _issue(fn, env[receiver.text()], fn.field("property").text())
    if kind == "ternary_expression":
        condition = node.field("condition")
        yield from _uses(condition, env)
        for key in ("consequence", "alternative"):
            yield from _uses(node.field(key), _guard(condition, env.copy(), key == "consequence"))
    elif kind == "binary_expression" and node.field("operator").kind() in ("&&", "||"):
        left = node.field("left")
        yield from _uses(left, env)
        yield from _uses(node.field("right"), _guard(left, env.copy(), node.field("operator").kind() == "&&"))
    else:
        for inner in node.named_children():
            yield from _uses(inner, env)


def _flow(node, env):
    kind = node.kind()
    if kind in ("statement_block", "else_clause"):
        locals_here = set()
        for stmt in _children(node):
            if stmt.kind() == "lexical_declaration":
                for decl in _children(stmt):
                    name = decl.field("name")
                    if name:
                        locals_here.add(name.text())
            env = yield from _flow(stmt, env)
            if env is None:
                return None
        for key in locals_here:
            env.pop(key, None)
        return env
    if kind == "if_statement":
        condition = node.field("condition")
        if condition.find_all(any=[{"kind": k} for k in _WRITES]):
            return {}
        yield from _uses(condition, env)
        yes = yield from _flow(node.field("consequence"), _guard(condition, env.copy(), True))
        no = _guard(condition, env, False)
        if node.field("alternative"):
            no = yield from _flow(node.field("alternative"), no)
        return _join(yes, no)
    if kind in ("return_statement", "throw_statement"):
        yield from _uses(node, env)
        return None
    if kind in ("lexical_declaration", "variable_declaration"):
        for var in _children(node):
            name, rhs = var.field("name"), var.field("value")
            if not name or name.kind() != "identifier":
                return {}
            if rhs:
                yield from _uses(rhs, env)
            env[name.text()] = _value(rhs, env) if rhs else frozenset()
    elif kind == "expression_statement":
        expr, = _children(node)
        yield from _uses(expr, env)
        if expr.kind() == "assignment_expression" and expr.field("left").kind() == "identifier":
            env[expr.field("left").text()] = _value(expr.field("right"), env)
        elif expr.find_all(any=[{"kind": k} for k in _WRITES]):
            return {}
    else:
        return {}
    return env


def _shadowed(root):
    for ident in root.find_all(any=[{"kind": "identifier"}, {"kind": "shorthand_property_identifier_pattern"}]):
        if ident.text() in ("Array", "String"):
            parent = ident.parent()
            if parent.kind() not in ("member_expression", "arguments") and parent.field("function") != ident:
                return True
    return False


def inspect(root, language):
    if _shadowed(root):
        return
    for fn in root.find_all(any=[{"kind": k} for k in _FUNCTIONS]):
        body = fn.field("body")
        if not body or body.range().end.index - body.range().start.index > 8192:
            continue
        params = fn.field("parameters")
        args = _children(params) if params else []
        env = {}
        for arg in args:
            annotation, name = arg.field("type"), arg.field("pattern")
            if annotation and name and name.kind() == "identifier":
                pieces = {p.strip() for p in annotation.text()[1:].split("|")}
                if len(pieces) == 2 and "string" in pieces and any(t.endswith("[]") for t in pieces):
                    env[name.text()] = _BOTH
        source = body.text()
        if env or "Array.isArray" in source:
            # Bound repeated work when refining deeply nested logical expressions.
            if len(body.find_all(any=[{"kind": k} for k in ("binary_expression", "if_statement",
                                                            "parenthesized_expression")])) > 96:
                continue
            if body.kind() == "statement_block":
                yield from _flow(body, env)
            else:
                yield from _uses(body, env)
