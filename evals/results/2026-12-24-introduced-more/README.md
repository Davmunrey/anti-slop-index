# More development cases: commits that introduced a bug

Read these cases while you tune the model review. They add to the [first 42](https://github.com/Davmunrey/anti-slop-index/pull/269). A score on them guides the work and says nothing about new code.

No model has run on these cases yet. Each case is the commit that brought a defect in, and a later commit fixed it and changed a test. The fields are those of the [frozen set of the same kind](../2026-12-15-introduced/#how-the-cases-were-chosen). The projects appear in no older study here, and their licenses are MIT, BSD or Apache.

A released file never changes. New cases go into a new file.

| File | Python | JavaScript | TypeScript | Go | Rust | Java | Cases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [dev-1.json](dev-1.json) | 19 | 9 | 11 | 12 | 13 | 8 | 72 |
| [dev-2.json](dev-2.json) | 0 | 13 | 14 | 7 | 0 | 9 | 43 |
| [dev-3.json](dev-3.json) | 14 | 10 | 5 | 5 | 11 | 8 | 53 |

## How the cases were chosen

A script walks the default branch of each project backward from 30 November 2026 to 1 January 2025. It keeps a fix that meets these rules.

1. The message names a defect, with words such as fix, crash, leak, wrong or an exception name.
2. The commit changes one production file, by at most 40 lines, and adds or changes a test.
3. Every faulty line it replaces was written by one commit from 2024 or later. That commit did not create the file and changed at most 300 lines of it.
4. When the introducing commit rewrote an older line, the words that the fix changes were new in that commit.

An agent then reads each candidate from the newest to the oldest, and takes up to five from a project. It leaves out a candidate when the message describes no wrong behaviour, or when the defect looks older than the introducing commit. The cause is one sentence in the agent's own words.

## Check them

[check.py](check.py) reads Git objects from bare clones and never runs a project's code. Without the clones it prints the commands that make them.

```sh
python3 -I evals/results/2026-12-24-introduced-more/check.py CLONES evals/results/2026-12-24-introduced-more/dev-1.json
```

It covers the blob IDs, the parents, the ancestry, the dates, the size limits, the labelled lines and the wording of each cause. It cannot tell whether a cause is right.

## Changes with no known bug

[controls-1.json](controls-1.json) holds 142 changes from 43 of the same projects. A warning on one of them is probably a false alarm. The rows have no `lines` and no `cause`.

A script picks them, and no one has read them. Each one changed one production file between January 2025 and May 2026. Every line of code it added was still there on 30 November 2026, and no later fix wrote a line within three lines of them. The script leaves out a change that a later fix cites by number. It takes up to one for each case, as close in size as it can find.

```sh
python3 -I evals/results/2026-12-24-introduced-more/check_controls.py CLONES evals/results/2026-12-24-introduced-more/controls-1.json evals/results/2026-12-24-introduced-more/dev-[123].json
```

A change that lasts six months can still hold a bug that nobody has found. Large changes seldom survive whole, so these are smaller: the median is 18 changed lines, against 37 for the cases. Compare warnings for each 100 lines, and read a sample of them.

## Limits

- One agent wrote every cause from the two changes, the messages and the start of the test. Nobody has checked them a second time.
- Fixes that only add code are missing, so forgotten cases are rarer here than in real reviews.
- The first version of the search missed messages that begin with a capital "Fix". It was corrected after dev-1 was read, so dev-1 does not hold the newest five fixes of each project.
