# Find unchanged files that import a changed module

A change to the shipping fee can affect an order form through the cart. From a trusted clone with both commits available locally, add `--impact` to a [local comparison](README.md#compare-two-revisions).

```sh
slop-code compare --base main --head HEAD --impact
```

Use a checkout with this option installed. The usual verifier requirements still apply. The import scan reads Git objects. It never checks out a revision, imports the project or runs its tests.

## Read the graph in a pull request

When the GitHub workflow pins a scanner with this feature, it also builds the graph during review. It uses the two commit trees already read for related code. It reuses verified files from the call checks and fetches other candidates in batches of up to 20 distinct Git objects. On large changes, call checks get first use of the file and byte budgets. The local and hosted scans can therefore sample different files. The final revision check also covers the graph. The scan does not execute the proposed code.

The comment shows up to three paths. Follow the links from an unchanged file through the import lines to the changed module. A deleted module appears as a label. A rename can leave references to the old path, so check both names. Test candidates come first in the preview when their paths match familiar test names. An import does not prove that a test exercises the changed behavior. Look for an assertion or run a test in a trusted checkout.

The Actions summary lists up to 40 paths. A partial graph shows skipped files, unresolved references and omitted paths. It asks for manual review without turning a possible dependency into a finding. If a tree is unavailable, the repository check reports the error. The automatic graph covers Python, JavaScript and TypeScript, including JSX, TSX and CommonJS. Other languages still receive their usual file checks.

## Try a two-step dependency

In a disposable Git repository, commit these three files at the root.

| File | Line 1 |
| --- | --- |
| `fees.ts` | `export const shipping = (total: number) => total >= 5000 ? 0 : 399;` |
| `cart.ts` | `export {shipping} from './fees';` |
| `checkout.ts` | `import {shipping} from './cart';` |

Change only `>=` to `>` in `fees.ts` and commit. Run the following command with Oxlint available.

```sh
slop-code compare --base HEAD~1 --head HEAD --impact --json
```

Look at `impact.traces`. One path starts at `fees.ts` and reaches `cart.ts` on line 1. The next continues to `checkout.ts` on line 1. Each line identifies the import or re-export in that file. Check whether the order form still shows free shipping at exactly €50. A dependency can exist even if no user takes that path. Use [expected prices](conditional-pricing.md) to check the fee.

## Read the graph

- `roots` lists changed and deleted Python, JavaScript and TypeScript modules on this page. The scan considers unchanged regular files in the corresponding languages.
- `eligible` counts those files. `scanned` counts how many the reader processed within its limits. `unresolved` counts uncertain references, including ambiguous targets. A JavaScript file with possible imports outside the opening block adds one uncertainty.
- `traces` shows one shortest path per reachable file in the scanned graph, starting at the changed module. A shared dependent appears once. The scan visits nearer files first and breaks ties by path within each step. If direct importers fill the list, it keeps up to three paths to test candidates within four steps. `omitted` counts additional reachable files beyond four hops or 40 displayed paths.
- `limited` flags unresolved references, skipped files, omitted paths or a partial revision. The comparison keeps its own status and exit code. The graph adds context without raising findings.
- With `--against`, read `left.impact` and `right.impact` separately. An unavailable revision has no graph. With `--page`, check the remaining pages using the same commit IDs.

## What the scan can miss

Python supports static imports relative to the package, repository root or `src/`. The graph also follows top-level imports after a simple `sys.path.insert` or `append` with a directory built from `Path(__file__)`. A script can assign the project root to a name first. The reader handles up to eight extra roots without evaluating calls or opening local files. Dynamic paths, shadowing and imports inside functions still need manual checks. A named package import can point to a submodule or to a package attribute. JavaScript and TypeScript support an opening block of relative ES imports and re-exports, including type imports. The scan tries explicit files, common extensions and directory indexes. It considers TypeScript source files for emitted extensions such as `.js`. It skips ambiguous matches.

In `.cjs`, `.js`, `.cts` and `.ts` files, the scan also reads an opening block of literal CommonJS calls such as `require('./setup.js')`, `const cart = require('./cart.cjs')` and `const {fee: price} = require('./price')`. Use explicit extensions. A later reference that might redefine `require` can leave the entire block unresolved. The reader accepts the usual `require.main` check.

The opening block can read one property, as in `const fee = require('./price.js').fee`. End the read with a semicolon or the end of the file. A newline or comment can precede a method call. The scan records the module without checking whether the property exists.

With the optional `ast-grep-py` parser installed and `ANTI_SLOP_AST=1`, the scan can distinguish a label like `'Partial import graph'` from a later import. It checks ordinary strings, comments, object keys and local exports. Without a usable syntax tree or with more than 256 candidate matches in a file, similar text can still leave a gap. Template literals, regular expressions and computed paths can also leave gaps. The parser never adds paths to the graph.

After an opening CommonJS block the parser can also recognize a later direct call such as `require('node:fs')` inside a function. A literal external package without a repository link leaves the earlier imports intact. Later local imports, linked packages and unknown targets still need review. The scan leaves gaps for property reads and later calls on `module` or `node:module`, which can create new loaders.

Aliases from build configuration, installed packages, computed imports and runtime conditions need manual checks. Even a graph without a limit warning can miss dependencies. The paths in the output may identify internal files. Inspect them before sharing.

Each revision uses the remaining portion of its 32 MiB read budget after checks and diff details. The graph considers up to 512 distinct unchanged Git objects across at most 1,024 paths, 128 KiB per file, 3 MiB in total and 4,096 references. Each alias uses its own byte allowance from the same 3 MiB. The reader resolves imports relative to each path. Files in the changed directories come first. The reader skips links, invalid UTF-8 and Git LFS pointers.
