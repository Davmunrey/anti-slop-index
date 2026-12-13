# Check 164 tasks in six languages

[HumanEvalPack](https://github.com/bigcode-project/octopack/tree/e17a8f6470264286bc6a52eb8263582083bf3bf6/evaluation/create/humaneval-x/data) pairs deliberately altered solutions with reference versions. The same 164 tasks appear in six languages, giving 984 pairs. Keep all translations of a task together when reserving cases for future evaluations. Treat these public examples separately from [historical fixes](../2026-12-13-review-trial/).

## What the scanner found

With the scanner at [7f41bfb](https://github.com/Davmunrey/anti-slop-index/commit/7f41bfbbfea5e765f9d0050c3fedd5a0e35f040b), **five pairs produced a candidate finding**. No pair qualified through advice alone. These counts measure the location of review signals. A warning on the right line can have the wrong cause. Determining recall would require verifying that each warning explains the defect.

| Language | Checked | Unsupported | No original line | Original edit flagged | Reference edit flagged | Reference flagged anywhere | Candidates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Python | 164 | 0 | 5 | 5 | 3 | 11 | 2 |
| JavaScript | 162 | 2 | 13 | 3 | 0 | 162 | 3 |
| Java | 164 | 0 | 13 | 0 | 0 | 1 | 0 |
| Go | 162 | 2 | 13 | 0 | 0 | 0 | 0 |
| Rust | 164 | 0 | 17 | 0 | 0 | 0 | 0 |
| C++ | 161 | 3 | 15 | 0 | 0 | 0 | 0 |
| Total | 977 | 7 | 76 | 8 | 3 | 174 | 5 |

Ruff flagged unused variables in Python tasks 22 and 106. Oxlint flagged comparisons in JavaScript tasks 26 and 138 and loop direction in 163. Every checked JavaScript reference also drew an unused binding warning outside the edit. The samples declare functions without their callers. Treat the full-file count as a measure of noise in this setup.

A candidate needs a finding or suggestion on a changed line of the original. The corresponding rule must disappear from the entire reference and its changed lines must have no signals. A finding takes precedence over advice in the count. Pure additions to the reference have no target line on the original. They remain in the checked count. Each pair counts once per column.

## Repeat the comparison

Use Python 3.9+ with Ruff 0.17.7 and ast-grep-py 0.51.4 installed in a virtual environment. Put Oxlint 1.97.0 on the trusted PATH. Run the following from the Anti-Slop root. The first three commands fetch a separate checkout with the six JSONL files.

```sh
work=$(mktemp -d)
git clone --no-checkout https://github.com/bigcode-project/octopack.git "$work/octopack"
git -C "$work/octopack" -c core.autocrlf=false checkout e17a8f6470264286bc6a52eb8263582083bf3bf6 -- 'evaluation/create/humaneval-x/data/*/data/humanevalpack.jsonl'
ANTI_SLOP_AST=1 python3 -I evals/results/2026-12-13-humanevalpack/check.py "$work/octopack" > "$work/results.json"
python3 -I -c 'import json, sys; print(json.load(sys.stdin)["languages"])' < "$work/results.json"
```

[The offline runner](check.py) verifies the SHA-256 digest and task IDs of all six files before scanning. It combines each declaration with the original and reference bodies. Go also needs the supplied imports and a package name. It reads no project configuration and never executes the solutions or bundled tests. The output lists task IDs, bug categories, rule IDs and line numbers. Look under `languages`, `by_bug_type` and `cases`.

Exit 2 indicates unavailable tooling or invalid input. A partial report can include unavailable pairs. Exit 0 means the comparison ran. Inspect unsupported counts for syntax errors, limited checks and missing parse results. A checked pair means both samples received their language checks. Those checks vary by language and cannot establish behavioral equivalence.

The external data stays in its own checkout. See the [OctoPack license notes](https://github.com/bigcode-project/octopack/blob/e17a8f6470264286bc6a52eb8263582083bf3bf6/README.md#licenses) and [MIT license](https://github.com/bigcode-project/octopack/blob/e17a8f6470264286bc6a52eb8263582083bf3bf6/LICENSE).

## Compare the expanded boundary checks

The expanded checks still yielded five candidate findings and no candidates from advice alone. Python reference edits with signals rose from three to four. The extra suggestion in Python task 21 concerns a range that can be zero if the input numbers are all equal. Check the task's input contract before interpreting it. The comparison counts it against the reference and gives it no detection credit. The other five languages kept the same counts.

Open [Review evidence](https://github.com/Davmunrey/anti-slop-index/actions/workflows/review-evidence.yml) for the latest per-language table. Its artifact contains an external report, the separate Python boundary report and a [catalog of public sources](../../../examples/maintenance/source-catalog.md). The workflow publishes no task bodies.

## Repeating calls

The five candidate findings remained unchanged. In Go task 76 the original repeats the arguments (2, 2). The correction progresses for that input. For (0, 2) the corrected function still calls itself with the same arguments. The scanner therefore reports a suggestion on each side and awards no credit. Whether zero is a valid input depends on the caller's contract.
