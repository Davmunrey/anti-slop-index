# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Trace potential dependents using static imports in unchanged Git blobs."""
import ast
from collections import defaultdict, deque
import json
import os
import posixpath
import re
import warnings

from . import pr_context, pr_tree
from .change_explain import _TEST
from .verify_calls import _fenced_example

MAX_REFERENCES = 4096
MAX_TRACES = 40
MAX_HOPS = 4
MAX_TAIL_MATCHES = 256
_JS = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".mts", ".cjs", ".cts")
MODULES = (".py", *_JS)
_REGULAR = {"100644", "100755"}
# Only consume a known prefix of the module. Never look for edges inside
# arbitrary expressions, comments, regular expressions or template literals.
_SKIP = re.compile(r"""[\s;]+|//[^\n]*|/\*.*?\*/|(["'])use (?:client|server|strict)\1(?=\s*(?:;|\n|$))""", re.S)
_ID = r"[a-zA-Z_$][a-zA-Z0-9_$]*"
_NAMED = rf"(?:\{{[\w,$\s]*\}}|\*\s+as\s+{_ID})"
_DECL = re.compile(
    rf"""(?:import\b\s*(?:(?:type\s+)?(?:{_ID}(?:\s*,\s*{_NAMED})?|{_NAMED})\s*\bfrom\s*)?"""
    rf"""|export\b\s*(?:type\s+)?(?:{_NAMED}|\*)\s*\bfrom\s*)"""
    r"""(["'])([^"'\\\n]+)\1(?=[ \t]*(?:;|\n|//|/\*|$))""")
# Restrict bindings to simple names and flat object patterns. A binding
# named require would hide the module loader, including in its initializer.
_LOCAL = rf"(?!require\b){_ID}"
_FIELD = rf"{_LOCAL}(?:\s*:\s*{_LOCAL})?"
_BINDING = rf"(?:{_LOCAL}|\{{\s*{_FIELD}(?:\s*,\s*{_FIELD})*\s*(?:,\s*)?\}})"
# A loader alias can introduce further imports that look like ordinary calls.
_MEMBER = rf"(?!createRequire(?:FromPath)?\b|_load\b){_LOCAL}"
_LOADER_MODULES = ("module", "node:module")
_REQUIRE = re.compile(
    rf"""(?:const\s+{_BINDING}\s*=\s*)?require\s*\(\s*"""
    r"""(["'])([^"'\\\n]+)\1\s*\)"""
    # A newline or a comment can precede a call on the property.
    rf"""(?:[ \t]*\.[ \t]*({_MEMBER})(?=[ \t\n]*(?:;|\Z))|(?=[ \t]*(?:;|\n|//|/\*|$)))""")
_EXTERNAL = re.compile(r"(?:node:|@)?[\w-]+(?:[./][\w-]+)*")
_SHADOW = re.compile(r"\brequire\b(?!\s*\.main\b)|\\u")
# ASCII identifier characters may also be written as Unicode escapes.
_OTHER = re.compile(r"\b(?:import\b|require\b(?!\s*\.main\b)|export\s*(?:type\s*)?(?:[\{*]|/[/*]))|\\u(?:00[0-7]|\{)")
_KEEP = ("subscript_expression", "computed_property_name", "template_string", "with_statement")
_DIRECT = ("variable_declarator", "return_statement", "expression_statement")


