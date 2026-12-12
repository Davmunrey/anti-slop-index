# What a local review missed

We wrote twelve short pairs and ran the same verifier on both sides. Eight originals triggered a finding. None of the twelve corrected versions did. Four incorrect calculations passed without a warning.

This is a small, deliberately selected set. It includes examples chosen for rules we know the linters support. The labels come from the authors. There is no independent test set or comparison run against other services. Treat these numbers as a way to reproduce the limits of a static check. They do not predict how often a tool will find bugs in another repository.

## Reproduce the result

With Ruff 0.17.7 and Oxlint 1.97.0 on PATH, run `python3 check.py` from this folder. It sends strings to the same static verifier as the CLI. It never executes the sample code. [Inspect the pairs](check.py).

| Contract | Original | Correction |
| --- | --- | --- |
| Python name | F821 | — |
| Independent lists | B006 | — |
| Runtime quantity check | S101 | — |
| Remove dead import | F401 | — |
| No breakpoint | eslint(no-debugger) | — |
| No unused binding | eslint(no-unused-vars) | — |
| Valid TS syntax | invalid-syntax | — |
| Render plain text | react(no-danger) | — |
| Subtract the discount | — | — |
| Include the last day | — | — |
| Convert minutes to seconds | — | — |
| Include the threshold | — | — |

## The four missing tests

| Contract | Example | Expected result |
| --- | --- | --- |
| Subtract a discount | Price 1000 cents, discount 150 cents | 850 cents |
| Include the last day | Last day 3 | Days 1, 2 and 3 |
| Convert minutes | 2 minutes | 120 seconds |
| Include the threshold | Value 10, minimum 10 | True |

A reviewer needs an independent statement of the intended behavior. Copying the implementation into the expected result would also copy its mistake. Run a regression test with a known answer, then check a boundary and a failure path.
