# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Follow a failed lookup to a dereference or an array operation at -1."""

_INDEX = {"indexOf", "lastIndexOf", "findIndex", "findLastIndex"}
_ENTRIES = {"find", "findLast"}
_MEMBERSHIP = _ENTRIES | _INDEX | {"includes", "some"}
_DECLARATIONS = {"lexical_declaration", "variable_declaration"}
_FUNCTIONS = {"arrow_function", "function_expression", "function_declaration",
              "generator_function", "generator_function_declaration", "method_definition"}
_WRAPPERS = {"parenthesized_expression", "non_null_expression", "as_expression", "satisfies_expression"}
_DEREF = ("A failed lookup can leave this value undefined.",
          "Test an absent match. Handle it before reading, calling or destructuring the result.")
_WRITE = ("A failed lookup returns -1. Writing there sets a property instead of replacing an array element.",
          "Test an absent match. Check that the index is nonnegative before updating the array.")
_TRUTH = ("An index of -1 is truthy and the first match at zero is falsy.",
          "Test an absent match and a match at position zero. Use an explicit index comparison.")
_LAST = ("An absent match can select the last item because at(-1) counts from the end.",
         "Test a missing match in a nonempty collection. Check the index before reading the item.")
_PREFIX = ("A missing delimiter gives an end index of -1, which can truncate the prefix.",
           "Test input without the delimiter. Decide what to return before extracting a prefix.")
_SPLICE = ("A failed lookup returns -1. Splicing there can remove the last item.",
           "Test an absent match and a match at position zero. Remove only when the index is nonnegative.")


def _small(node):
    span = node.range()
    return span.end.index - span.start.index <= 4096


def _parts(node):
    return [c for c in node.named_children() if c.kind() != "comment"]


def _path(node):
    """Match only the same identifier or a simple property chain on it."""
    for _ in range(5):
        if node.kind() in ("identifier", "this"):
            return True
        if node.kind() != "member_expression" or node.field("optional_chain"):
            return False
        node = node.field("object")
    return False


def _method(call):
    target = call.field("function")
    if target and target.kind() == "member_expression":
        return target.field("property").text()
    return ""


def _membership(condition):
    return not _small(condition) or any(
        _method(n) in _MEMBERSHIP for n in condition.find_all(kind="call_expression"))


def _guarded(call):
    """A previous membership test may guarantee that this search succeeds."""
    node = call
    for _ in range(12):
        parent = node.parent()
        if parent.kind() in ("program", "statement_block"):
            previous = node.prev()
            for _ in range(8):
                if not previous or previous.kind() != "comment":
                    break
                previous = previous.prev()
            else:
                return True
            if previous and previous.kind() == "if_statement" and _membership(previous.field("condition")):
                return True
            if parent.kind() == "program":
                return False
        if parent.kind() in ("if_statement", "ternary_expression", "binary_expression"):
            condition = parent.field("condition") or parent.field("left")
            if condition != node and _membership(condition):
                return True
        if parent.kind() in _FUNCTIONS:
            return False
        node = parent
    return True


def _first_read(statement, aliases):
    for use in statement.find_all(kind="identifier"):
        if use.text() not in aliases:
            continue
        node = use
        for _ in range(12):
            if node == statement:
                return use
            parent = node.parent()
            if parent.kind() == "ternary_expression" and parent.field("condition") != node:
                return
            if parent.kind() in _FUNCTIONS | {"augmented_assignment_expression", "sequence_expression", "class"}:
                return
            if parent.kind() == "binary_expression" and parent.field("operator").text() in ("&&", "||", "??"):
                return
            node = parent
        return


def _excludes_miss(test, aliases):
    """Recognize conditions that are false for the sentinel -1."""
    if test.kind() == "unary_expression" and test.field("operator").kind() == "!":
        return test.field("argument").text() in aliases
    if test.kind() != "binary_expression":
        return False
    left, right, op = test.field("left"), test.field("right"), test.field("operator").text()
    if left.text() in aliases:
        return right.text().isdecimal() and op in ("==", "===", ">", ">=")
    return right.text() in aliases and left.text().isdecimal() and op in ("==", "===", "<", "<=")