def _tail(path, source, pos, *, commonjs_links=None):
    """Only discount false signals. The parser never supplies an import path."""
    tail = source[pos:]
    if os.environ.get("ANTI_SLOP_AST") != "1" or not (_OTHER.search(tail) or _SHADOW.search(tail)):
        return tail
    language = "typescript" if path.endswith((".ts", ".cts", ".mts")) else "javascript"
    try:
        from ast_grep_py import SgRoot
        root = SgRoot(source, "tsx" if path.endswith(".tsx") else language).root()
        if root.find(kind="ERROR"):
            return tail
        # Bound conversions from parser offsets to Python string indices.
        kinds = ("string", "comment", "property_identifier", "export_statement")
        nodes = root.find_all(any=[{"kind": kind} for kind in kinds], regex=r"import|require|export|\\u")
        if len(nodes) > MAX_TAIL_MATCHES:
            return tail
        if commonjs_links is not None:
            # A long prefix must not displace checks of ordinary text.
            # Leave calls visible when there is no room to check them all.
            loaders = root.find_all(kind="identifier", regex="^require$")
            if len(nodes) + len(loaders) <= MAX_TAIL_MATCHES:
                nodes.extend(loaders)
        masked = list(source)
        for node in nodes:
            span = node.range()
            start, end = span.start.index, span.end.index
            # Computed lookups and dynamic scope can hide a loader name.
            if start < pos or any(parent.kind() in _KEEP for parent in node.ancestors()):
                continue
            if node.kind() == "identifier":
                # Lazy loads of unlinked packages cannot shadow the prefix.
                # Leave every binding, alias and uncertain target visible.
                call = node.parent()
                if (call.kind() != "call_expression" or call.field("function") != node
                        or call.parent().kind() not in _DIRECT):
                    continue
                match = _REQUIRE.fullmatch(call.text())
                if (not match or not _EXTERNAL.fullmatch(match[2])
                        or match[2] in commonjs_links or match[2] in _LOADER_MODULES):
                    continue
            elif node.kind() == "export_statement":
                if node.field("source") or not any(c.kind() == "export_clause" for c in node.children()):
                    continue
                end = start + len("export")
            elif node.kind() == "property_identifier" and node.parent().kind() != "pair":
                continue
            masked[start:end] = " " * (end - start)
        return "".join(masked[pos:])
    except (ImportError, OSError, ValueError, RecursionError, OverflowError):
        return tail


def _one(names, paths, *, local=True):
    matches = {name for name in names if name in paths}
    if not matches and not local:
        return ""  # An absolute Python import can be an external package.
    return matches.pop() if len(matches) == 1 else None


def _directory(node, path, known):
    """Interpret a small, file-relative subset of pathlib without touching the checkout."""
    folders = []
    while isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        leaf = node.right
        if not (isinstance(leaf, ast.Constant) and isinstance(leaf.value, str)
                and re.fullmatch(r"[\w.-]+", leaf.value) and leaf.value not in (".", "..")):
            return
        folders.append(leaf.value)
        node = node.left
    levels = 0
    while isinstance(node, ast.Attribute) and node.attr == "parent":
        levels += 1
        node = node.value
    if (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute)
            and node.value.attr == "parents" and isinstance(node.slice, ast.Constant)
            and type(node.slice.value) is int and node.slice.value >= 0):
        levels += 1 + node.slice.value
        node = node.value.value

    # An alias may already point at the repository root. Count from its
    # actual depth, not the depth of the file that assigned it.
    if isinstance(node, ast.Name):
        root = known.get(node.id)
        if root is None:
            return
    elif levels and ast.unparse(node) in ("Path(__file__)", "Path(__file__).resolve()"):
        root = path
    else:
        return
    if levels:
        parts = root.split("/")
        if not root or levels > len(parts):
            return
        root = "/".join(parts[:-levels])
    name = posixpath.join(root, *reversed(folders))
    return name if len(name) <= 4096 else None


def _import_roots(tree, path):
    """Track only explicit top-level search paths up to each import."""
    directories = {}
    roots = ("", "src")
    explicit, gaps = {}, []
    imported = set()
    for statement in tree.body:
        if isinstance(statement, (ast.Import, ast.ImportFrom)):
            explicit[statement] = roots
            for alias in statement.names:
                name = alias.asname or alias.name.split(".")[0]
                directories.pop(name, None)
                imported.discard(name)
                if (isinstance(statement, ast.Import) and alias.name == name == "sys"
                        or isinstance(statement, ast.ImportFrom) and not statement.level
                        and statement.module == "pathlib" and alias.name == name == "Path"):
                    imported.add(name)
        elif isinstance(statement, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    imported.discard(target.id)
                    directories[target.id] = (_directory(statement.value, path, directories)
                                              if isinstance(statement, ast.Assign) and "Path" in imported else None)
        elif isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call):
            call = statement.value
            if (not isinstance(call.func, ast.Attribute) or call.func.attr not in ("insert", "append")
                    or ast.unparse(call.func.value) != "sys.path"):
                continue
            args = call.args
            root = None
            if ({"sys", "Path"} <= imported and not call.keywords
                    and len(args) == (2 if call.func.attr == "insert" else 1)):
                value = args[-1]
                if (isinstance(value, ast.Call) and isinstance(value.func, ast.Name)
                        and value.func.id == "str" and len(value.args) == 1 and not value.keywords):
                    value = value.args[0]
                root = _directory(value, path, directories)
            if root is None or (root not in roots and len(roots) >= 10):
                gaps.append(statement.lineno)
            elif root not in roots:
                roots += (root,)
    return explicit, gaps


