# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Map static imports at HEAD across explicitly named local Git checkouts."""
import argparse
import ast
from collections import defaultdict, deque
from itertools import chain
import json
import os
from pathlib import Path
import re
import sys

from . import impact, pr_tree, slop_score, verify_calls, verify_compare, verify_config

MAX_REPOS = 8
MAX_NODES = 4096
MAX_BYTES = 16 * 1024 * 1024
MAX_IMPORTS = 16384
MAX_LINKS = 256
_LABEL = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,47}")
_PACKAGE = re.compile(r"(?:@[\w-]+(?:\.[\w-]+)*/)?[\w-]+(?:[./][\w-]+)*")


_OVERRIDES = {
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_INDEX_FILE", "GIT_NAMESPACE", "GIT_GRAFT_FILE", "GIT_SHALLOW_FILE", "GIT_ALLOW_PROTOCOL",
    "GIT_EXEC_PATH", "GIT_REPLACE_REF_BASE", "GIT_CONFIG", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM",
    "GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS", "GIT_NO_LAZY_FETCH",
}


def _git(root, operation, oid=None):
    if operation == "head":
        args = ["rev-parse", "--show-toplevel", "--verify", "--end-of-options", "HEAD^{commit}"]
    elif operation == "tree" and pr_tree._oid(oid):
        args = ["ls-tree", "--full-tree", "-rzl", oid]
    elif operation == "blob" and pr_tree._oid(oid):
        args = ["cat-file", "blob", oid]
    else:
        raise ValueError
    # Resolve Git in the trusted caller's directory. Only Git changes into the target.
    if _OVERRIDES.intersection(os.environ):
        raise ValueError
    try:
        return slop_score._git(["--no-pager", "--no-lazy-fetch", "--no-replace-objects", "--no-optional-locks",
                                "-c", "core.fsmonitor=false", "-c", "protocol.allow=never",
                                "-C", str(root), *args], Path.cwd())
    except slop_score.GitError:
        raise ValueError from None


def _snapshot(root):
    top, commit = _git(root, "head").splitlines()
    if Path(top).resolve() != root or not pr_tree._oid(commit):
        raise ValueError
    tree = verify_compare._decode_tree(_git(root, "tree", commit))
    modules = {path: item for path, item in tree.items() if path.endswith((".py", *impact._JS))}
    return commit, modules


def _sources(root, entries):
    # Each path consumes budget before this call, even when two files share the same blob.
    cache = {}
    for name, entry in entries.items():
        sha, size = entry["sha"], entry["size"]
        if not 0 <= size <= pr_tree.MAX_BLOB_BYTES:
            raise ValueError
        if sha not in cache:
            cache[sha] = _git(root, "blob", sha).encode("utf-8", "surrogateescape")
        data = cache[sha]
        yield name, data.decode("utf-8-sig") if pr_tree._matches(data, sha, size) else None


def _maps(links, repositories, nodes):
    tables = defaultdict(dict)
    if len(links) > MAX_LINKS:
        raise ValueError
    for spec in links:
        binding, target = spec.split("=", 1)
        repo, package = binding.split(":", 1)
        if (repo not in repositories or target not in nodes or target.startswith(repo + ":")
                or len(package) > 160 or not _PACKAGE.fullmatch(package) or package in tables[repo]):
            raise ValueError
        tables[repo][package] = tuple(target.split(":", 1))
    return tables


def _data_edges(roots, commits, requests, remaining, slots, gaps):
    """Spend only the unused module budget on explicitly required JSON files."""
    edges = []
    for repo, refs in requests.items():
        # Reuse the pinned commit. Avoid retaining every data file in every
        # checkout while waiting to learn which ones are referenced.
        tree = verify_compare._decode_tree(_git(roots[repo], "tree", commits[repo]))
        selected = {}
        for path in sorted({target for _, target, _ in refs}):
            item = tree.get(path)
            if (slots and item and item["mode"] in impact._REGULAR
                    and item["size"] <= min(remaining, pr_tree.MAX_BLOB_BYTES)):
                selected[path] = item
                remaining -= item["size"]
                slots -= 1
        del tree
        valid = {path for path, source in _sources(roots[repo], selected)
                 if source is not None and not verify_config.inspect_config(source, ".json")[1]}
        for name, target, line in sorted(refs):
            if target in valid:
                edges.append(dict(source=name, target=f"{repo}:{target}", line=line))
            else:
                gaps.setdefault(name, "unresolved import")
    return edges


