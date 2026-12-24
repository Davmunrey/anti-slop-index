# Frozen cases: commits that introduced a bug

Do not read these cases while you tune the review. Do not use them to write a rule or a prompt, and do not train on them. To tune, use the [development cases](../2026-12-24-introduced-more/).

No model had run on these cases when this file was committed. Each case is the commit that brought a defect in, and a later commit fixed it and changed a test. The set has 146 cases from 50 projects. None of the projects is in the development cases or in an older study here. Their licenses are MIT, BSD or Apache, except for Matplotlib, which has its own license in the style of Python's.

| File | Python | JavaScript | TypeScript | Go | Rust | Java | Cases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [frozen-1.json](frozen-1.json) | 27 | 24 | 24 | 25 | 23 | 23 | 146 |

SHA-256: `452ee57a827675009531e1c8569af19be4c782878ba0ae8df067b23b9d9dc5d3`

**Do not score this set yet.** A second agent read 12 of the first 150 cases with the full history at hand. Two blamed the wrong commit and one was doubtful. Those 3 are gone, and so is one whose fix changed two production files. The other cases need the same reading first, and the hash will change with it. After that the files never change, and new cases go into a new file.

[controls-1.json](controls-1.json) holds 122 changes with no known bug from 42 of these projects, to measure false alarms. The [rules](../2026-12-24-introduced-more/#changes-with-no-known-bug) are those of the development controls. The median is 22 changed lines, against 40.5 for the cases.

SHA-256: `85dfaa16e17e9c1353578572b937f5263ec6ee7fb61b9f75a071f52620b93f03`

## How to use it

Choose the setup with the development cases first, and write it down. Then run it once on this set and publish that score. If the score leads to a change, the set has done its job and the next claim needs new cases.

A person or an agent that labels the results has to read the causes. That reader must not tune the review afterward.

## How the cases were chosen

The rules, the script and the fields are those of the [development cases](../2026-12-24-introduced-more/#how-the-cases-were-chosen). An agent read the candidates of each project from the newest to the oldest, and took up to five.

```sh
sha256sum evals/results/2026-12-24-introduced-frozen/frozen-1.json
python3 -I evals/results/2026-12-24-introduced-more/check.py CLONES evals/results/2026-12-24-introduced-frozen/frozen-1.json
```

The check found no problem in the 146 rows. It cannot tell whether a cause is right.

## Limits

- One agent wrote every cause from the two changes, the messages and the start of the test. A second agent has read 12 of them.
- The projects are public, so a model may have seen their later fixes in training.
- No one has read the controls. Some may hold a bug that nobody has found.
- Fixes that only add code are missing, so forgotten cases are rarer here than in real reviews.