def _python(path, source, paths, *, links=None):
    def bind(module, resolved):
        if not links or level or module not in links:
            return resolved
        # A local module conflicts with a link. A plain module also blocks subpackages.
        prefix = module.split(".")[:-1]
        while prefix:
            if any(posixpath.join(root, "/".join(prefix) + ".py") in paths for root in roots):
                return None
            prefix.pop()
        return links[module] if resolved == "" else None

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tree = ast.parse(source)
    explicit, gaps = _import_roots(tree, path) if "sys.path" in source else ({}, ())
    for number in gaps:
        yield number, None
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules, level = [alias.name for alias in node.names], 0
        elif isinstance(node, ast.ImportFrom):
            modules = [node.module] if node.module else [alias.name for alias in node.names]
            level = node.level
        else:
            if isinstance(node, ast.Call) and (
                    isinstance(node.func, ast.Name) and node.func.id == "__import__"
                    or isinstance(node.func, ast.Attribute) and node.func.attr == "import_module"):
                yield node.lineno, None
            continue
        roots = explicit.get(node, ("", "src"))
        if level:
            parts = path.split("/")
            if level >= len(parts):
                yield node.lineno, None
                continue
            roots = ("/".join(parts[:-level]),)
        for module in modules:
            stems = [posixpath.join(root, module.replace(".", "/")) for root in roots]
            candidates = (stem + ext for stem in stems for ext in (".py", "/__init__.py"))
            resolved = _one(candidates, paths, local=bool(level))
            parent = bind(module, resolved)
            yield node.lineno, parent
            # A package import can also refer to a named submodule. Avoid
            # treating a same-named attribute of a plain module as a file.
            if (isinstance(node, ast.ImportFrom) and node.module and resolved is not None
                    and (not resolved or resolved.endswith("/__init__.py"))):
                for alias in node.names:
                    children = (stem + "/" + alias.name + ext for stem in stems
                                for ext in (".py", "/__init__.py"))
                    child = _one(children, paths, local=False)
                    if isinstance(parent, tuple) and child:
                        yield node.lineno, None
                    else:
                        yield node.lineno, bind(f"{module}.{alias.name}", child)


def _relative(path, specifier, paths, *, json_data=False):
    if not specifier.startswith(("./", "../")):
        return ""
    stem = posixpath.normpath(posixpath.join(posixpath.dirname(path), specifier))
    if stem == ".." or stem.startswith("../") or any(c in specifier for c in "?#%"):
        return None
    if specifier.endswith(".json"):
        # The repository graph verifies exact JSON blobs separately. Never
        # guess a code extension or a directory index for a data request.
        return stem if json_data and posixpath.basename(stem) != ".json" and pr_tree._path(stem) else None
    if specifier.rsplit("/", 1)[-1] in ("", ".", ".."):
        stem = posixpath.join(stem, "index").removeprefix("./")
        return _one((stem + ext for ext in _JS), paths)
    if stem.endswith(_JS):
        choices = [stem]
        # TypeScript can use the emitted extension in a relative import.
        if path.endswith((".ts", ".tsx", ".mts", ".cts")):
            base, ext = posixpath.splitext(stem)
            aliases = {".js": (".ts", ".tsx"), ".jsx": (".tsx",), ".mjs": (".mts",), ".cjs": (".cts",)}
            choices.extend(base + suffix for suffix in aliases.get(ext, ()))
        return _one(choices, paths)
    return _one((stem + part + ext for part in ("", "/index") for ext in _JS), paths)


