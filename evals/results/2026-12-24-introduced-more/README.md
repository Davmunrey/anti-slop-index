# More development cases: commits that introduced a bug

Read these cases while you tune the model review. They add to the [first 42](https://github.com/Davmunrey/anti-slop-index/pull/269). A score on them guides the work and says nothing about new code.

No model has run on these cases yet. Each case is the commit that brought a defect in, and a later commit fixed it and changed a test. The fields are those of the [frozen set of the same kind](../2026-12-15-introduced/#how-the-cases-were-chosen). The projects appear in no older study here, and their licenses are MIT, BSD or Apache.

A file never changes once it is on the main branch. New cases go into a new file.

| File | Python | JavaScript | TypeScript | Go | Rust | Java | Cases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [dev-1.json](dev-1.json) | 18 | 9 | 11 | 12 | 11 | 8 | 69 |
| [dev-2.json](dev-2.json) | 0 | 13 | 14 | 7 | 0 | 9 | 43 |
| [dev-3.json](dev-3.json) | 13 | 10 | 5 | 4 | 10 | 8 | 50 |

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
python3 -I evals/results/2026-12-24-introduced-more/check.py CLONES evals/results/2026-12-24-introduced-more/dev-[123].json
```

It covers the blob IDs, the parents, the ancestry, the dates, the size limits, the labelled lines and the wording of each cause. The script that chose the cases applied the rest, and the check does not repeat it: that the message names a defect, that the fix changes one production file, that one commit wrote every replaced line, and that its words were new. The check cannot tell whether a cause is right.

## Changes with no known bug

[controls-1.json](controls-1.json) holds 134 changes from 42 of the same projects. A warning on one of them is probably a false alarm. The rows have no `lines` and no `cause`.

A script picks them, and no one has read them. Each one changed one production file between January 2025 and May 2026. Every line of code it added was still there on 30 November 2026, and no later fix wrote a line within three lines of them. The script leaves out a change that a later fix cites by number, a fix of one of the cases, and files for tests, benchmarks and configuration. `check_controls.py` does not repeat those three rules. It takes up to one for each case, as close in size as it can find.

```sh
python3 -I evals/results/2026-12-24-introduced-more/check_controls.py CLONES evals/results/2026-12-24-introduced-more/controls-1.json evals/results/2026-12-24-introduced-more/dev-[123].json
```

A change that lasts six months can still hold a bug that nobody has found. Large changes seldom survive whole, so these are smaller: the median is 18 changed lines, against 37 for the cases. Compare warnings for each 100 lines, and read a sample of them.

## Limits

- One agent wrote every cause from the two changes, the messages and the start of the test.
- Some cases still blame the wrong commit. A second agent read 24 of the 168 cases, drawn at random, with the full history at hand. In 4 of them the defect was older than the commit or came later. Those 4 are gone. So are 2 that failed before the commit too, found while the first results were read. Nobody has read most of the other 142 again, so expect about one in four of them to be wrong. That is the share that a full second reading removed from the [frozen cases](../2026-12-24-introduced-frozen/).
- Fixes that only add code are missing, so forgotten cases are rarer here than in real reviews.
- The first version of the search missed messages that begin with a capital "Fix". It was corrected after dev-1 was read, so dev-1 does not hold the newest five fixes of each project.