def _next_use(declaration, aliases, index):
    """Only follow a direct first use. Do not cross branches, callbacks or writes."""
    statement = declaration.parent()
    if (statement.kind() not in _DECLARATIONS or not _small(statement) or len(_parts(statement)) != 1
            or statement.parent().kind() not in ("program", "statement_block")):
        return
    for _ in range(8):
        statement = statement.next()
        if not statement or not _small(statement):
            return
        if statement.kind() == "comment":
            continue
        if index and statement.kind() == "if_statement":
            # A truthiness check accepts -1 and rejects the first element.
            test, = _parts(statement.field("condition"))
            if _excludes_miss(test, aliases) and not statement.field("alternative"):
                continue
            if test.kind() == "identifier" and test.text() in aliases:
                statement = statement.field("consequence")
                if statement.kind() == "statement_block":
                    body = _parts(statement)
                    if not body:
                        return
                    statement = body[0]
                # Prefer the concrete effect when the index also feeds a removal.
                return _first_read(statement, aliases) or test
        if statement.kind() not in _DECLARATIONS | {"expression_statement", "return_statement", "throw_statement"}:
            return
        use = _first_read(statement, aliases)
        if use:
            return use
        # Unrelated declarations of primitives cannot validate or change the search.
        if statement.kind() not in _DECLARATIONS or any(
                not d.field("value") or d.field("value").kind() not in ("number", "string", "true", "false")
                for d in _parts(statement)):
            return


def _parallel(call, source, target):
    """Treat two lists as related only after an explicit length comparison."""
    node = call
    for _ in range(12):
        parent = node.parent()
        if parent.kind() in ("program", "statement_block"):
            previous = node.prev()
            if previous and previous.kind() == "if_statement":
                parent = previous
            elif parent.kind() == "program":
                return False
        if parent.kind() == "if_statement":
            condition = parent.field("condition")
            if not _small(condition):
                return False
            lengths = {source.text() + ".length", target.text() + ".length"}
            return any(t.field("operator").text() in ("==", "===", "!=", "!==")
                       and {t.field("left").text(), t.field("right").text()} == lengths
                       for t in condition.find_all(kind="binary_expression"))
        if parent.kind() in _FUNCTIONS:
            return False
        node = parent
    return False


def _argument_use(arguments, source, value):
    target = arguments.parent()
    method = _method(target)
    if (method not in ("splice", "toSpliced", "slice", "substring", "at")
            or target.field("function").field("object").text() != source.text()):
        return
    args = _parts(arguments)
    if method in ("slice", "substring"):
        if len(args) == 2 and args[0].text() == "0" and args[1] == value:
            return target, _PREFIX
    elif args[0] == value:
        if method == "at":
            return target, _LAST
        count = args[1].text() if len(args) > 1 else "1"
        if count.isdecimal() and count.strip("0"):
            return target, _SPLICE


def _trace(call, index):
    value = call
    aliases = set()
    for _ in range(12):
        parent = value.parent()
        kind = parent.kind()
        if kind in _WRAPPERS:
            value = parent
        elif kind == "variable_declarator" and parent.field("value") == value:
            name = parent.field("name")
            if name.kind() != "identifier":
                if not index:
                    return name, _DEREF
                return
            aliases.add(name.text())
            value = _next_use(parent, aliases, index)
            if value is None:
                return
        elif index:
            source = call.field("function").field("object")
            if not _path(source):
                return
            if kind in ("if_statement", "ternary_expression") and parent.field("condition") == value:
                return value, _TRUTH
            if (kind == "subscript_expression" and parent.field("index") == value
                    and _path(parent.field("object")) and (parent.field("object").text() == source.text()
                    or _parallel(call, source, parent.field("object")))):
                # An index from one list may be used in a parallel list. Only
                # flag a cross-list read if it subsequently gets dereferenced.
                assignment = parent.parent()
                if (assignment.kind() == "assignment_expression" and assignment.field("left") == parent
                        and parent.field("object").text() == source.text()):
                    return parent.field("index"), _WRITE
                value, index = parent, False
                aliases.clear()
            elif kind == "arguments" and _small(parent):
                return _argument_use(parent, source, value)
            else:
                return
        elif kind in ("member_expression", "subscript_expression") and parent.field("object") == value:
            if not parent.field("optional_chain"):
                return parent.field("property") or parent.field("index"), _DEREF
            return
        elif kind == "call_expression" and parent.field("function") == value:
            if not any(child.kind() in ("?.", "optional_chain") for child in parent.children()):
                return value, _DEREF
            return
        else:
            return


def inspect(root, language):
    if language not in ("javascript", "typescript", "tsx"):
        return
    for call in root.find_all(kind="call_expression"):
        method = _method(call)
        if method not in _INDEX | _ENTRIES or not _small(call) or call.field("arguments").kind() != "arguments":
            continue
        args = _parts(call.field("arguments"))
        if not args or method in _ENTRIES and args[0].kind() not in ("arrow_function", "function_expression"):
            continue
        result = _trace(call, method in _INDEX)
        if not result or _guarded(call):
            continue
        node, (problem, fix) = result
        location = node.range().start
        yield {"rule": "JS-LOOKUP001", "name": "missing-array-match", "line": location.line + 1,
               "column": location.column + 1, "problem": problem, "fix": fix, "reference": None}