def _commonjs(path, source, paths, links, pos, line, json_data):
    # A later declaration can shadow every earlier call. Allow the usual
    # require.main check, but keep other mentions and escaped names uncertain.
    pending = []
    while match := _SKIP.match(source, pos) or _REQUIRE.match(source, pos):
        if match.re is _REQUIRE:
            if len(pending) >= MAX_REFERENCES or (match[3] and match[2] in _LOADER_MODULES):
                yield line, None
                return
            pending.append((line, match[2]))
        line += source.count("\n", pos, match.end())
        pos = match.end()
    tail = _tail(path, source, pos, commonjs_links=links or {})
    if _SHADOW.search(tail):
        yield line, None
        return
    for start, spec in pending:
        if links and spec in links:
            yield start, links[spec]
        elif spec.startswith(("./", "../")):
            target = _relative(path, spec, paths, json_data=json_data)
            # Extensionless Node lookup does not append .cjs, .ts or .jsx.
            if target and not spec.endswith(_JS) and not target.endswith((".js", ".json")):
                target = None
            yield start, target
        elif _EXTERNAL.fullmatch(spec):
            yield start, ""  # An unlinked external package or a Node built-in.
        else:
            yield start, None
    if _OTHER.search(tail):
        yield line, None


def _javascript(path, source, paths, *, links=None, json_data=False):
    source = source.replace("\u2028", "\n").replace("\u2029", "\n")
    pos, line = 0, 1
    if source.startswith("#!"):
        pos = source.find("\n") + 1 or len(source)
        line = 2
    while match := _SKIP.match(source, pos):
        line += source.count("\n", pos, match.end())
        pos = match.end()
    if path.endswith((".cjs", ".js", ".cts", ".ts")) and _REQUIRE.match(source, pos):
        yield from _commonjs(path, source, paths, links, pos, line, json_data)
        return
    while match := _SKIP.match(source, pos) or _DECL.match(source, pos):
        if match.re is _DECL:
            if links and match[2] in links:
                yield line, links[match[2]]
            else:
                yield line, _relative(path, match[2], paths)
        line += source.count("\n", pos, match.end())
        pos = match.end()
    if _OTHER.search(_tail(path, source, pos)):
        yield line, None  # Possible further imports outside the supported prefix.


def _trace(roots, edges):
    """Breadth first across all changed roots. Report each dependent once."""
    queue = deque((root, [{"file": root}]) for root in roots)
    seen = set(roots)
    traces = []
    tests = []
    while queue:
        path, chain = queue.popleft()
        for dependent, line in sorted(edges[path]):
            if dependent in seen:
                continue
            seen.add(dependent)
            route = []
            if chain and len(chain) <= MAX_HOPS:
                route = chain + [{"file": dependent, "line": line}]
                if len(traces) < MAX_TRACES:
                    traces.append(route)
                if len(tests) < min(3, MAX_TRACES) and _TEST.search(dependent.lower()):
                    tests.append(route)
            # Continue counting reachable files even beyond the display limits.
            queue.append((dependent, route))
    # An entire layer of importers can fill the preview before any tests.
    # Preserve the shortest three test routes even in a wide graph.
    if tests and tests[-1] not in traces:
        others = [route for route in traces if route not in tests]
        traces = others[:MAX_TRACES - len(tests)] + tests
        traces.sort(key=len)
    return traces, len(seen) - len(roots) - len(traces)


def analyze(old, new, names, read_many, unscanned):
    """Use only the remaining comparison budget. Include removed import targets."""
    roots = sorted(name for name in names if name.endswith(MODULES)
                   and (new.get(name) or old[name])["mode"] in _REGULAR)

    def read(selected):
        for name, (oid, size) in selected.items():
            yield name, oid, size, read_many([oid]).get(oid)

    unchanged = {name: (entry["sha"], entry["size"]) for name, entry in new.items()
                 if entry["mode"] in _REGULAR and old.get(name) == entry}
    return _analyze(roots, old.keys() | new.keys(), unchanged, read, unscanned)


