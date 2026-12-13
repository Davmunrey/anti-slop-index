# What an expected result adds

A booking for seven people fills the last seven seats. Should it pass? Both `<` and `<=` are valid Python. An example that accepts 24 occupied seats plus seven new bookings at a capacity of 31 distinguishes the two.

| Pairs | Check | Originals flagged | Corrections flagged |
| --- | --- | --- | --- |
| Historical | Default | 8/12 | 0/12 |
| Historical | With examples | 12/12 | 0/12 |
| Additional | Default | 0/8 | 0/8 |
| Additional | With examples | 8/8 | 0/8 |

The [historical set](../2026-12-13-code-review/) keeps its original source pairs. The first eight use lint checks in both rows. For the other four, the second row adds one expected result each for a discount, the last day, time conversion and an inclusive threshold. The [eight additional pairs](controls.json) each have one example. Both sides of a pair receive the same inputs and expectation.

## Reproduce the comparison

Put Ruff 0.17.7 and Oxlint 1.97.0 on `PATH`. From the repository root, run

```sh
python3 evals/results/2026-12-13-business-examples/check.py
```

The [runner](check.py) calls the verifier in a temporary directory. It never executes the sample code. It checks exit codes, findings and example counts. A skipped example, incomplete check, missing `LOGIC001` or flagged correction fails the run.

These are small, hand-written regression tests with known answers. One example can catch a particular boundary error while missing others. The results measure these cases only. We did not compare other review tools.
