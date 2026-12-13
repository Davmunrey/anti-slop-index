# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compare explicit Python calls with definitions in the reviewed files only."""
import ast
from collections import Counter
import os
from pathlib import PurePosixPath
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


def _analyze(data):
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
    return definitions, calls


def _module(path):
    return path.parent if path.name == "__init__.py" else path.with_suffix("")


class PythonCalls:
    def __init__(self, local_root=None):
        self.root = local_root
        self.remaining = MAX_REVIEW
        self.files = {}
        self.changes = {}

    def add(self, filename, data):
        if not filename.endswith(".py") or len(data) > min(MAX_MODULE, self.remaining):
            return
        self.remaining -= len(data)
        try:
            self.files[filename] = _analyze(data)
        except (SyntaxError, ValueError, RecursionError, OverflowError):
            # Leave diagnostics for invalid or newer Python syntax to the linter.
            return

    def lines(self, filename):
        return {c.line for c in self.files.get(filename, (None, ()))[1]}

    def finish(self, reports):
        """Resolve only unambiguous module paths. Preserve existing checker failures."""
        # In PRs paths are labels supplied by GitHub. Never consult the runner's
        # filesystem. On the CLI normalize paths relative to the chosen import root.
        paths = {}
        for name in self.files:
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

        for report in reports:
            filename = report["file"]
            if filename not in self.files:
                continue
            for call in self.files[filename][1]:
                dest = resolve(filename, call)
                if dest is None or call.name not in self.files[dest][0]:
                    continue
                sig, line = self.files[dest][0][call.name]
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
                report["findings"].append(finding)
                if report["status"] == "passed":
                    report["status"] = "findings"
