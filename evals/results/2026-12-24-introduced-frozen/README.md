# Frozen cases: commits that introduced a bug

Do not read these cases while you tune the review. Do not use them to write a rule or a prompt, and do not train on them. To tune, use the [development cases](../2026-12-24-introduced-more/).

No model had run on these cases when this file was committed. Each case is the commit that brought a defect in, and a later commit fixed it and changed a test. The set has 150 cases from 50 projects. None of the projects is in the development cases or in an older study here. Their licenses are MIT, BSD or Apache, except for Matplotlib, which has its own license in the style of Python's.

| File | Python | JavaScript | TypeScript | Go | Rust | Java | Cases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [frozen-1.json](frozen-1.json) | 27 | 25 | 25 | 26 | 23 | 24 | 150 |

SHA-256: `077e883d9562c94dffabb1e4703e6e70e56abaf75fae1ba7d462ea0368ed90aa`

The files never change. New frozen cases go into a new file with its own hash.

[controls-1.json](controls-1.json) holds 128 changes with no known bug from 44 of these projects, to measure false alarms. The [rules](../2026-12-24-introduced-more/#changes-with-no-known-bug) are those of the development controls. The median is 22 changed lines, against 39 for the cases.

SHA-256: `5432afddbdda8c9ad4207c14a8aade96bf97cc57afea888e224bc966e09c906e`

## How to use it

Choose the setup with the development cases first, and write it down. Then run it once on this set and publish that score. If the score leads to a change, the set has done its job and the next claim needs new cases.

A person or an agent that labels the results has to read the causes. That reader must not tune the review afterward.

## How the cases were chosen

The rules, the script and the fields are those of the [development cases](../2026-12-24-introduced-more/#how-the-cases-were-chosen). An agent read the candidates of each project from the newest to the oldest, and took up to five.

```sh
sha256sum evals/results/2026-12-24-introduced-frozen/frozen-1.json
python3 -I evals/results/2026-12-24-introduced-more/check.py CLONES evals/results/2026-12-24-introduced-frozen/frozen-1.json
```

The check found no problem in the 150 rows. It cannot tell whether a cause is right.

## Limits

- One agent wrote every cause from the two changes, the messages and the start of the test. Nobody has checked them a second time.
- The projects are public, so a model may have seen their later fixes in training.
- No one has read the controls. Some may hold a bug that nobody has found.
- Fixes that only add code are missing, so forgotten cases are rarer here than in real reviews.
