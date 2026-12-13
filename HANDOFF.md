# Resume work on Anti-Slop Index

Read [AGENTS.md](AGENTS.md) first. The current goal is to help a reviewer find a real regression, trace its callers and choose a test that can prove it. Keep findings, test suggestions and gaps in coverage separate.

## Check what changed

From a trusted checkout of [Davmunrey/anti-slop-index](https://github.com/Davmunrey/anti-slop-index), check for local work before switching branches. Use a full clone for history tests.

```sh
git status --short --branch
git fetch origin main --tags
git rev-parse origin/main
git log --oneline c36959bcdad154aafdd22f14a7614596e1b5e465..origin/main
```

Check [open PRs](https://github.com/Davmunrey/anti-slop-index/pulls), [Actions](https://github.com/Davmunrey/anti-slop-index/actions) and the [latest release](https://github.com/Davmunrey/anti-slop-index/releases/latest). If the log is long, inspect changes to the files below first. Resume related work in progress before starting another branch. If the task already passes, move to the next open question.

**Checkpoint on 13 December 2026.** [PR #223](https://github.com/Davmunrey/anti-slop-index/pull/223) landed at `c36959b`. At that point there were no open PRs. [v0.15.0](https://github.com/Davmunrey/anti-slop-index/releases/tag/v0.15.0) was [16 commits behind this checkpoint](https://github.com/Davmunrey/anti-slop-index/compare/v0.15.0...c36959bcdad154aafdd22f14a7614596e1b5e465).

- [#221](https://github.com/Davmunrey/anti-slop-index/pull/221) added five [JS and TS suggestions](examples/pr-review/javascript-flow.md) and local `compare --history`. History searches up to 32 first-parent commits for an exact reversal at the same path. It skips merges. A shallow clone can hide matches.
- [#222](https://github.com/Davmunrey/anti-slop-index/pull/222) pinned [review](.github/workflows/review.yml) and [comparison](.github/workflows/compare-prs.yml) to scanner `15b352f`. The [starter workflow](examples/pr-review/current-review.yml) calls the workflow at `5cc10ad`. Check both pins before claiming that GitHub runs a change from the local CLI.

## First task to try

Reproduce a missed test suggestion in [verify_history.py](scorer/verify_history.py). In [test_verify_history.py](tests/test_verify_history.py), use the existing `entry` and `metadata` helpers. Simulate an exact reversal of `src/fee.js` with two tests changed alongside the original fix. Try each order of the two test paths.

| Test paths under `tests/` | Result at the checkpoint | Expected suggestion |
| --- | --- | --- |
| `test-fee.js` and `test-fee-integer.js` | No match | `tests/test-fee.js` |
| `test_fee.js` and `test-fee-integer.js` | `tests/test_fee.js` | Keep this result |
| `test-fee.js` and `test_fee.js` | Prefers the underscore | No match if both rank equally |

Run the focused tests before and after the edit. The original eight tests pass without the new case. Make the new case fail first. Inspect how `_test_key` recognizes `test-` but strips only `test_`. Preserve the exact reversal requirement, resource limits and the rule that a true tie yields no suggestion.

```sh
python3 -m unittest discover -s tests -p 'test_verify_history.py'
```

## Next questions

1. **Which suggestions help on real changes?** Inspect the two Node.js fixes with signals on edited lines in the [48-pair study](evals/results/2026-12-13-projects/). Start with `lib/net.js` at `4d8f7d5` and `lib/internal/fs/streams.js` at `57c5e86` in the [manifest](evals/results/2026-12-13-projects/pairs.json). Check each against its regression test before labeling it. Read external code as data. Use a small local example and a valid control for any rule change.
2. **Where does the graph stop?** The [review of #223](https://github.com/Davmunrey/anti-slop-index/pull/223#issuecomment-7681110367) scanned 533 of 566 unchanged files and left 10 references unresolved. Reproduce the same diff. Classify the 33 skipped files separately from unresolved imports. Add a case to [test_impact.py](tests/test_impact.py) for one resolvable gap. Keep ambiguous paths visible.
3. **Can a newcomer use the result?** Follow [the first review](examples/pr-review/first-review.md) and the [roadmap](wiki/Roadmap.md). Record whether the user found an affected caller or test. Keep demo runs separate from first uses by real people.

## Compare results and close the session

The study found useful locations on **2 of 48** real changes. A separate simulation retrieved the expected test and commit for **46 of 48** exact reversals. The [synthetic JS and TS group](evals/results/2026-12-13-js-flow/) matched **30 of 36** originals, with no JS suggestions on 36 fixes or 24 valid controls. These sets are now public. Freeze fresh cases and expected outcomes before tuning a rule. Report misses, flagged fixes, controls and incomplete runs separately.

From the repository root, run the standard checks and replay the booking example with Python 3.9+ and Node 18+. Expect `LOGIC001` on line 4 of the original and no findings on the correction.

```sh
python3 scripts/validate.py
python3 -m unittest discover -s tests
node bin/anti-slop.cjs code cases --replay examples/booking/pair.json
```

For JS and TS rule changes, use the tool versions in [Review evidence](.github/workflows/review-evidence.yml) and run `ANTI_SLOP_AST=1 python3 -I evals/results/2026-12-13-js-flow/check.py`. The 48-pair study needs separate local Git mirrors. State which checks you could run.

Before any merge, follow [the review rules](AGENTS.md#before-merging-a-pull-request). Match the bot report, changed paths, review threads and CI to the latest PR commit. For forks and Dependabot, read the Actions summary. Check the [owner policy](.github/ci/owner.cjs). Other authors, including Dependabot, need approval from @Davmunrey on that commit. Recheck the SHA before a [squash merge](REVIEW.md#merging).

When work advances, replace this checkpoint with the date, last verified revision, PR links, test results, open blockers and one reproducible next step. Distinguish changes on a branch, changes on `main` and changes in a release. Keep private reports and local paths out of the handoff.
