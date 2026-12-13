# Find importers across local repositories

Which views could a tax change affect? Give each local checkout a name. Tell the graph which file provides the package used by the app. You can query the saved graph again without opening either checkout.

## Follow an import

Suppose you have two Git repositories with these files committed at `HEAD`.

| Checkout | File | Import |
| --- | --- | --- |
| `../sdk` | `src/tax.py` | None |
| `../sdk` | `src/pricing.py` | `from . import tax` |
| `../app` | `orders.py` | `from pricing import amount` |
| `../app` | `views.py` | `import orders` |

Run this command from the Anti-Slop Index directory.

```sh
python3 -m scorer.repo_graph --repo app=../app --repo sdk=../sdk \
  --link app:pricing=sdk:src/pricing.py \
  --dependents sdk:src/tax.py > graph.json
```

The `dependents` array starts with `sdk:src/pricing.py` at distance 1. Then come `app:orders.py` at distance 2 and `app:views.py` at distance 3. Each row gives the import line in `node` and the file it imports in `via`. Follow `via` back to the file you queried. Each importer appears once along a shortest path, even in a cycle.

Omit `--dependents` to save just the graph. Use one `--repo` to scan a single checkout. Each `--link` applies to one consumer and one exact package name. For example, `--link app:@shop/price=sdk:price.ts` binds imports of `@shop/price` in the app. No link is inferred from matching names in separate repositories. List any subpath imports separately.

## Query the same snapshot

```python
import json
from pathlib import Path
from scorer.repo_graph import dependents

graph = json.loads(Path("graph.json").read_text())
print(graph["commits"], graph["gaps"])
for row in dependents(graph, "sdk:src/pricing.py"):
    print(row["node"], row["line"], row["via"])
```

The version 1 JSON records the commit for each checkout. Its `nodes` are regular Python, JavaScript and TypeScript files. Each edge runs from the importer (`source`) to the imported file (`target`) and gives a one-based `line`. Paths and commit IDs can identify private projects. Check them before sharing the file.

For a leading CommonJS call such as `const rates = require('./rates.json')`, check `data_edges`. Each entry records the caller, the exact JSON path in the same checkout and the line. Use `--dependents app:rates.json` to find direct and indirect users. The graph keeps these data files outside the code nodes and never scans their values for imports.

The reader checks referenced JSON files after reserving space for code across all checkouts. It shares the file, byte and reference limits below. A missing file, a link, invalid JSON or a budget limit leaves a gap for the caller. Use an explicit relative path ending in `.json`. If `rates.json` is absent, the graph leaves a gap even when Node could fall back to `rates.json.js` or `rates.json/index.js`. Computed paths, ES module imports of JSON and links to data in another repository fall outside this check.

The `fenced_examples` list names archived chart replies under `evals/results/` that contain a single Python code block. The reader checks the syntax and keeps these samples outside the module graph. A link that tries to import one leaves a gap for its caller. An invalid sample or a fenced block in ordinary project code still produces a parse error.

## Check the limits

- Exit 0 means the scan finished with `status` set to `complete`. It uses the [static import rules](impact.md#what-the-scan-can-miss). It ignores unbound external packages. A missing edge cannot establish that a change is safe.
- Exit 1 means `limited`. Inspect `gaps` for files with unresolved imports, parse errors or skipped content. The reader skips links, invalid UTF-8, binary files and Git LFS pointers. It reads up to 128 KiB per file, 16 MiB in total and 16,384 references.
- Exit 2 means the command could not produce a graph. Check the names, links, paths and Git objects. Use at most 8 distinct checkout roots, 256 links and 4,096 candidate files across the checkouts. Each Git tree listing must fit in 32 MiB and 100,000 entries.

Use trusted local SHA-1 checkouts and Git with `--no-lazy-fetch` support. The reader ignores uncommitted changes. It reads raw Git objects without fetching missing data, checking out files, entering submodules or running the scanned code.

Run from a trusted directory with Git on your PATH. The reader rejects environment overrides for Git directories, worktrees, object stores, refs, the index, configuration, executable paths and protocols. Remove those overrides before running the command. In particular, check `GIT_DIR`, `GIT_WORK_TREE` and `GIT_CONFIG_COUNT`. Git returns each tree listing before the reader checks its size. The reader verifies each selected blob by size and Git object ID and reuses identical blobs within a checkout.
