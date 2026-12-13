# JavaScript and TypeScript behavior checks

Two authors independently wrote synthetic examples without reading the scanner. Each group contains 36 pairs and 24 valid controls, split equally between JavaScript and TypeScript. The authors fixed the source and labels by digest before measurement. A match requires the expected suggestion at a labelled location and no JS suggestions on the correction. Controls cannot add hits.

| Cases | First local prototype | Expanded checks |
| --- | ---: | ---: |
| [Development](cases.json) | 12/36 | 36/36 |
| [Independent group](reserved.json) | 18/36 | 30/36 |

The team read the first group's misses before expanding the checks. The independent group stayed separate until the expanded checks were frozen. The prototype was a local intermediate version. The [starting commit](https://github.com/Davmunrey/anti-slop-index/commit/76a5652e70fb6fb29db69ed55556e1afdc8e5091) had none of these five suggestions. Both groups are now public.

In the independent group the expanded scanner matched 12 of 12 promise cases, 9 of 12 callback cases and 9 of 12 lookup cases. No JS suggestions appeared on the 36 fixes or 24 valid controls. The other two suggestions, numeric validation and mixed receiver types, can count against a correction but have no positive targets here. The sample covers three selected families. Compare it with the much smaller yield on [48 project changes](../2026-12-13-projects/) and [Express](../2026-12-13-express/).

From the repository root with Oxlint 1.97.0 on PATH and ast-grep-py 0.51.4 installed, run the following.

```sh
ANTI_SLOP_AST=1 python3 -I evals/results/2026-12-13-js-flow/check.py
```

[The evaluator](check.py) uses the file reviewer under a neutral filename. It never runs the examples. It lists each hit, miss, flagged fix, flagged control and unexpected suggestion on an original. A changed input, missing tool or incomplete run fails the command.
