# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Follow one explicit Python import in a business example using verified Git blobs only."""
import ast
import warnings
from pathlib import PurePosixPath

from . import business, business_python
from .verify_binding import signature
from .verify_calls import _bindings

MAX_FILES = 32
MAX_BYTES = 2 * 1024 * 1024
MAX_PARSE = 8 * 1024 * 1024


def _paths(caller, module, level=0):
    """Keep both module and package candidates, even when a rival cannot be read."""
    parents = PurePosixPath(caller).parents
    if level:
        if level >= len(parents):
            return set()
        roots = [parents[level - 1]]
    else:
        roots = [PurePosixPath("."), PurePosixPath("src")]
    modules = [root.joinpath(*(module or "").split(".")) for root in roots]
    return {str(module) + suffix for module in modules for suffix in (".py", "/__init__.py")}


def _parse(data):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            return ast.parse(data.decode("utf-8-sig"))
        except (ValueError, SyntaxError, RecursionError, OverflowError):
            return None


def _reachable(tree, root):
    """Collect calls across local helpers. Ambiguous definitions stay visible for rejection."""
    edges = {}
    for fn in tree.body:
        if isinstance(fn, ast.FunctionDef):
            edges.setdefault(fn.name, set()).update(
                name for node in ast.walk(fn)
                if isinstance(node, ast.Call) and (name := business_python._call_name(node.func)))
    pending, called = [root], set()
    while pending:
        for name in edges.get(pending.pop(), ()):
            if name not in called:
                called.add(name)
                pending.append(name)
    members = {}
    for name in called:
        local, _, member = name.partition(".")
        if member:
            members.setdefault(local, set()).add(member)
    return called, members


class Imports:
    def __init__(self, read, head, base, reports):
        self.read = read
        self.head = head
        self.base = base
        self.reports = reports
        self.remaining = MAX_BYTES
        self.work = MAX_PARSE
        self.cache = {}

    def _provider(self, path, tree, name):
        entry = tree[path]
        if entry not in self.cache:
            if len(self.cache) >= MAX_FILES or entry[1] > self.remaining:
                raise ValueError
            self.remaining -= entry[1]
            data = self.read({path: entry}).get(path)
            parsed = _parse(data) if data else None
            functions = business_python._local_functions(parsed, _bindings(parsed)) if parsed else {}
            self.cache[entry] = data, {key: signature(fn.args) for key, fn in functions.items()}
        data, functions = self.cache[entry]
        if name not in functions:
            raise ValueError
        return data, functions[name]

    def _predict(self, data, *args, **kwargs):
        self.work -= len(data)
        if self.work < 0:
            raise ValueError
        return business_python.predict(data.decode("utf-8-sig"), *args, **kwargs)

    def select(self, path, data, function, direct):
        """Return the report path and predictor only for a relevant import."""
        tree = _parse(data)
        if tree is None:
            return None
        calls, members = _reachable(tree, function)
        imports = [(alias.asname or alias.name, alias.name, _paths(path, node.module, node.level))
                   for node in tree.body if isinstance(node, ast.ImportFrom)
                   for alias in node.names if (alias.asname or alias.name) in calls]
        # A dotted import needs an alias to bind the module itself.
        imports.extend((alias.asname or alias.name, None, _paths(path, alias.name))
                       for node in tree.body if isinstance(node, ast.Import)
                       for alias in node.names if (alias.asname or alias.name) in members)
        touched = {p for _, _, paths in imports for p in paths if p in self.reports}
        if not imports or not (direct or touched):
            return None
        owner = direct or min(touched)
        bindings = _bindings(tree)
        eligible = function in business_python._local_functions(tree, bindings)

        def predict(case):
            if len(imports) != 1 or not eligible:
                raise ValueError
            local, remote, paths = imports[0]
            target = local
            if remote is None:
                remote, = members[local]
                target = local + "." + remote
            provider, = (p for p in paths if p in self.head)
            if bindings[local] != 1 or provider == path or local in ("list", "range"):
                raise ValueError
            # A caller changed on another review page is not an unchanged consumer.
            if not direct and (self.base.get(path) != self.head[path] or provider != owner
                               or {p for p in paths if p in self.base} != {provider}):
                raise ValueError

            def evaluate(snapshot):
                source, parameters = self._provider(provider, snapshot, remote)
                locations = set()

                def resolve(args, kwargs, row, col):
                    value, line, column = self._predict(source, remote, args, kwargs)
                    locations.add((line, column, row, col))
                    return value

                result = self._predict(data, function, case["args"], case.get("kwargs", {}),
                                       imports={target: (parameters, resolve)})
                return result, locations

            (value, line, column), locations = evaluate(self.head)
            if direct:
                return value, line, column, {}
            # Only blame an unchanged invoice's supplier for a new mismatch.
            # The same inputs must have satisfied the original contract.
            if business._difference(value, case["expected"]):
                (old, _, _), _ = evaluate(self.base)
                if business._difference(old, case["expected"]):
                    raise ValueError
                (line, column, row, col), = locations
                return value, line, column, {"caller": {"file": path, "line": row, "column": col}}
            return value, line, column, {}

        return owner, predict
