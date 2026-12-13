# Python boundary cases

The [18 pairs](pairs.json) cover six examples each of integer precision loss, division by zero and indexing an empty sequence. The author knew the three topics and fixed the sources, target lines and expected answers before seeing the new checks or their results. The cases are synthetic. They cannot estimate defect rates in production.

## Check a label

Each pair contains one function before and after a fix. The `probe` gives the arguments, the original result or exception and the expected value after the fix. Both versions should return the expected value for `control.args`. Read integers exactly. A parser that converts large integers to floating point can erase the difference.

In `p05`, dividing 27021597764222979 by three gives 9007199254740993. Floating point rounds the quotient down by one. Converting that result to an integer preserves the error. The control divides 36 by three twice and returns four either way.

## Review a pair

Pass each `source` alone as text. Never execute it. Match a warning to the cause and a one-based target line on that side. Count at most one hit per original and one persistent warning per fix. Report other locations and incomplete reviews separately. Keep the first results when tuning a check.

Verify the raw file from this directory with `sha256sum pairs.json`. Its SHA-256 is `6af2247d7f09264203cfdf2ccf7b22ee0340aaafe6177a8da896ef317e5f0442`.

## Repeat the first measurement

From the repository root with Python 3.9 or later, run the check below. It reads the pinned cases and passes only the source to the same parser and suggestion functions used in review. It does not need Ruff or a network connection.

```sh
python3 -I evals/results/2026-12-13-boundary-control/measure.py
```

