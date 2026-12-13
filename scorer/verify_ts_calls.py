# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check named TypeScript imports against explicit primitive parameter lists."""
import os
import posixpath
from collections import Counter
from typing import NamedTuple

from .verify_calls import MAX_MODULE, MAX_REVIEW, _record

MAX_FILES = 256
MAX_CALLS = 2048
MAX_PARAMETERS = 32
_LITERAL = {"number": "number", "string": "string", "true": "boolean", "false": "boolean"}


class _Site(NamedTuple):
    types: tuple
    line: int
    column: int


def _site(node, types):
    start = node.range().start
    return _Site(tuple(types), start.line + 1, start.column + 1)


def _resolve(path, specifier, paths):
    if not specifier.startswith(("./", "../")) or any(c in specifier for c in "\\?#"):
        return None
    target = posixpath.normpath(posixpath.join(posixpath.dirname(path.replace("\\", "/")), specifier))
    if target == ".." or target.startswith("../"):
        return None
    if target.endswith(".ts"):
        return paths.get(target)
    if posixpath.splitext(target)[1]:
        return None
    candidates = [paths[p] for p in (target + ".ts", target + "/index.ts") if p in paths]
    return candidates[0] if len(candidates) == 1 else None


def _has(node, kind):
    return any(child.kind() == kind for child in node.children())


def _imports(stmt, path, paths, counts):
    source = stmt.field("source")
    if not source or _has(stmt, "type"):
        return
    dest = _resolve(path, source.text()[1:-1], paths)
    if not dest or dest == path:
        return
    for spec in stmt.find_all(kind="import_specifier"):
        name = spec.field("name")
        local = spec.field("alias") or name
        if name and name.kind() == "identifier" and not _has(spec, "type") and counts[local.text()] == 1:
            yield local.text(), (dest, name.text())


def _signature(stmt, counts):
    fn = stmt.field("declaration")
    if not fn or _has(stmt, "default"):
        return
    if fn.kind() == "function_declaration":
        name = fn.field("name")
    elif fn.kind() == "lexical_declaration" and _has(fn, "const"):
        variables = fn.named_children()
        if len(variables) != 1 or variables[0].field("type"):
            return
        name, fn = variables[0].field("name"), variables[0].field("value")
        if not fn or fn.kind() != "arrow_function":
            return
    else:
        return
    if not name or name.kind() != "identifier" or counts[name.text()] != 1 or fn.field("type_parameters"):
        return
    params = fn.field("parameters")
    if not params:
        return
    types = []
    for arg in params.named_children():
        if arg.kind() == "comment":
            continue
        pattern, annotation = arg.field("pattern"), arg.field("type")
        if (arg.kind() != "required_parameter" or arg.field("value") or not pattern
                or pattern.kind() != "identifier" or not annotation or len(types) >= MAX_PARAMETERS):
            return
        expected = annotation.text().removeprefix(":").strip()
        if expected not in _LITERAL.values():
            return
        types.append(expected)
    return name.text(), _site(name, types)


def _arguments(call, callee):
    args = call.field("arguments")
    if not args or args.kind() != "arguments" or _has(call, "?.") or call.field("type_arguments"):
        return
    types = []
    for arg in args.named_children():
        if arg.kind() == "comment":
            continue
        if arg.kind() == "unary_expression" and (_has(arg, "+") or _has(arg, "-")):
            arg = arg.field("argument")
            if not arg or arg.kind() != "number":
                return
        kind = arg.kind()
        if (kind not in _LITERAL or (kind == "number" and arg.text().endswith("n"))
                or len(types) >= MAX_PARAMETERS):
            return
        types.append(_LITERAL[kind])
    return _site(callee, types)


