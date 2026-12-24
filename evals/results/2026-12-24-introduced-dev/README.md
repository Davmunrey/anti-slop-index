# Development cases: 42 commits that introduced a bug

Read these cases while you tune the model review. On the [frozen set of the same kind](../2026-12-15-introduced/#results) the review named the right cause for 8 of 50, and nobody who tunes it may read that set. This one exists so that there is something to read. A score on it guides the work and says nothing about new code.

No model has run on these cases yet. Choose `introduced-dev` in the [runner](../2026-12-13-free-model/run.py) or the benchmark workflow to use them. The [rules for comparing prompts](../2026-12-13-free-model/#compare-prompts-on-commits-that-introduce-a-bug) were fixed first.

Each case is the commit that brought a defect in, and a later commit fixed it with a regression test. [introduced-dev.json](introduced-dev.json) has the fields of the frozen manifest. The labels point at the lines of the introduced version where the defect lives, and the cause is one sentence in our own words. The projects are public and appear in no other study here.

| Language | Projects, with cases taken | Cases |
| --- | --- | ---: |
| Python | psf/black 3, aio-libs/aiohttp 2, sqlalchemy/sqlalchemy 2 | 7 |
| JavaScript | sveltejs/svelte 3, prettier/prettier 2, webpack/webpack 2 | 7 |
| TypeScript | vitest-dev/vitest 3, typescript-eslint/typescript-eslint 2, withastro/astro 2 | 7 |
| Go | prometheus/prometheus 3, grpc/grpc-go 2, caddyserver/caddy 2 | 7 |
| Rust | rust-lang/cargo 3, astral-sh/ruff 2, biomejs/biome 2 | 7 |
| Java | apache/kafka 5, netty/netty 2, mockito/mockito 0 | 7 |

## How the cases were chosen

An agent wrote down the projects and a quota for each before it read any history. It walked the default branch of each project backward from 30 November 2026 and took the first fixes that met the [rules of the frozen set](../2026-12-15-introduced/#how-the-cases-were-chosen). It read 3,376 commits. [selection.json](selection.json) counts the skips for each reason.

Three points differ from the frozen set:

- Fixes go back to January 2025 and introducing commits to January 2024.
- A fix was skipped when the blamed commit only moved, reformatted or partly corrected older faulty code.
- Where a fix also touched older lines, only the lines of the introducing commit are labelled.

## Check them

[check.py](check.py) reads Git objects from bare clones and never runs a project's code. Without the clones it prints the commands that make them.

```sh
python3 -I evals/results/2026-12-24-introduced-dev/check.py CLONES
```

It passed on all 42 cases on 24 December 2026. It covers the blob IDs, the parents, the ancestry, the dates, the size limits, the labelled lines and the wording of each cause. It does not check that a fix touches one production file or that its message describes a bug. The collection script checked the first, and the agent read the 186 candidates it left to judge the second.

## Limits

- Kafka gives five of the seven Java cases.
- Four causes are less certain. In vitest `e8ce94cfb552` and astro `8a551c1272a2` the symptom may be older than the labelled line. The fix of webpack `88696e493033` repairs two related faults. In ruff `034fa1835812` the cause depends on how a caching library resolves cycles.
- prettier `ca09efd42c50` is a revert that brought a bug back, so it resembles the [holdout](../2026-12-14-holdout/) more than the others do.
- In typescript-eslint `73003bfd143c` the review would send 16 of 17 hunks. The labelled lines are among them.