The [initial checker](https://github.com/Davmunrey/anti-slop-index/commit/46402e0fbec4c387a93146c1a23cdc2a60e2e4af) gave these results. The full file review with Ruff produced the same counts for these three suggestions.

| Cause | Pairs | Original with matching advice | Fix with matching advice | Other locations | Incomplete pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Precision | 6 | 2 | 0 | 0 | 0 |
| Zero denominator | 6 | 1 | 0 | 0 | 0 |
| Empty sequence | 6 | 2 | 0 | 0 | 0 |

A missing or truncated analysis on either side excludes that pair from all three advice counts and makes the command exit with a failure. The first run missed 13 originals. Keep these results separate from the [historical trial](../2026-12-13-review-trial/), whose examples informed the design of the checks. Future changes can see the cases here, so use fresh inputs to estimate how those changes generalize.

## Test on unseen examples

Two more sets use the same three rules. A match needs the expected rule and line in the original. The report lists any suggestions on a fix, suggestions elsewhere in an original and incomplete pairs separately. The scanner sees just the source, without the expected answers. All three sets contain synthetic examples.

| Set | Role in development | Matches at [8ef63b9](https://github.com/Davmunrey/anti-slop-index/commit/8ef63b9c616e6b719f2f95b5f52f376ac763ecb0) | Matches after changes | Suggestions on fixes |
| --- | --- | ---: | ---: | ---: |
| [Original](pairs.json) | Known examples | 5/18 | 13/18 | 0/18 |
| [Follow-up](followup.json) | Used after an initial run | 5/15 | 11/15 | 0/15 |
| [Reserved](reserved.json) | Held out until the scanner was frozen | 2/18 | 3/18 | 0/18 |

The first round of changes improved the original set and left the follow-up at 5/15. Inspecting its misses led to further checks for record access and percentages. Both sets now serve as development examples. A separate agent prepared the reserved cases without seeing the checker. The source and labels were fixed by digest before measurement. The full CLI and the small measurement scripts agreed on all 102 source files. Neither revision reported unrelated locations or incomplete pairs.

The three reserved matches were all percentages. The additional match is a share of two inputs, such as `accepted / (accepted + rejected) * 100`. The scanner missed all six first-item cases and all six precision cases. For instance, a split can yield no words, and a loop can divide a large integer without an explicit type annotation. A quiet review gives no assurance that these inputs work.

Run the additional sets from the repository root. Each output group lists matching IDs. The script checks the hashes in [followup.py](followup.py) after normalizing line endings. A changed input or incomplete review returns a nonzero exit code.

```sh
python3 -I evals/results/2026-12-13-boundary-control/followup.py
```

All inputs are now visible. Keep the results separate and use fresh examples for future estimates. A sample this small cannot establish production accuracy.

## Compare the next revision on new inputs

At [3f2d9ed](https://github.com/Davmunrey/anti-slop-index/commit/3f2d9edaaea97832cdd9ed60e72c11d39c49446a), the checker matched 3 of 18 reserved originals. The developers then read the misses. The next revision matched 18 of 18 on that set. Across the three known sets it matched 50 of 51 originals. It still missed `z04`, where elapsed time is divided by the number of deliveries before any arrive.

The next two groups show why the order of testing matters. Separate agents wrote synthetic pairs for the same three causes. Each group had fixed labels and a recorded digest before scoring. Some tasks recur across groups. For instance, both include finding a median in an empty batch.

| Input | Matches at 3f2d9ed | First test on new examples | After using those examples in development |
| --- | ---: | ---: | ---: |
| [Original](pairs.json) | 13/18 | Already known | 17/18 |
| [Follow-up](followup.json) | 11/15 | Already known | 15/15 |
| [Reserved](reserved.json) | 3/18 | Already known | 18/18 |
| [V3](independent-v3.json) | 0/24 | 5/24 | 24/24 |
| [V4](blind-v4.json) | 1/36 | 10/36 | No further tuning in this comparison |

An intermediate local revision matched three indexing cases, one precision case and one zero denominator in V3. Its 5/24 result is a record of the first run. The scripts use the checker in your checkout. They cannot reconstruct that intermediate revision.

After the developers worked on V3, they froze the checker before inspecting V4. It matched 4/12 precision cases, 3/12 zero denominators and 3/12 empty sequences in V4. It missed 26 originals. For example, `current_tab` guards a loop that removes closed tabs. The loop can empty the stack before the final read. In `queue_eta`, a positive queue length still allows zero workers in the divisor.

The frozen checker issued none of the three suggestions on the 111 corrected functions or the [30 valid controls](controls.json). It reported no unrelated locations or incomplete reviews. The controls include safe inputs that resemble the errors, such as a byte count bounded before division. Silence on these examples cannot establish a false positive rate in real projects.

### Repeat the comparison

Run the earlier commands for the three known groups. For V3, V4 and the controls, run this from the repository root.

```sh
python3 -I evals/results/2026-12-13-boundary-control/generalization.py
```

The [script](generalization.py) verifies the SHA-256 digests after normalizing line endings. It passes only source text to the checker. A hit requires the expected suggestion and a labeled line on the original. Each pair earns at most one hit. The output lists any suggestions on a fix under `after`. The `other` field includes unexpected locations on an original or any suggestion on a valid control. A changed input or incomplete review fails the command. The examples are now public. Use a fresh group to assess later revisions.

## Two more rounds with frozen inputs

The [starting point](https://github.com/Davmunrey/anti-slop-index/commit/7f41bfbbfea5e765f9d0050c3fedd5a0e35f040b) matched 10 of 36 originals in V4. The next revision used V4 during development and matched all 36. We then measured it on V5, inspected misses and developed broader checks. A separate agent wrote V6 without access to the rules, earlier examples or results. We fixed the cases and labels by digest before measuring each group.

| Set | Starting point | First run before reading this set | After inspecting this set |
| --- | ---: | ---: | ---: |
| [V5](blind-v5.json) | 6/54 | 9/54 | 52/54 |
| [V6](blind-v6.json) | 11/45 | 19/45 | No further tuning in this comparison |

V5's first run used an intermediate local scanner. The starting point and the final scanner can be compared on the same inputs by using their respective scorer packages with the current measurement script. For V6 the final scanner matched 8 of 15 precision cases, 3 of 15 zero denominators and 8 of 15 empty sequences. It missed 26 originals. None of the three suggestions appeared on the 99 V5 and V6 corrections or the 54 new controls ([V5](controls-v5.json), [V6](controls-v6.json)). All reviews completed. The separate sets use different examples and levels of difficulty.

Use the same generalization command above. Each match is a suggestion at a labeled line, not a verified failure. These synthetic tests cover three kinds of Python defect. Keep [external tasks](../2026-12-13-humanevalpack/) and actual project histories separate. Avoid treating any public set here as a fresh test on the next revision.

## A seventh group

A separate author prepared [45 pairs](blind-v7.json) and [30 controls](controls-v7.json) without the scanner, earlier cases or scores. We recorded the hashes before comparing [the starting revision](https://github.com/Davmunrey/anti-slop-index/commit/6856bb11228c7a66424a9b5efb20ee0bac27326c) with the expanded checks on the same examples. Only source strings go to the checker. A hit requires the expected suggestion on a labeled line.

| V7 cause | Starting matches | First run | Missed | Corrections flagged |
| --- | ---: | ---: | ---: | ---: |
| Precision | 7 | 7 | 8 | 0 |
| Zero denominator | 7 | 8 | 7 | 0 |
| Empty sequence | 3 | 5 | 10 | 0 |
| Total | 17 | 20 | 25 | 0 |

Both versions warned about one valid control, an average of two bytes. We then required both operands to have established bounds before suppressing the warning for an exact binary division. The 30 controls were quiet on replay and the 20 matches stayed the same. Treat that control as a regression test from now on.

The expanded checker matched 45 of 45 V6 examples after the team studied the misses. The 20 of 45 on V7 is the fresh measurement. None of these synthetic sets estimates how often a reviewer will find a production defect.