def _parse(root, path, paths):
    # After direct calls are removed, the name must have exactly one occurrence:
    # its declaration or import. Even potential shadows and overloads disqualify it.
    kinds = ("identifier", "type_identifier", "shorthand_property_identifier_pattern")
    counts = Counter(n.text() for n in root.find_all(any=[{"kind": k} for k in kinds]))
    calls = []
    for expr in root.find_all(kind="call_expression"):
        callee = expr.field("function")
        if callee and callee.kind() == "identifier":
            counts[callee.text()] -= 1
            site = _arguments(expr, callee)
            if site:
                calls.append((callee.text(), site))
    exports, imports = {}, {}
    for stmt in root.named_children():
        if stmt.kind() == "import_statement":
            imports.update(_imports(stmt, path, paths, counts))
        elif stmt.kind() == "export_statement":
            decl = _signature(stmt, counts)
            if decl:
                exports[decl[0]] = decl[1]
    return exports, [(imports[name], site) for name, site in calls if name in imports]


def _diagnose(report, caller, dest, call, definition, reverse):
    report["calls_checked"] = report.get("calls_checked", 0) + 1
    if call.types == definition.types:
        return
    if len(call.types) != len(definition.types):
        rule = "TS-CALL001"
        unit = "argument" if len(call.types) == 1 else "arguments"
        problem = f"The call supplies {len(call.types)} {unit}. The signature requires {len(definition.types)}."
    else:
        rule = "TS-CALL002"
        i = next(i for i, t in enumerate(definition.types) if t != call.types[i])
        problem = f"Argument {i + 1} has type {call.types[i]}. The parameter requires {definition.types[i]}."
    primary, related = (definition, call) if reverse else (call, definition)
    if reverse:
        problem = "This signature breaks an existing call. " + problem
    finding = {"rule": rule, "name": "typescript-call", "line": primary.line, "column": primary.column,
               "problem": problem, "scope": "unknown", "reference": None,
               "fix": "Match the call to the declared parameters. Check the linked location and run the type checker."}
    finding["caller" if reverse else "definition"] = {
        "file": caller if reverse else dest, "line": related.line, "column": related.column}
    _record(report, finding)


def check(reports, modules, before, after):
    """Count comparisons. An unchanged caller must have matched the previous declaration."""
    if os.environ.get("ANTI_SLOP_AST") != "1":
        return 0
    try:
        from ast_grep_py import SgRoot
    except (ImportError, OSError):
        return 0
    targets = {r["file"]: r for r in reports if r["file"].endswith(".ts")}
    paths = {}
    for label in targets.keys() | modules.keys() | before.keys() | after.keys():
        normalized = posixpath.normpath(label.replace("\\", "/"))
        paths[normalized] = label if normalized not in paths else None
    remaining, slots = MAX_REVIEW, MAX_FILES

    def parse(path, data):
        nonlocal remaining, slots
        if (not slots or not data or not path.endswith(".ts") or path.endswith(".d.ts")
                or len(data) > min(MAX_MODULE, remaining)):
            return {}, []
        remaining -= len(data)
        slots -= 1
        try:
            source = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
            root = SgRoot(source, "typescript").root()
            if not root.find(kind="ERROR"):
                return _parse(root, path, paths)
        except (ValueError, RecursionError, OverflowError):
            pass
        return {}, []

    current = {p: parse(p, data) for p, data in after.items() if p in targets}
    previous = {p: parse(p, data)[0] for p, data in before.items() if p in current}
    for path, data in modules.items():
        if path not in targets and path not in before and path not in after:
            current[path] = parse(path, data)
    checked = 0
    for caller, (_, calls) in current.items():
        for (dest, name), call in calls:
            if checked >= MAX_CALLS:
                for target in targets.values():
                    target["calls_limited"] = True
                return checked
            definition = current.get(dest, ({}, []))[0].get(name)
            if not definition:
                continue
            reverse = caller not in targets
            if reverse:
                old = previous.get(dest, {}).get(name)
                if not old or old.types != call.types or old.types == definition.types:
                    continue
            report = targets[dest if reverse else caller]
            _diagnose(report, caller, dest, call, definition, reverse)
            checked += 1
    return checked