def build(repositories, links=()):
    """Build a JSON-compatible graph from a mapping of repository labels to checkout roots."""
    if not 1 <= len(repositories) <= MAX_REPOS:
        raise ValueError
    roots, commits, modules, nodes = {}, {}, {}, set()
    for repo, path in sorted(repositories.items()):
        root = Path(path).resolve(strict=True)
        if not _LABEL.fullmatch(repo) or root in roots.values():
            raise ValueError
        roots[repo] = root
        commits[repo], modules[repo] = _snapshot(root)
        if sum(map(len, modules.values())) > MAX_NODES:
            raise ValueError
        nodes.update(f"{repo}:{name}" for name, item in modules[repo].items() if item["mode"] in impact._REGULAR)

    tables = _maps(links, roots, nodes)
    remaining, references = MAX_BYTES, MAX_IMPORTS
    edges, gaps, examples = set(), {}, set()
    requests = defaultdict(set)
    for repo, root in roots.items():
        selected = {}
        for path, item in sorted(modules[repo].items()):
            if item["mode"] not in impact._REGULAR or item["size"] > min(remaining, pr_tree.MAX_BLOB_BYTES):
                gaps[f"{repo}:{path}"] = "link or size limit"
                continue
            selected[path] = item
            remaining -= item["size"]
        for path, source in _sources(root, selected):
            name = f"{repo}:{path}"
            if source is None:
                gaps[name] = "unreadable blob"
                continue
            try:
                # Check the archived sample without counting its imports as project dependencies.
                if source.startswith("```") and (sample := verify_calls._fenced_example(path, source.encode())):
                    ast.parse(sample.decode())
                    examples.add(name)
                    continue
                source = source.replace("\r\n", "\n").replace("\r", "\n")
                imports = (impact._python(path, source, modules[repo], links=tables[repo]) if path.endswith(".py")
                           else impact._javascript(path, source, modules[repo], links=tables[repo], json_data=True))
                for line, target in imports:
                    if references == 0:
                        gaps[name] = "reference limit"
                        break
                    references -= 1
                    if target == "":
                        continue
                    if isinstance(target, str) and target.endswith(".json"):
                        requests[repo].add((name, target, line))
                        continue
                    dest = ":".join(target) if isinstance(target, tuple) else f"{repo}:{target}"
                    if dest not in nodes or path.endswith(".py") != dest.endswith(".py"):
                        gaps[name] = "unresolved import"
                    else:
                        edges.add((name, dest, line))
            except (ValueError, SyntaxError, RecursionError, OverflowError):
                gaps[name] = "parse error"
    # A caller can precede the target checkout in the scan.
    for edge in list(edges):
        if edge[1] in examples:
            edges.remove(edge)
            gaps.setdefault(edge[0], "unresolved import")
    nodes.difference_update(examples)
    slots = MAX_NODES - sum(map(len, modules.values()))
    data_edges = _data_edges(roots, commits, requests, remaining, slots, gaps)
    return dict(version=1, status="limited" if gaps else "complete", commits=commits, nodes=sorted(nodes),
                edges=[dict(source=a, target=b, line=n) for a, b, n in sorted(edges)], gaps=gaps,
                fenced_examples=sorted(examples), data_edges=data_edges)


def dependents(graph, node):
    """Return one shortest route per importer. The via field points one step toward the root."""
    data_edges = graph.get("data_edges", ())
    if node not in graph["nodes"] and not any(edge["target"] == node for edge in data_edges):
        raise ValueError
    incoming = defaultdict(list)
    for edge in chain(graph["edges"], data_edges):
        incoming[edge["target"]].append((edge["source"], edge["line"]))
    queue = deque([(node, 0)])
    seen = {node}
    results = []
    while queue:
        via, depth = queue.popleft()
        for source, line in sorted(incoming[via]):
            if source not in seen:
                seen.add(source)
                results.append(dict(node=source, via=via, distance=depth + 1, line=line))
                queue.append((source, depth + 1))
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(prog="slop-code graph", description=__doc__, allow_abbrev=False)
    parser.add_argument("--repo", required=True, action="append", metavar="NAME=DIR",
                        help="Label a local checkout. Repeat for each repository.")
    parser.add_argument("--link", action="append", default=[], metavar="NAME:PACKAGE=OTHER:FILE",
                        help="Bind an exact package name in one repository to a file in another.")
    parser.add_argument("--dependents", metavar="NAME:FILE",
                        help="Add direct and transitive importers of this file to the JSON.")
    args = parser.parse_args(argv)
    try:
        roots = {}
        for value in args.repo:
            name, path = value.split("=", 1)
            if name in roots or not path:
                raise ValueError
            roots[name] = path
        graph = build(roots, args.link)
        if args.dependents is not None:
            graph["dependents"] = dependents(graph, args.dependents)
        print(json.dumps(graph))
        return 1 if graph["gaps"] else 0
    except (OSError, ValueError, RuntimeError, OverflowError):
        print("Check repository roots, Git environment, local objects, graph limits, links and node names.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
