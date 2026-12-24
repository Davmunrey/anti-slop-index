# Frozen cases: commits that introduced a bug

Do not read these cases while you tune the review. Do not use them to write a rule or a prompt, and do not train on them. To tune, use the [development cases](../2026-12-24-introduced-more/).

No model had run on these cases when this file was committed. Each case is the commit that brought a defect in, and a later commit fixed it and changed a test. The set has 106 cases from 43 projects. None of the projects is in the development cases or in an older study here. Their licenses are MIT, BSD or Apache, except for Matplotlib, which has its own license in the style of Python's.

| File | Python | JavaScript | TypeScript | Go | Rust | Java | Cases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [frozen-1.json](frozen-1.json) | 19 | 16 | 19 | 20 | 14 | 18 | 106 |

SHA-256: `5e26ed4d2a6351bb5a085f22c20fd93ccdb621026eb36106437dc1733919b705`

The files never change from here on. New frozen cases go into a new file with its own hash.

[controls-1.json](controls-1.json) holds 118 changes with no known bug from 38 of these projects, to measure false alarms. The [rules](../2026-12-24-introduced-more/#changes-with-no-known-bug) are those of the development controls. The median is 22 changed lines, against 38 for the cases.

SHA-256: `d2324d6a66bd86d980140eedce99637204a0ba1f50a3e2992ef931e8efc130a4`

## How to use it

Choose the setup with the development cases first, and write it down. Then run it once on this set and publish that score. If the score leads to a change, the set has done its job and the next claim needs new cases.

A person or an agent that labels the results has to read the causes. That reader must not tune the review afterward.

## How the cases were chosen

The rules, the script and the fields are those of the [development cases](../2026-12-24-introduced-more/#how-the-cases-were-chosen). An agent read the candidates of each project from the newest to the oldest, and took up to five. That gave 150 cases.

Other agents then read every case again, with the full history at hand. They asked whether the bug already happened before the commit, and whether it could happen right after it. A case had to pass both. This removed 43 cases, and one more went because its fix changed two production files. They also corrected 4 causes.

```sh
sha256sum evals/results/2026-12-24-introduced-frozen/frozen-1.json
python3 -I evals/results/2026-12-24-introduced-more/check.py CLONES evals/results/2026-12-24-introduced-frozen/frozen-1.json
```

The check found no problem in the 106 rows. It cannot tell whether a cause is right.

## Limits

- Two agents read each case, and both are the same kind of model. No person has checked them, so a few may still be wrong.
- The projects are public, so a model may have seen their later fixes in training.
- No one has read the controls. Some may hold a bug that nobody has found.
- Fixes that only add code are missing, so forgotten cases are rarer here than in real reviews.
