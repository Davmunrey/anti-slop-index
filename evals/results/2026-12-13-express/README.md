# Review 27 Express corrections

We compared all [BugsJS Express](https://github.com/BugsJS/express) pairs from the [dataset](https://github.com/BugsJS/bug-dataset/tree/7abbad3e4df12cd5294110bb5db11b7d5bc758a6/Projects/Express). Each pair uses the JavaScript file changed between `Bug-N` and `Bug-N-fix`. Task 12 also changes package.json. Task 14 only adds lines and has no target on the original. All 27 remain in the denominator.

The [previous scanner](https://github.com/Davmunrey/anti-slop-index/commit/76a5652e70fb6fb29db69ed55556e1afdc8e5091) had zero candidates. We inspected the changes during development. The new scanner suggests a test at a changed line in [task 20](https://github.com/BugsJS/express/compare/Bug-20...Bug-20-fix). A list can reach a string operation. The correction handles the list separately. An additional suggestion in task 25 falls on an unchanged line and receives no credit. None of the 27 produced a qualifying blocking finding. Four fixes still have signals on edited lines.

## Repeat locally

Use Git with `--no-lazy-fetch`, Python 3.9+, Oxlint 1.97.0 and ast-grep-py 0.51.4. From the project root run the following.

```sh
work=$(mktemp -d)
git clone --bare https://github.com/BugsJS/express.git "$work/express.git"
ANTI_SLOP_AST=1 python3 -I evals/results/2026-12-13-express/check.py "$work/express.git" > "$work/express.json"
```

[The runner](check.py) verifies digests of the tag inventory, the source bytes and the line alignment. Files 3 and 20 need Git for alignment because they exceed the local diff line limit. The [same comparison as HumanEvalPack](../2026-12-13-humanevalpack/) requires a signal on an edited original line, its absence throughout the correction and no signals on edited corrected lines. Inputs stay in Git. The checker never runs the external source or the tests. Exit 2 indicates unavailable inputs, missing tools or incomplete coverage.
