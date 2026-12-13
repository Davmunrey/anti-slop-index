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
