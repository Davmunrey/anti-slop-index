# When a number comes back as text

A checkout function promises a number but returns `"99"`. Removing the quotes fixes it. [The runner](check.py) sends both versions to the same static verifier and checks the rule and exact line. It never runs the examples.

The first eight pairs return a literal in Python, Go, C, C++, TypeScript, Java, C# and Rust. Four more assign the string to a local variable before returning it in Python, Go, C++ and TypeScript. Three more call a helper in Python, C++ and TypeScript. Eight separate controls include nested functions, a pointer return, a union and a comment. The 23 clean cases include all 15 corrections.

| Verifier | Direct matches | Local variable matches | Helper matches | Clean cases flagged |
| --- | --- | --- | --- | --- |
| v0.11.0 | 0/8 | 0/4 | 0/3 | 0/23 |
| Literal and local checks | 8/8 | 4/4 | 0/3 | 0/23 |
| With helper lookup | 8/8 | 4/4 | 3/3 | 0/23 |

The verifier found 15/15 original mismatches with helper lookup enabled. Only `TYPE001` on the expected line counts. Each helper call must link to its definition. We corrected the Python helper's expected line from 5 (function declaration) to 6 (return statement). The original samples and corrections are unchanged. Unexpected findings, flagged controls or missing checks fail the run.

GCC and G++ 14.2 rejected the direct C and C++ originals with `-fsyntax-only` and accepted the corrections. We wrote these small examples to reproduce a known gap. They tell us little about performance on unfamiliar projects.

## Separate probes

Three clean cases use a parameter or namespace to hide another function with the same name. An extra C++ example returns a lambda from a helper. Calling it produces text where a number is required. G++ 14.2 rejected the original with `-std=c++17 -fsyntax-only` and accepted both its correction and the namespace control. Version 0.11.0 missed the lambda mismatch. The current verifier reports it on line 2 and links the helper on line 1. Both versions accepted the correction and all three clean controls. The runner reports these probes separately to keep the original set comparable.

## Run both versions

Run from the repository root with Python 3.12 and npm. The old version needs its Git tag. The commands install optional tools in a temporary directory.

```sh
sample=evals/results/2026-12-13-multilingual
temp=$(mktemp -d)
python3 -m pip install --only-binary=:all: --no-deps --target "$temp/tools" ruff==0.17.7 ast-grep-py==0.51.4
npm install --prefix "$temp/lint" --ignore-scripts --no-audit --no-fund oxlint@1.97.0
export PATH="$temp/tools/bin:$temp/lint/node_modules/.bin:$PATH"
mkdir -p "$temp/old/$sample"
git archive v0.11.0 scorer | tar -xf - -C "$temp/old"
cp "$sample/check.py" "$temp/old/$sample/"
python3 "$temp/old/$sample/check.py" --baseline
PYTHONPATH="$temp/tools" ANTI_SLOP_AST=1 python3 "$sample/check.py"
python3 "$sample/test_reviewbench.py"
```

## Export one local review

[The adapter](reviewbench.py) writes [ReviewBench judging input](https://github.com/review-bench/ReviewBench/blob/main/docs/JUDGING_INPUT.md) to standard output. Run it from a trusted copy of Anti-Slop. Supply a frozen head snapshot, a trusted `pr.json` with the matching repository URL, PR number and commit IDs, and a NUL-terminated list of changed files present at head. Generate the list separately in the trusted mirror using `git diff --name-only -z --diff-filter=ACMRT BASE...HEAD` with the actual commit IDs.

```sh
PYTHONPATH="$temp/tools" ANTI_SLOP_AST=1 python3 "$sample/reviewbench.py" \
  --repo /work/repo --pr /work/pr/pr.json --paths /work/pr/paths.z > findings.json
```

The adapter trusts the caller to match the snapshot to the commits. It never calls Git, runs project code, reads labels or contacts a judge. It rejects symlinks, missing files, empty lists and incomplete reviews. Use the output only on exit zero. The counts on standard error include files with limited checks. Categories can overlap.

This measures the local verifier on whole changed files. Findings can predate the change. It omits advisories, deleted paths, unchanged neighbors and GitHub context. We tested the adapter on local fixtures and our own release files. We have no ReviewBench score.
