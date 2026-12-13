# Follow 48 fixes across six repositories

Six reviewers each selected eight historical fixes with a changed regression test. They read the history, the original source, the change and the tests before the first measurement. The [manifest](pairs.json) pins one production file per fix, its parent, both Git objects, a test path and the original lines where a diagnostic could help. Its SHA-256 digest covers all 48 rows. The public cases now belong to the development data.

The [previous reviewer](https://github.com/Davmunrey/anti-slop-index/commit/76a5652e70fb6fb29db69ed55556e1afdc8e5091) had zero matching signals on the labelled lines. The first new scan and the final scan both produced two suggestions. Neither reviewer produced a blocking finding on those lines.

| Project | Pairs checked | Matching suggestions | Fixes with a signal on an edited line |
| --- | ---: | ---: | ---: |
| Angular | 8 | 1 | 0 |
| ESLint | 8 | 0 | 0 |
| Node.js | 8 | 0 | 2 |
| VS Code | 8 | 0 | 0 |
| Vite | 8 | 0 | 0 |
| Vue | 8 | 1 | 0 |

Both matches came from a lookup that can return a negative index.

- In [Angular](https://github.com/angular/angular/commit/a5acd1611ae38a77a61101224fcd2dcea47862cd), repeating cleanup could remove a different listener. Check that removing an absent listener leaves the others intact.
- In [Vue](https://github.com/vuejs/core/commit/374a046fd4445af9ab3a7d573f951344c5b84ac9), a component could have no position in the active block. Writing to index minus one fails to insert the clone into the array.

The rules missed 46 changes. The sample includes ordering, program state, lifecycle and compatibility issues. It is small and deliberately selected. No maintainer tests ran. The reviewer saw one file at a time, without the expected cause or test. The evaluator counts a candidate if a signal at a labelled location disappears throughout the fix and the edited lines of the fix have no other signals. Two Node.js corrections had signals on edited lines. Those require separate review. Across the sample, 24 corrected files had at least one signal somewhere.

## Repeat the comparison

Use Git with `--no-lazy-fetch`, Python 3.9+, Oxlint 1.97.0 and ast-grep-py 0.51.4. Start at the Anti-Slop root. For a full local history clone the six projects as bare repositories. The Git data can be large. Existing local mirrors with the same names also work.

```sh
work=$(mktemp -d)
for item in angular/angular:angular eslint/eslint:eslint microsoft/vscode:vscode nodejs/node:node vitejs/vite:vite vuejs/core:vue
do
  git clone --bare "https://github.com/${item%:*}.git" "$work/large-${item#*:}.git"
done
testdir=evals/results/2026-12-13-projects
ANTI_SLOP_AST=1 python3 -I "$testdir/check.py" "$work" > "$work/projects.json"
python3 -I "$testdir/check.py" "$work" --reversals > "$work/reversals.json"
```

[The offline runner](check.py) verifies the first parent, the changed test path, both source identities and the labelled lines. It reads raw Git objects without checking out or running the external programs. Exit 2 means missing data or tools. Check unsupported counts on every run. Results contain IDs, counts, rules and locations. Use the commit IDs in the manifest to inspect the upstream sources and their licenses.

## Can the tool retrieve a test for a reversal?

The second command simulates restoring each old file in full, with the corresponding fix as the starting revision. This gives the reviewer the history including the correction. It looks for the earlier change and a test edited with it. The opposite file order acts as a control.

Initially the reviewer suggested 44 tests and retrieved the labelled test and commit 43 times. After examining ambiguous paths and improving test selection, it suggested 47 and matched 46. One Vite change pointed to another test and one Vue change had a tie. The opposite order produced zero suggestions. All 48 history searches had limited depth. These numbers measure retrieval on known reversals only. They give no credit toward detecting new defects.
