## What do the measurements show?

On [48 historical fixes](https://github.com/Davmunrey/anti-slop-index/blob/main/evals/results/2026-12-13-projects/README.md) from Angular, ESLint, Node.js, VS Code, Vite and Vue, the scanner gave a matching suggestion on two and missed 46. It raised no blocking finding on the labelled lines, but 24 of the corrected files still drew a warning somewhere. On [11 Day.js fixes](https://github.com/Davmunrey/anti-slop-index/blob/main/evals/results/2026-12-13-projects/README.md#dayjs-after-tuning) it matched one, with a suggestion written after reading that case. When a change restores an old file, it found the test that guarded the fix in 46 of 48 cases and flagged none of 48 controls. That measures retrieval, not detection.

Across [20 historical Python fixes](https://github.com/Davmunrey/anti-slop-index/blob/main/evals/results/2026-12-13-review-trial/README.md), Anti-Slop and Ruff F both caught **four undefined names**. Neither raised an alarm for those names after the fix. The [scoring method](https://github.com/Davmunrey/anti-slop-index/blob/main/evals/results/2026-12-13-review-trial/README.md#read-a-fresh-ci-result) only recognizes undefined names.

The [boundary checks](https://github.com/Davmunrey/anti-slop-index/blob/main/evals/results/2026-12-13-boundary-control/README.md#a-seventh-group) cover synthetic Python cases of precision loss, zero denominators and empty sequences. A separate author wrote the latest group, and its labels were frozen before scoring. On the latest group the checks matched 20 of 45 originals and flagged none of the corrections. One of 30 valid controls drew a warning, which was then fixed. These synthetic cases do not establish production accuracy.

The GitHub workflow and local comparisons share an [import graph](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/pr-review/impact.md). A candidate test imports changed code directly or through other modules. Follow the links to inspect the path, then use an assertion to check behavior.

The historical trials supplied single files without business examples or runtime tests. The authors knew the fixes. To see what an explicit requirement adds, run the separate [review trial](https://github.com/Davmunrey/anti-slop-index/blob/main/evals/results/2026-12-13-review-roadmap/README.md) from the [source folder](https://github.com/Davmunrey/anti-slop-index/wiki/Getting-started).

```sh
python3 evals/results/2026-12-13-review-roadmap/check.py
```

Look for `Shipping reference after upload Base 3` and `Catalog 12 of 12 pairs matched`. If the reference disappears, check whether the console preserved the example number through import. The 12 pairs are published examples. They cannot establish accuracy on unseen changes.

## Follow a milestone

| Milestone | What to check next |
| --- | --- |
| [#1 Review and adoption](https://github.com/Davmunrey/anti-slop-index/milestone/1) | Can a newcomer reproduce a failure and can a team cite the example behind a decision? |
| [#2 Independent evaluation](https://github.com/Davmunrey/anti-slop-index/milestone/2) | Compare outputs blind and repeat runs in fresh model sessions. |
| [#3 Writing across languages](https://github.com/Davmunrey/anti-slop-index/milestone/3) | Ask native speakers to review findings and test requested lengths. |
| [#4 Images and video](https://github.com/Davmunrey/anti-slop-index/milestone/4) | Set criteria before generation, then grade rendered drawings and caption timing. |

## How to count first use

The [90-day plan](https://github.com/Davmunrey/anti-slop-index/blob/main/evals/results/2026-12-13-review-roadmap/README.md#the-next-90-days) proposes trials with three projects, three teams and ten newcomers. **These are recruitment and activation targets. No users participated in the local measurements.**

One target is for eight of ten newcomers to reproduce a known bug unaided within five minutes. Record where each attempt stops in the [offline scorecard](https://github.com/Davmunrey/anti-slop-index/blob/main/evals/results/2026-12-13-review-roadmap/scorecard.md). Count each participant once. A repeated demo, page view or test run adds no new participant.
