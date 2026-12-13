# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compare existing literal assertions across two snapshots without loading either project."""
import ast
from collections import Counter
from itertools import chain, islice
from pathlib import PurePosixPath
from typing import NamedTuple
import warnings

from . import business_python
from .verify_calls import MAX_MODULE, PythonCalls, _record, _symbols

MAX_BYTES = 4 * 1024 * 1024
MAX_ASSERTIONS = 64
MAX_CALLS = 256
MAX_DEPTH = 8


class _Import(NamedTuple):
    module: str
    level: int
    name: str


class _Example(NamedTuple):
    line: int
    column: int
    local: str
    args: list
    kwargs: dict
    expected: int
    comparison: str
    identity: tuple

    def holds(self, value, *, base=False):
        if self.comparison == "truth":
            # Only take bare assertions as evidence for Boolean predicates.
            # A replacement may return a number. Python tests its truth value.
            return (not base or type(value) is bool) and bool(value) is self.expected
        if self.comparison == "is":
            return value is self.expected
        if self.comparison == "is not":
            return value is not self.expected
        return value == self.expected


def _literal(node):
    if isinstance(node, ast.Constant) and type(node.value) is bool:
        return node.value
    sign = 1
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        sign = -1 if isinstance(node.op, ast.USub) else 1
        node = node.operand
    if not isinstance(node, ast.Constant) or type(node.value) is not int or abs(node.value) > 10**9:
        raise ValueError
    return sign * node.value


def _claim(expr):
    """Keep Python's different meanings of truth, identity and equality."""
    if isinstance(expr, ast.Call):
        return expr, True, "truth"
    if isinstance(expr, ast.UnaryOp) and isinstance(expr.op, ast.Not):
        return expr.operand, False, "truth"
    if not isinstance(expr, ast.Compare) or len(expr.ops) != 1:
        raise ValueError
    call, literal = expr.left, expr.comparators[0]
    if isinstance(literal, ast.Call):
        call, literal = literal, call
    expected = _literal(literal)
    op = expr.ops[0]
    if isinstance(op, ast.Eq):
        return call, expected, "=="
    if type(expected) is bool and isinstance(op, (ast.Is, ast.IsNot)):
        return call, expected, "is" if isinstance(op, ast.Is) else "is not"
    raise ValueError


def _binding(imports, target):
    """Resolve one attribute only on an explicit, unshadowed module import."""
    local, _, member = target.partition(".")
    symbol = imports.get(local)
    if symbol:
        module, level, name = symbol
        if member and name is None:
            return _Import(module, level, member)
        if not member and name:
            return _Import(module, level, name)


def _examples(tree, definitions, imports):
    for fn in tree.body:
        if not (isinstance(fn, ast.FunctionDef) and fn.name.startswith("test_") and fn.name in definitions):
            continue
        params = fn.args
        if params.posonlyargs or params.args or params.kwonlyargs or params.vararg or params.kwarg:
            continue
        body = fn.body[1:] if ast.get_docstring(fn, clean=False) is not None else fn.body
        if not all(isinstance(s, ast.Assert) and s.msg is None for s in body):
            continue
        for stmt in body:
            expr = stmt.test
            try:
                call, expected, comparison = _claim(expr)
                if not isinstance(call, ast.Call) or len(call.args) + len(call.keywords) > 32:
                    continue
                target = business_python._call_name(call.func)
                if not target or ("." in target and not _binding(imports, target)):
                    continue
                args = [_literal(a) for a in call.args]
                kwargs = {k.arg: _literal(k.value) for k in call.keywords}
            except ValueError:
                continue
            if None not in kwargs and len(kwargs) == len(call.keywords):
                # Ignore line shifts and comments. Keep test names and literal types
                # distinct, including True vs 1 and False vs 0.
                identity = fn.name, ast.dump(expr)
                yield _Example(stmt.lineno, stmt.col_offset + 1, target, args, kwargs,
                               expected, comparison, identity)


