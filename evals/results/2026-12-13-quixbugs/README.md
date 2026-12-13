# Check 40 algorithms in Python and Java

[QuixBugs](https://github.com/jkoppel/QuixBugs/tree/4257f44b0ff1181dedaedee6a447e133219fcebf) supplies 40 tasks with original and corrected versions in both languages. These 80 pairs share 40 underlying algorithms. Keep both versions and both languages together when reserving tasks for future reviews.

## Repeat the comparison

Use Python 3.9+ with Ruff 0.17.7 and ast-grep-py 0.51.4 in a virtual environment. Put Ruff and a Git version that supports `--no-lazy-fetch` on your trusted PATH. Start in the Anti-Slop root. Fetch the external Git objects once, or use an existing local clone that contains the pinned revision.

```sh
work=$(mktemp -d)
git clone --no-checkout https://github.com/jkoppel/QuixBugs.git "$work/quix"
ANTI_SLOP_AST=1 python3 -I evals/results/2026-12-13-quixbugs/check.py "$work/quix" > "$work/quix.json"
python3 -I -c 'import json, sys; print(json.load(sys.stdin)["languages"])' < "$work/quix.json"
```

[The offline runner](check.py) reads Git objects directly. It selects the algorithm names from the corrected Java directory and requires all four source files per name. It verifies the ordered paths, object IDs, sizes and contents with SHA-256 before scanning. It ignores working tree edits, compiled classes, tests and extra algorithms. It never imports, compiles or runs the external programs.

## Interpret the results

The runner uses [the same paired comparison as HumanEvalPack](../2026-12-13-humanevalpack/). It gives the scanner one file at a time under a neutral filename. Look under `languages` for totals and `cases` for task names, Git blob IDs, paths and rule locations. An unavailable tool or invalid input causes exit 2. Check the unsupported count even after exit 0.

A candidate requires a signal on an edited line in the original, no occurrence of that rule anywhere in the correction and no signals on the corrected lines. Findings and suggestions have separate counts. Read the actual diff before attributing a warning to the defect. Whole-file edits can include package names, comments and formatting. Aggregate counts alone cannot show whether a warning diagnoses the algorithm.

The samples stay in the local clone. See the upstream [license](https://github.com/jkoppel/QuixBugs/blob/4257f44b0ff1181dedaedee6a447e133219fcebf/LICENSE) and [notes on the original challenge](https://github.com/jkoppel/QuixBugs/blob/4257f44b0ff1181dedaedee6a447e133219fcebf/legal_notes.txt).

## First progress checks

The [previous reviewer](https://github.com/Davmunrey/anti-slop-index/commit/6856bb11228c7a66424a9b5efb20ee0bac27326c) gave no candidates. We inspected these examples during development. The new checks suggest a test on 3 of 40 Python originals and 2 of 40 Java originals. They cover four distinct algorithms. All 80 pairs were readable. The corrected lines produced zero signals. Two Python corrections still have unrelated linter findings elsewhere.

| Task | Language | What to check |
| --- | --- | --- |
| GCD | Java and Python | The arguments 1 and 2 recur unchanged because 1 modulo 2 is 1. |
| FIND_IN_SORTED | Java | Search a single zero for 1 with bounds 0 and 1. The next interval has the same bounds. |
| FIND_FIRST_IN_SORTED | Python | Search a single 1 for 0. The inclusive guard permits equal bounds and the next iteration repeats. |
| BITCOUNT | Python | At input 1 the update flips no bits. The counter keeps growing while the loop condition stays true. |

All five signals are suggestions. The scanner missed the other 75 edits. This comparison checks source locations and does not execute the algorithms.
