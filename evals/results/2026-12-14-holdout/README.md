# A frozen holdout of 58 fresh fixes

This set measures the reviewer on code nobody tuned it on. It holds 58 bug fixes with a regression test, from nine open-source projects that appear nowhere else in `evals/results`. Every fix was committed between 1 September 2025 and 30 November 2026, after the release of the open-weight models we test.

A separate agent collected the cases. The person who tunes the reviewer has not read them and should not read them. The [manifest](holdout.json) has the same fields as the [development pairs](../2026-12-13-projects/pairs.json). Its SHA-256 digest is `191c36615c6e0c9a653208c4eb46d8268072e007b2032df2c536ace346c094c6`, and the [runner](../2026-12-13-free-model/run.py) refuses the file if a byte changes.

## How the cases were chosen

For each project, the agent walked the default branch backward from the newest commit on or before 30 November 2026 and stopped at 1 September 2025. It took the first seven commits that met all five rules, so it could not pick easy cases.

1. The message or the pull request title says it fixes a bug. Reverts, releases, dependency bumps and changes to types, documentation, formatting or structure alone were skipped.
2. It changes exactly one production source file in the project's language. Test folders, documentation, examples, benchmarks, scripts, build tools, type tests and `.d.ts` or `.pyi` declarations do not count as production. Neither does urllib3's `dummyserver/`, the test server that its package excludes. A pydantic fix that touches its Rust core fails this rule.
3. It adds or changes a test file.
4. The production file changes by at most 40 lines and is under 2 MB.
5. The cause can be stated from the change and the test alone.

Each row pins the fix commit, its first parent, both Git blob IDs, the regression test and the lines of the old file where the defect lives. The cause is one sentence in the agent's own words. A script checked that no cause repeats six words in a row from its commit message or change.

| Project | Language | Commits read | Fixes taken |
| --- | --- | ---: | ---: |
| fastify/fastify | JavaScript | 39 | 7 |
| honojs/hono | TypeScript | 15 | 7 |
| colinhacks/zod | TypeScript | 18 | 7 |
| axios/axios | JavaScript | 71 | 7 |
| encode/httpx | Python | 19 | 0 |
| Textualize/rich | Python | 58 | 5 |
| python-attrs/attrs | Python | 178 | 4 |
| marshmallow-code/marshmallow | Python | 93 | 7 |
| pydantic/pydantic | Python | 128 | 7 |
| urllib3/urllib3 | Python | 114 | 7 |

That makes 28 JavaScript or TypeScript fixes and 30 Python fixes. The skip counts for each rule are in [selection.json](selection.json). httpx had no qualifying fix in the window. Rich and attrs ran out before seven. The first eight projects gave 44 fixes, short of the 50 that [HANDOFF](../../../HANDOFF.md) asks for, so pydantic and urllib3 were added under the same rules before any reviewer saw a case.

## What we will report

The setup was fixed on the development pairs before this set existed: `qwen3:14b` through Ollama on a free runner, the recall prompt, three samples at temperature 0.7, findings on changed lines only, and hunks sent as the pull request review sends them. Run the [benchmark workflow](../../../.github/workflows/free-model-bench.yml) with `set: holdout`, `product` ticked and those inputs.

The main figures are recall with the right cause and strict precision, with 95% intervals, by language. We read every claim that matches a labelled line next to the known cause and publish the labels with the outputs. The report also scores lines that two or three samples agree on. Those rows are for information, and the default will not change because of them.

If a request to the model fails or times out, the report marks the run incomplete. We will not run the holdout again to replace it. A failed request counts as no findings for its sample, and we will report how many failed. On the 59 development fixes with this setup, one request of 177 passed the 15-minute limit for a local model.

## Rules for this set

- Score each setup on it once. A setup changed after a holdout run is scored on the next holdout.
- Never put a case, a cause or a quoted line from it in a prompt, a rule, an example or a test fixture.
- Adding or editing a row makes a new holdout with a new digest.