def review(old, new, names, read_neighbors, unscanned, reserved=()):
    """Adapt regular files from verified API trees to the local comparison engine."""
    roots = sorted(name for name in names if name.endswith(MODULES) and (name in old or name in new))
    if not roots:
        return None

    def read(selected):
        blobs = read_neighbors(selected)
        for name, (oid, size) in selected.items():
            yield name, oid, size, blobs.get(name)

    unchanged = {name: entry for name, entry in new.items() if old.get(name) == entry and name not in names}
    return _analyze(roots, old.keys() | new.keys(), unchanged, read, unscanned, reserved)


def _select_imports(ranked, unchanged):
    """Spend network slots on distinct objects. Still charge bytes per parse."""
    selected = {}
    objects = set()
    budget = pr_context.NEIGHBOR_BYTES
    for path in ranked:
        entry = unchanged[path]
        size = entry[1]
        if size > min(pr_tree.MAX_BLOB_BYTES, budget):
            continue
        if entry not in objects and len(objects) >= pr_context.MAX_NEIGHBORS:
            continue
        selected[path] = entry
        objects.add(entry)
        budget -= size
        # Bound work even for thousands of aliases of an empty file.
        if len(selected) >= 2 * pr_context.MAX_NEIGHBORS:
            break
    return selected


def _analyze(roots, paths, candidates, read, unscanned, reserved=()):
    """Resolve against both full inventories, even when only some files fit."""
    suffixes = (".py",) if any(name.endswith(".py") for name in roots) else ()
    if any(name.endswith(_JS) for name in roots):
        suffixes += _JS
    unchanged = {name: entry for name, entry in candidates.items() if name.endswith(suffixes)}
    dirs = {posixpath.dirname(name) for name in roots}
    sampled = (len(unchanged) > pr_context.MAX_NEIGHBORS
               or sum(v[1] for v in unchanged.values()) > pr_context.NEIGHBOR_BYTES)
    ranked = sorted(unchanged, key=lambda p: (sampled and p not in reserved, posixpath.dirname(p) not in dirs, p))
    selected = _select_imports(ranked, unchanged)
    edges = defaultdict(list)
    scanned = unresolved = 0
    remaining = MAX_REFERENCES
    for name, oid, size, data in read(selected):
        if not pr_tree._matches(data, oid, size):
            continue
        source = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        imports = _python if name.endswith(".py") else _javascript
        pending = []
        try:
            # Archived fenced examples are data, not importers of project modules.
            if source.startswith("```") and (example := _fenced_example(name, data)):
                ast.parse(example.decode())
                scanned += 1
                continue
            for line, target in imports(name, source, paths):
                if not remaining:
                    break
                remaining -= 1
                if target is None:
                    unresolved += 1
                elif target:
                    pending.append((target, line))
            else:
                for target, line in pending:
                    edges[target].append((name, line))
                scanned += 1
        except (ValueError, SyntaxError, RecursionError, OverflowError):
            continue
        if not remaining:
            break
    traces, omitted = _trace(roots, edges)
    limited = bool(unscanned or omitted or unresolved or scanned < len(unchanged))
    return dict(roots=roots, eligible=len(unchanged), scanned=scanned, unresolved=unresolved,
                limited=limited, traces=traces, omitted=omitted)


def display(result):
    print(f'Import impact · {result["scanned"]}/{result["eligible"]} unchanged files · '
          f'{len(result["roots"])} changed roots · {len(result["traces"])} potential dependents shown')
    for trace in result["traces"]:
        steps = [json.dumps(trace[0]["file"])]
        steps.extend(f'{json.dumps(item["file"])}:{item["line"]}' for item in trace[1:])
        print("  " + " ← ".join(steps))
    if result["limited"]:
        print(f'Partial import graph · {result["unresolved"]} unresolved · {result["omitted"]} traces omitted. '
              'Inspect skipped paths and other pages manually.')
