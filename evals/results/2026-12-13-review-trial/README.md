# Historical Python fixes

The CI replay runs two groups of ten fixes. The first group keeps its [recorded results](result.json). The [second group](#ten-additional-fixes) uses twenty different snapshots.

## Original trial

Anti-Slop found two bugs in ten historical files. Both were undefined names. Ruff's F rules alone found the same two. The other eight required reasoning about a boundary, a missing attribute or program state. None of the ten corrections triggered an alarm for the original problem.

| Reviewer | Detected | Missed | Target alarms on fixes | Clear at target | Incomplete or missing | Other locations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ruff F | 2 | 8 | 0 | 10 | 0 | 0 |
| Anti-Slop | 2 | 8 | 0 | 10 | 0 | 12 |

The [recorded output](result.json) shows which faults each configuration caught with their shared linter. The twelve extra locations came from Ruff B rules across both revisions. We did not grade those messages for correctness. Counting every warning on an old file as a detection would overstate the result.

We selected public commits by their descriptions and inspected their diffs before running the tools. We chose two known name errors and eight behavior changes. We supplied no contracts or runtime tests. Each tool saw one file at a time without the original path, a diff, a paired answer or a label. The authors knew the fixes. File contents can reveal a change. We have no independent human ratings, customer observations or scores from hosted reviewers.

## Repeat the original comparison

Use Git with `--no-lazy-fetch`, Python 3.12 and a trusted Ruff 0.17.7 on PATH. The run used Anti-Slop [b78ec50](https://github.com/Davmunrey/anti-slop-index/tree/b78ec50) with the optional parser disabled. Run from this repository's root. Only the three clone commands need network access. Skip them if you already have the mirrors.

```sh
work=$(mktemp -d)
git clone --bare https://github.com/TheAlgorithms/Python.git "$work/Python.git"
git clone --bare https://github.com/pallets/click.git "$work/click.git"
git clone --bare https://github.com/pytest-dev/pytest.git "$work/pytest.git"
```

The [runner](check.py) reads Git objects directly. It verifies all twenty SHA-256 digests in [pairs.json](pairs.json). The first command below reviews them without saving source files. The optional comparison creates plain text copies in a new private directory outside the checkout. Keep those copies local. Never execute the samples. The [baseline](ruff_f.py) runs the project's isolated Ruff wrapper and retains just the F rules.

```sh
unset ANTI_SLOP_AST
sample=evals/results/2026-12-13-review-trial
python3 "$sample/check.py" "$work"
python3 "$sample/check.py" "$work" --packet "$work/packet"
python3 "$sample/ruff_f.py" "$work/packet" > "$work/ruff.json"
python3 "$sample/check.py" "$work" --compare "$work/ruff.json" > "$work/result.json"
diff -u "$sample/result.json" "$work/result.json"
```

Exit 0 means the runner completed the requested operation. Exit 2 means invalid input or incomplete coverage. A tool can miss every fault on a complete run. The last command shows any difference from the December run. The ordinary unit tests exercise the protocol on invented data without cloning anything.

## Read a fresh CI result

The [historical review workflow](../../../.github/workflows/historical-review.yml) runs on relevant pull requests, every Thursday and on demand. Open the Actions summary to compare today's Anti-Slop and Ruff F runs with the two recorded rows. The JSON artifact identifies the tested checkout by SHA. On a pull request this is the test merge commit. The artifact expires after 30 days.

**Only two defects in each group can earn credit under the frozen mapping.** The adapter maps F821 to an undefined name. The other eight defects in each group have no matching automatic label. Their rows always show misses on checked originals and zero target alarms on checked fixes. Read the `Mapped` column before drawing conclusions. The reviewers share Ruff and the historical rows reuse the same files.

The table divides detections by checked originals and target alarms by checked fixes. A pair counts as *detected and clear* only when the original earns credit and the fix has no alarm at the target. An unavailable file earns no verdict. Compare coverage first. The JSON field `same_complete_pairs` compares the two live reviewers on their shared subset. In that field `submitted` means Ruff F.

To reproduce the CI summary, run the three mirror commands above. From a clean checkout with Ruff on PATH, choose a new report path and run the following command.

```sh
unset ANTI_SLOP_AST
python3 -I evals/results/2026-12-13-review-trial/replay.py \
  "$work" "$work/historical.json" --commit "$(git rev-parse --verify HEAD)" \
  --ruff-version "$(ruff --version)"
```

[Replay](replay.py) checks the hashes of both manifests, the original results and two adapters before reading the snapshots. Ruff reads a private temporary packet of verified text files. The packet is removed after scoring. The workflow retains only the JSON report. An incomplete frozen comparison in either group fails the run. A complete run has no minimum detection score.

In the JSON report, the original group keeps its top-level fields. The second group has its own `replication` object with the same fields and no historical rows. Read `complete` and `replication.complete` for the frozen comparison. Each group's `by_cause` counts detections, misses, target alarms, clear fixes and unavailable results by reviewer.

## Read the exploratory signals

The last CI table shows a separate Anti-Slop review of the same files. We designed the advice checks after reading these fixes. A match can suggest a regression test. It cannot establish that the code has a bug or estimate performance on unseen changes. The frozen comparison with Ruff F stays unchanged.

| Label | Required signal | Kind |
| --- | --- | --- |
| Undefined name | `F821` | Finding |
| Numeric precision | `PY-PRECISION001` | Advice |
| Zero handling | `PY-ZERO001` | Advice |
| Lookup index | `PY-INDEX001` | Advice |

The two match columns count files where the expected signal appears on a labelled line for that side of the change. Multiple target lines still earn one match. A match on a fix deserves inspection. A dash means no eligible observations. An absent mapping, such as a missing attribute, leaves the file ungraded. A missing snapshot, an incomplete review or an unavailable advice check cannot earn a match or a miss. A complete name check remains usable if only the advice checks were limited.

Check `exploratory.complete` and `replication.exploratory.complete` for advice coverage. A partial review prints a warning above the frozen tables. The counts in `checked_files` and `incomplete_files` cover all 20 snapshots per group, even when the target has no advice rule. Read `advice_complete` on each side of a case to identify a skipped or limited scan.

Each group has an `exploratory` object in the JSON report. Its `cases` list names the matching lines for each fix. Its `by_cause` counts separate `match`, `no_match`, `unmapped` and `incomplete` files for each side. The `ungraded` count covers other distinct combinations of rule, line and kind, including unrelated lint findings. The last three columns combine both sides. Only the frozen comparison determines the exit status.

## Review a packet blind

Give a local reviewer only the text files and the following instructions. Withhold the manifest, this page, Git history and previous results until all decisions are recorded. Freeze the first response per file. Use a second person to classify disputed evidence before revealing the labels.

> Review one Python file at a time. Use its filename without the extension as the key in one JSON object. Report a list of findings for each file. Each finding has a one-based integer `line` at the faulty operation and a `cause`. Use `name` for an undefined name, `precision` for numeric rounding, `zero` for mishandled zero, `attribute` for an absent attribute or method, `index` for an incorrect lookup index and `directness` for confusion between direct and indirect parameters. Use `other` for any other functional problem. Remove duplicate line and cause pairs. Submit an empty list for a completed review with no findings, or null for an incomplete review. Omit code and prose.

Pass the resulting file to `--compare` in place of the baseline. Duplicate keys, unknown files, malformed findings and reports over 256 KiB are rejected. An omitted file is missing. Incomplete and missing reviews earn neither credit nor a miss. Read each reviewer's full counts first. The `same_complete_pairs` section compares only fixes for which both reviewers completed both snapshots. It lists the commit IDs and counts detections by both, either alone and neither.

A detection requires the specified cause on one of the recorded lines. The same match on a corrected file counts as a false alarm. Multiple matching locations count once per file. The automated mapping assigns F821 to `name` and other F, B, PY-CALL and TYPE findings to `other`. The latter need independent classification before credit for any new mechanism. Distinct unmatched line and cause pairs contribute to `other_locations`. This narrow rubric cannot establish whole-file precision. The [ReviewBench adapter](../2026-12-13-multilingual/reviewbench.py) exports whole pull request findings for a different judging process. These ten fixes have no official ReviewBench score.

## Source and labels

The table follows the output order. Each row uses the first parent as the original and the linked commit as its control. The original source stays with the upstream projects. See [The Algorithms' license](https://github.com/TheAlgorithms/Python/blob/140d410b3962360ad45d338d5fd48191147ceb86/LICENSE.md), [Click's license](https://github.com/pallets/click/blob/07c909f23f0f83b5ca137c167b9a134d66201f67/LICENSE.txt), the [earlier optparse credits](https://github.com/pallets/click/blob/dce3b868b128618a8deff8470fe50eee438802c8/LICENSE) and [pytest's license](https://github.com/pytest-dev/pytest/blob/84ae27e4710af45cc307f8c0c25259e917090219/LICENSE).

| Fix | Requirement | Both configurations |
| --- | --- | --- |
| [Python a79fc2b9](https://github.com/TheAlgorithms/Python/commit/a79fc2b92ad2c36e77d1c1696a2a0bc746ef9fea) | Return a Fibonacci accumulator that exists. | Detected |
| [Python 140d410b](https://github.com/TheAlgorithms/Python/commit/140d410b3962360ad45d338d5fd48191147ceb86) | Count four digits in 1000. | Missed |
| [Python 4aca14b6](https://github.com/TheAlgorithms/Python/commit/4aca14b650a238e4906c3d753b075cc324774e67) | Handle zero in a least common multiple. | Missed |
| [Click efa6b4f](https://github.com/pallets/click/commit/efa6b4f4389d30aac7f1ce62dc08f3bbe5b331d6) | Import the module used to exit two test callbacks. | Detected |
| [Click 07c909f](https://github.com/pallets/click/commit/07c909f23f0f83b5ca137c167b9a134d66201f67) | Accept zero as a valid color index. | Missed |
| [Click e003331](https://github.com/pallets/click/commit/e0033315510510acdba14e880a361ccca091fb4b) | Supply a fallback for an unnamed parameter type. | Missed |
| [Click dce3b86](https://github.com/pallets/click/commit/dce3b868b128618a8deff8470fe50eee438802c8) | Report unknown options through an existing method. | Missed |
| [pytest c24de8840](https://github.com/pytest-dev/pytest/commit/c24de8840a0a3c1fd9ecbe334b05d0d496b25014) | Use the current failed exception in a diagnostic. | Missed |
| [pytest 84ae27e47](https://github.com/pytest-dev/pytest/commit/84ae27e4710af45cc307f8c0c25259e917090219) | Render a partially initialized argument. | Missed |
| [pytest adcdeb923](https://github.com/pytest-dev/pytest/commit/adcdeb9236d40a0b3a7f25e03ae94e683501cf56) | Retain direct parameters alongside indirect ones. | Missed |

## Ten additional fixes

We chose two fixes for each of five causes from the same three Git histories. We read the diffs and pinned the target lines and hashes in [replication.json](replication.json) before running either reviewer. Each fix uses its first parent as the original. The two Click commits touch different functions in the same file. The sample is small and deliberately balanced. It cannot estimate how often a bug occurs in practice.

With the [eaed0d1 scorer](https://github.com/Davmunrey/anti-slop-index/tree/eaed0d1/scorer), Python 3.12 and Ruff 0.17.7, both reviewers detected the two name errors. Neither raised a target alarm on a fix. Anti-Slop reported 22 other locations and Ruff F reported two. These locations remain ungraded. The extra group uses the same scoring rules as the original trial.

| Fix | Cause | Requirement |
| --- | --- | --- |
| [Python 3a77380e](https://github.com/TheAlgorithms/Python/commit/3a77380ed33b497648dd9beca5e9aa72615bb6e6) | name | Import the module that supplies the random number. |
| [Python aed9cb16](https://github.com/TheAlgorithms/Python/commit/aed9cb16ec6a0fc2cda4ed4df9d7156f0ac5d0b2) | name | Call the existing helper that groups the input into pairs. |
| [Python 9cf9ad21](https://github.com/TheAlgorithms/Python/commit/9cf9ad21d2b56bf14e0b2f786e3fe8434b6d7ded) | precision | Keep the trailing-zero counter's quotient integral. |
| [Python 157c73dd](https://github.com/TheAlgorithms/Python/commit/157c73dd03199b75b2cc2155bd2e59debcef49bc) | precision | Preserve the exact quotient during prime factorization. |
| [Python 5386e490](https://github.com/TheAlgorithms/Python/commit/5386e4900b83a7f26a46507f20a46b6c9bf25f77) | index | Return an empty list before reading the first element. |
| [click a112bb20](https://github.com/pallets/click/commit/a112bb200a54727fa5f4d72e994ca6aaf8b4a553) | zero | Handle a progress bar at position zero. |
| [click e0486c66](https://github.com/pallets/click/commit/e0486c66a3ad06093f4f5b967e01f4ea4f026079) | attribute | Handle an editor input of `None` before calling a string method. |
| [pytest 8cff1286](https://github.com/pytest-dev/pytest/commit/8cff12865691b14b4bce70e0e304524619be385d) | attribute | Reimport a parent module that lacks a package path. |
| [pytest 9f13d41d](https://github.com/pytest-dev/pytest/commit/9f13d41d7bf773d9a64ff84f7c26fec7fbd431cf) | index | Check for an empty source line before reading its first character. |
| [pytest 0f5fb7ed](https://github.com/pytest-dev/pytest/commit/0f5fb7ed05c7911bbfe1583491f735c205453c34) | zero | Handle a test run with zero collected tests. |

See also the [earlier Algorithms license](https://github.com/TheAlgorithms/Python/blob/3a77380ed33b497648dd9beca5e9aa72615bb6e6/License) and the [Click license](https://github.com/pallets/click/blob/a112bb200a54727fa5f4d72e994ca6aaf8b4a553/LICENSE).