class _Review:
    def __init__(self, names):
        self.resolve = PythonCalls()._resolver(names)
        self.remaining = MAX_BYTES
        self.calls = MAX_CALLS
        self.cache = {}

    def _charge(self, data):
        if len(data) > min(MAX_MODULE, self.remaining):
            raise ValueError
        self.remaining -= len(data)

    def read(self, data):
        """Store only symbols, source and literal examples. Failed parses are cached too."""
        if len(data) > MAX_MODULE:
            raise ValueError
        if data not in self.cache:
            self._charge(data)
            self.cache[data] = None
            source = data.decode("utf-8-sig")
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                tree = ast.parse(source)
            # Top-level setup can replace imports or change whether a test runs.
            body = tree.body[1:] if ast.get_docstring(tree, clean=False) is not None else tree.body
            if not all(isinstance(s, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef))
                       for s in body):
                raise ValueError
            definitions, imports = _symbols(tree)
            examples = list(islice(_examples(tree, definitions, imports), MAX_ASSERTIONS))
            self.cache[data] = source, definitions, imports, examples
        if self.cache[data] is None:
            raise ValueError
        return self.cache[data]

    def trace(self, files, changed, caller, local, args, kwargs):
        results = {}

        def invoke(path, name, args, kwargs, active):
            _, definitions, imports, _ = self.read(files[path])
            if name not in definitions:
                symbol = _binding(imports, name)
                if not symbol:
                    raise ValueError
                path, name = self.resolve(path, symbol), symbol.name
            if self.calls <= 0 or len(active) >= MAX_DEPTH or (path, name) in active:
                raise ValueError
            self.calls -= 1
            data = files[path]
            source, definitions, _, _ = self.read(data)
            if name not in definitions:
                raise ValueError

            def nested(local_name, values, named, line, column):
                return invoke(path, local_name, values, named, active + ((path, name),))

            # predict parses its input again. Count that work against the same budget.
            self._charge(data)
            value, line, column = business_python.predict(source, name, args, kwargs, resolver=nested)
            if type(value) not in (int, bool, float):
                raise ValueError
            if path in changed:
                # Insert children first. Compare only invocations with the same inputs.
                # True and 1 compare equal but are distinct inputs to a helper.
                key = (path, name, tuple((type(v), v) for v in args),
                       tuple((k, type(v), v) for k, v in sorted(kwargs.items())))
                results[key] = value, line, column
            return value

        return invoke(caller, local, args, kwargs, ()), results


_UNAVAILABLE = (ValueError, KeyError, SyntaxError, RecursionError, OverflowError)


def is_test(path):
    name = PurePosixPath(path).name
    return name.startswith("test_") or name.endswith("_test.py")


def _retained(review, before, after):
    """Match one existing claim per occurrence at its new location."""
    _, _, old_imports, old = review.read(before)
    _, _, new_imports, new = review.read(after)
    available = Counter(example.identity for example in old)
    for example in new:
        symbol = _binding(old_imports, example.local)
        if symbol and symbol == _binding(new_imports, example.local) and available[example.identity]:
            available[example.identity] -= 1
            yield example


def check_regressions(reports, modules: dict[str, bytes], before: dict[str, bytes], after: dict[str, bytes]) -> int:
    """Return the number of comparable checks, including those still satisfied."""
    targets = {r["file"]: r for r in reports if r["file"].endswith(".py")}
    changed = targets.keys() & before.keys() & after.keys()
    if not changed:
        return 0
    unchanged = {p: data for p, data in modules.items()
                 if p.endswith(".py") and p not in targets and p not in before and p not in after}
    review = _Review(unchanged.keys() | targets.keys() | before.keys() | after.keys())
    base = unchanged | {p: before[p] for p in changed}
    head = unchanged | {p: after[p] for p in changed}
    checked = attempts = 0
    # Preserve the existing budget for untouched tests first. An edited test
    # needs two verified snapshots and cannot also be an unchanged neighbor.
    for path in chain(unchanged, sorted(changed - modules.keys())):
        if not is_test(path):
            continue
        try:
            if path in unchanged:
                examples = review.read(unchanged[path])[3]
            else:
                examples = list(_retained(review, before[path], after[path]))
        except _UNAVAILABLE:
            continue
        for example in examples:
            if attempts >= MAX_ASSERTIONS or not review.calls:
                return checked
            attempts += 1
            try:
                inputs = path, example.local, example.args, example.kwargs
                original, old = review.trace(base, changed, *inputs)
                if not old or not example.holds(original, base=True):
                    continue
                proposed, new = review.trace(head, changed, *inputs)
            except _UNAVAILABLE:
                continue
            paths = {key[0] for key in old.keys() | new.keys()}
            if len(paths) != 1 or not new:
                continue
            report = targets[paths.pop()]
            checked += 1
            report["assertions_checked"] = report.get("assertions_checked", 0) + 1
            if example.holds(proposed):
                continue
            # Only an identity check can fail when the two answers compare
            # equal. Otherwise skip type-only changes in unrelated helpers.
            identity_change = original == proposed
            for key, (value, row, col) in new.items():
                if key in old and (old[key][0] != value or identity_change and type(old[key][0]) is not type(value)):
                    _record(report, dict(
                        rule="LOGIC002", name="python-assertion-regression", line=row, column=col,
                        problem="This return value changed for the same inputs. Static analysis predicts "
                                "the linked assertion would now fail.",
                        fix="Check this calculation against the linked test and run the test before merging.",
                        test=dict(file=path, line=example.line, column=example.column),
                        scope="unknown", reference=None))
                    break
    return checked
