# A frozen set of 50 changes that introduced a bug

The [holdout](../2026-12-14-holdout/) asks a reviewer to spot a bug in a pull request that undoes a real fix. That may be easier than the everyday task: a pull request that brings in a new bug, among other changes. This set measures that task. Each case is the commit that introduced a defect, which a later commit then fixed with a regression test. The reviewer sees the introducing change. The labels point at the lines that the later fix had to change.

A separate agent collected the cases. The person who tunes the reviewer has not read them and should not read them before a setup is scored on them. The [manifest](introduced.json) has the fields of the [holdout](../2026-12-14-holdout/holdout.json), plus `kind: "introduce"` and the commit that fixed the defect. Its SHA-256 digest is `568c1ee415e05b1a518830e3e6aa916cb4c974297d02f16d50e7593c877176c1`, and the [runner](../2026-12-13-free-model/run.py) refuses the file if a byte changes. [selection.json](selection.json) records, for each project, how many commits the agent read and how many it skipped for each reason.

## How the cases were chosen

For each project, the agent walked the first-parent history of the default branch backward from 30 November 2026 to 1 September 2025. It took the first fixes that met every rule, so it could not pick easy cases.

1. The message says the commit fixes a bug, in words such as fix, bug, regression, crash, leak or an exception name, or it says the old behaviour was wrong. A bare issue reference did not count.
2. The fix changes exactly one production source file, by at most 40 lines, and adds or changes a test.
3. The fix changes at least one line that the introducing commit wrote. A fix that only adds code, or removes only imports, comments or formatting, was skipped.
4. One commit from 2025 or later introduced those lines. Its diff of that file is at most 300 lines, and it did not create the file.
5. The cause can be stated from the two changes and the test alone.

Each row pins the introducing commit, its first parent, both Git blob IDs, the fix commit, the regression test and the lines of the introduced file where the defect lives. The cause is one sentence in the agent's own words. A script checked that no cause repeats six words in a row from either commit's message or diff. It also checked the blob IDs, the parents, the ancestry, the dates and that each labelled line is on the added side of the introducing change.

| Language | Projects, with cases taken | Cases |
| --- | --- | ---: |
| Python | pallets/werkzeug 1, encode/starlette 0, django/django 9 | 10 |
| JavaScript | nodejs/undici 5, sindresorhus/got 0, Automattic/mongoose 5 | 10 |
| TypeScript | trpc/trpc 4, TanStack/query 5, react-hook-form/react-hook-form 1 | 10 |
| Go | spf13/cobra 0, go-chi/chi 0, gohugoio/hugo 10 | 10 |
| Rust | clap-rs/clap 4, serde-rs/json 0, tokio-rs/tokio 0 | 4 |
| Java | google/gson 0, FasterXML/jackson-core 0, spring-projects/spring-framework 6 | 6 |

The plan was 60 cases, ten per language, from two projects each. Where those two came up short, the agent chose one substitute per language before reading its history: django, mongoose, react-hook-form, hugo, tokio and spring-framework. Rust and Java still fell short. None of these projects appears elsewhere in `evals/results`. The agent read 6,667 commits. Most were skipped because the fix touched more than one production file (4,588), because they were not bug fixes (614) or because no test changed (845).

## Limits

- Hugo gives all ten Go cases, and one of its introducing commits appears in three rows, one for each file it broke. In one Go pair, the fix of one case is the introducing commit of another.
- In three cases the regression evidence is not test source: binary golden images, a testscript file and a completion snapshot.
- With 4 Rust and 6 Java cases, those languages can show only a rough figure.
- A defect can span more lines than the fix changed. A finding near another line of the same defect may count as a miss.
- In one case a later commit rewrote the labelled lines before the fix changed them again. The defect is in the labelled lines of the introducing version, so the case stays.
- Four changes are larger than the review sends in one request. The runner sends them as the review would: at most 16 hunks and 32 KiB, in requests of up to 12 KiB. The labelled lines of all four fall inside what is sent.

## Run it once

Run the [benchmark workflow](../../../.github/workflows/free-model-bench.yml) with `set: introduced`, `product` ticked, `qwen3:14b`, the recall prompt, three samples and temperature 0.7, as for the holdout. A setup is scored once on this set. We read every claim that matches a labelled line next to the cause, as for the holdout, and publish the outputs and labels here.

The report will give two figures, fixed before the run:

- all findings, as for the holdout;
- the findings the comment shows open. For each pull request, sort the findings by votes, highest first, with ties in the order of the output. Keep the first five that `confident(finding, 3)` in `scorer/pr_model.py`, as #261 merges it, accepts. Under that rule, a finding has two or more votes, its check does not match `\s*(?:verify|check|ensure|confirm|make sure)\b` (ignoring case, at the start), and its path does not match `(?:^|/)(?:tests?|__tests__|spec|androidTest)/|(?:^|/)(?:test_[^/]+|tests|conftest)\.py$|(?:^|/)tests\.rs$|[._-](?:test|spec)\.[A-Za-z0-9]+$` (ignoring case).
