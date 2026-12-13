## What did the historical trial measure?

Across [20 historical Python fixes](https://github.com/Davmunrey/anti-slop-index/blob/main/evals/results/2026-12-13-review-trial/README.md), Anti-Slop and Ruff F both caught **four undefined names**. Neither raised an alarm for those names after the fix. The [scoring method](https://github.com/Davmunrey/anti-slop-index/blob/main/evals/results/2026-12-13-review-trial/README.md#read-a-fresh-ci-result) only recognizes undefined names. The other 16 cases need separate checks for causes such as an empty list, a zero denominator or a missing attribute.

The trial supplied single files without business examples or runtime tests. The authors knew the fixes. To see what an explicit requirement adds, run the separate [review trial](https://github.com/Davmunrey/anti-slop-index/blob/main/evals/results/2026-12-13-review-roadmap/README.md) from the [source folder](https://github.com/Davmunrey/anti-slop-index/wiki/Getting-started).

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
