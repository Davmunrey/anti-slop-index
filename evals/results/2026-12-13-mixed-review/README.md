# Review a renewal reminder across nine languages

A subscription service sends reminders one to three days before renewal. A customer who opted out or cancelled must receive none. This [synthetic change](check.py) includes a worker, two clients, five implementations of the date window, a query and a retry path. Each snippet has a proposed fix. The authors knew the checks when they wrote the examples.

From the repository root, run the replay with Python 3.9 or later.

```sh
python3 -I evals/results/2026-12-13-mixed-review/check.py
```

With the standard library alone, expect three contract matches and one SQL suggestion. Six rows say `not checked` because those comparisons need the optional parser. For the full set, install the same parser used in CI in a virtual environment and request those checks.

```sh
python3 -m pip install --only-binary=:all: ast-grep-py==0.51.4
ANTI_SLOP_AST=1 python3 -I evals/results/2026-12-13-mixed-review/check.py
```

## Read each kind of evidence

| Files | Evidence in the original | What the correction changes |
| --- | --- | --- |
| Python, JavaScript, TypeScript | Each file gets seven labeled inputs. The worker sends on day zero, the preview skips day three and the queue ignores an opt-out. | Each fix satisfies all seven examples. |
| Java, Go, PHP | `RANGE002` marks a date check that accepts every integer. | Join both bounds with AND. |
| C#, Rust | `RANGE001` marks a rejection condition that no integer satisfies. | Reject dates outside either bound with OR. |
| SQL | `QUALITY006` suggests reviewing an equality comparison with NULL. This advice does not block a PR. | Use `IS NULL` to select subscriptions without a cancellation date. |
| Go retry path | The guard admits days one and two. It silently drops day three. | Change the upper bound to include day three. Both versions have reachable branches. |

**The retry path is a known miss.** The integer check can prove a guard is constant. It cannot infer the intended reminder window. A clean date check also says nothing about consent or cancellation.

`matched` requires exactly one signal of the expected kind, rule and line on the original, the expected case number for a contract and no signals on its correction. Exit 0 means the selected checks reproduced this baseline, including the documented gap when the parser runs. Exit 1 means a result changed. Exit 2 means a requested check was unavailable.

The replay calls `business.parse` and `business.apply` for the three contracts and `verify.review_bytes` for the other snippets. It does not execute submitted code, query a database, run external linters or trace calls between services. These familiar examples demonstrate scope. They cannot establish production accuracy or rank tools.
