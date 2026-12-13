# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compare explicit Python calls with definitions in the reviewed files only."""
import ast
from collections import Counter
import os
from pathlib import PurePosixPath
import re
from typing import NamedTuple
import warnings

from .verify_binding import mismatch, signature

# Bound the extra analysis independently from the per-file linters. Retain neither
# source nor syntax trees between files. No module search, import or evaluation.
MAX_MODULE = 128 * 1024
MAX_REVIEW = 8 * 1024 * 1024
_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


class Call(NamedTuple):
    module: str
    level: int
    name: str
    line: int
    column: int
    positional: int
    keywords: tuple


def _function_declarations(tree):
    """Visit earlier class methods before later top-level functions under an advice cap."""
    pending = [tree]
    while pending:
        node = pending.pop()
        if isinstance(node, _FUNCTIONS):
            yield node
        # A declaration can only occur inside a statement, handler or match case.
        pending.extend(child for child in reversed(list(ast.iter_child_nodes(node)))
                       if isinstance(child, (ast.stmt, ast.ExceptHandler)) or type(child).__name__ == "match_case")


def _fixed_tuple(annotation, bindings):
    """Recognize only fixed, nonempty tuple annotations with simple named types."""
    if (bindings["tuple"] or bindings["*"] or not isinstance(annotation, ast.Subscript)
            or not isinstance(annotation.value, ast.Name) or annotation.value.id != "tuple"):
        return False
    items = annotation.slice.elts if isinstance(annotation.slice, ast.Tuple) else [annotation.slice]
    return bool(items) and all(isinstance(item, ast.Name) for item in items)


def _bindings(tree):
    """Treat even a potential shadow in a nested scope as ambiguous."""
    counts = Counter()
    for node in ast.walk(tree):
        if isinstance(node, ast.alias):
            counts[node.asname or node.name.split(".")[0]] += 1
        elif isinstance(node, _FUNCTIONS + (ast.ClassDef, ast.ExceptHandler)):
            counts[node.name] += 1
        elif isinstance(node, ast.arg):
            counts[node.arg] += 1
        elif isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            counts[node.id] += 1
        elif isinstance(node, ast.Attribute) and isinstance(node.ctx, (ast.Store, ast.Del)):
            if isinstance(node.value, ast.Name):
                counts[node.value.id] += 1
        elif type(node).__name__ in ("MatchAs", "MatchStar", "MatchMapping"):
            counts[getattr(node, "name", None) or getattr(node, "rest", None)] += 1
    return counts


def _symbols(tree):
    definitions, imports = {}, {}
    counts = _bindings(tree)
    if counts["*"]:
        return definitions, imports
    for node in tree.body:
        if isinstance(node, _FUNCTIONS) and not node.decorator_list and counts[node.name] == 1:
            definitions[node.name] = (signature(node.args), node.lineno)
        if isinstance(node, (ast.ImportFrom, ast.Import)):
            for alias in node.names:
                local = alias.asname or alias.name
                if counts[local] != 1:
                    continue
                if isinstance(node, ast.ImportFrom):
                    imports[local] = (node.module or "", node.level, alias.name)
                else:
                    imports[local] = (alias.name, 0, None)
    return definitions, imports


def _analyze(data, on_tree=None):
    source = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tree = ast.parse(source)
    definitions, imports = _symbols(tree)
    lines = source.split("\n")
    calls = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        target = node.func
        if isinstance(target, ast.Name) and target.id in definitions:
            module, level, name = "", 0, target.id
        elif isinstance(target, ast.Name) and target.id in imports:
            module, level, name = imports[target.id]
            if name is None:
                continue
        elif isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id in imports:
            module, level, symbol = imports[target.value.id]
            if symbol is not None:
                if module:
                    continue
                module = symbol
            name = target.attr
        else:
            continue
        if any(isinstance(arg, ast.Starred) for arg in node.args) or any(k.arg is None for k in node.keywords):
            continue
        # AST offsets count UTF-8 bytes. Diagnostics use one-based character columns.
        column = target.col_offset + 1
        line = lines[target.lineno - 1]
        if not line.isascii():
            column = len(line.encode("utf-8")[:target.col_offset].decode("utf-8")) + 1
        calls.append(Call(module, level, name, target.lineno, column, len(node.args),
                          tuple(k.arg for k in node.keywords)))
    if on_tree is not None:
        on_tree(tree, lines)
    return definitions, calls


def _module(path):
    return path.parent if path.name == "__init__.py" else path.with_suffix("")


def _fenced_example(path, data):
    """Recognize one complete Python block in an archived chart reply (evals/blind_sheet.py)."""
    if not re.fullmatch(r"evals/results/(?:[^/]+/)+dataviz/[^/]+\.(?:baseline|skill)\.[1-9][0-9]*\.py", path):
        return None
    block = re.fullmatch(rb"```python\r?\n(.+?)\r?\n```(?:\r?\n)?", data, re.DOTALL)
    if block and block[1].strip() and b"```" not in block[1]:
        return b"\n" + block[1]
    return None


def _record(report, finding):
    report["findings"].append(finding)
    if report["status"] == "passed":
        report["status"] = "findings"


class PythonCalls:
    def __init__(self, local_root=None):
        self.root = local_root
        self.remaining = MAX_REVIEW
        self.files = {}
        self.changes = {}
        self.select_added = None
        self.context_unparsed = []
        self.fenced_examples = []

    def _parse(self, filename, data, *, unchanged=False, on_tree=None):
        if not filename.endswith(".py") or len(data) > min(MAX_MODULE, self.remaining):
            return
        self.remaining -= len(data)
        try:
            if unchanged and (sample := _fenced_example(filename, data)) is not None:
                # Check the snippet but never treat it as an importable module or a live caller.
                _analyze(sample)
                self.fenced_examples.append(filename)
                return {}, []
            return _analyze(data, on_tree)
        except (SyntaxError, ValueError, RecursionError, OverflowError):
            # Leave diagnostics for invalid or newer Python syntax to the linter.
            return

    def add(self, filename, data, *, on_tree=None):
        parsed = self._parse(filename, data, on_tree=on_tree)
        if parsed is not None:
            self.files[filename] = parsed

    def lines(self, filename):
        definitions, calls = self.files.get(filename, ({}, ()))
        return {c.line for c in calls} | {line for _, line in definitions.values()}

    def _resolver(self, names):
        # In PRs paths are labels supplied by GitHub. Never consult the runner's
        # filesystem. On the CLI normalize paths relative to the chosen import root.
        paths = {}
        for name in names:
            label = os.path.relpath(name, self.root) if self.root is not None else name
            paths[name] = PurePosixPath(label.replace(os.sep, "/"))
        modules = {}
        for name, path in paths.items():
            key = _module(path)
            modules[key] = name if key not in modules else None

        def resolve(caller, call):
            if not call.module and not call.level:
                return caller
            location = PurePosixPath(*call.module.split("."))
            if call.level:
                parents = paths[caller].parents
                return modules.get(parents[call.level - 1] / location) if call.level <= len(parents) else None
            roots = (PurePosixPath("."), PurePosixPath("src"))
            matches = {modules[r / location] for r in roots if r / location in modules}
            return matches.pop() if len(matches) == 1 else None

        return resolve

    def finish(self, reports, *, inventory=()):
        """Resolve changed pairs against every known module name, including unreadable rivals."""
        names = {path for path in inventory if path.endswith(".py")}
        names.update(r["file"] for r in reports if r["file"].endswith(".py") and r["status"] != "removed")
        self._forward(reports, self._resolver(names | self.files.keys()), self.files)

    def _forward(self, reports, resolve, targets):
        checked = 0
        for report in reports:
            filename = report["file"]
            if filename not in self.files:
                continue
            for call in self.files[filename][1]:
                dest = resolve(filename, call)
                if dest not in targets or call.name not in targets[dest][0]:
                    continue
                sig, line = targets[dest][0][call.name]
                checked += 1
                report["calls_checked"] = report.get("calls_checked", 0) + 1
                issue = mismatch(sig, call.positional, call.keywords)
                if not issue:
                    continue
                rule, problem, fix = issue
                finding = dict(rule=rule, name="python-call", line=call.line, column=call.column,
                               problem=problem, fix=fix, reference=None, definition=dict(file=dest, line=line))
                if filename in self.changes:
                    changed = self.changes[filename]
                    finding["scope"] = "unknown" if changed is None else (
                        "changed" if call.line in changed else "context")
                _record(report, finding)
        return checked

    def compare_context(self, reports, modules: dict[str, bytes], prior: dict[str, bytes]) -> int:
        """After finish(), check calls crossing the boundary of the change in either direction."""
        changed = {r["file"]: r for r in reports if r["file"].endswith(".py")}
        # Index a signature change only when the old and new names both resolve.
        updates = {}
        for path, data in prior.items():
            if path not in self.files or path not in changed:
                continue
            before = self._parse(path, data)
            if before is None:
                self.context_unparsed.append(path)
                continue
            for name, (sig, line) in self.files[path][0].items():
                if name in before[0] and before[0][name][0] != sig:
                    updates[path, name] = (before[0][name][0], sig, line)

        # Even unreadable neighbors may collide with a valid module or package.
        names = {path for path in modules if path.endswith(".py")} - changed.keys()
        resolve = self._resolver(names | changed.keys())
        neighbors = {}
        for path, data in modules.items():
            if path in names:
                parsed = self._parse(path, data, unchanged=True)
                if parsed is not None:
                    neighbors[path] = parsed
                else:
                    self.context_unparsed.append(path)
        checked = self._forward(reports, resolve, neighbors)
        for caller, (_, calls) in neighbors.items():
            for call in calls:
                dest = resolve(caller, call)
                update = updates.get((dest, call.name))
                if update is None:
                    continue
                old, sig, line = update
                if mismatch(old, call.positional, call.keywords):
                    continue
                checked += 1
                report = changed[dest]
                report["calls_checked"] = report.get("calls_checked", 0) + 1
                issue = mismatch(sig, call.positional, call.keywords)
                if issue:
                    rule, problem, fix = issue
                    _record(report, dict(
                        rule=rule, name="python-call", line=line, column=1, reference=None,
                        problem="This signature breaks an existing call. " + problem,
                        fix="Keep the previous signature or update the linked caller. " + fix,
                        caller=dict(file=caller, line=call.line, column=call.column),
                        scope="changed" if line in (self.changes.get(dest) or ()) else "unknown"))
        return checked
