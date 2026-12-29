# Resume work on Anti-Slop Index

Read [AGENTS.md](AGENTS.md) first. Help the reviewer identify a regression, explain the evidence and choose a test. Separate findings, suggestions and gaps in coverage. Never infer the author's intent from the patch.

## Direction from 13 December 2026

The owner wants the best open-source code reviewer, judged against Greptile, CodeRabbit and similar products. Read the checkpoint below with that goal in mind. On 48 historical fixes the scanner matched 2. On 11 Day.js fixes it matched 1, and that suggestion was written after reading the case. The owner decided on 24 December 2026 not to publish performance figures of other reviewers, so quote only our own. Rules written one case at a time will not get us there.

Work in this order.

1. Measure before tuning. Score every change to detection with `slop-code bench`. Report recall and strict precision with their intervals, by language, for the development pairs and for the holdout. On 13 December several pull requests changed detection with no frozen score to judge them.
2. Freeze a holdout. Collect at least 50 fresh fixes with a regression test from projects not yet in `evals/results`. Prefer fixes committed after the training cutoff of the models you test. Commit the manifest and its SHA-256 digest before the first run. Never put a holdout case in a prompt, a rule or an example. Use the public set from [Qodo](evals/results/2026-12-24-qodo/) as a second score. [Augment](https://www.augmentcode.com/blog/we-benchmarked-7-ai-code-review-tools-on-real-world-prs-here-are-the-results) gives its set no license, so do not copy it.
3. Put a model in the loop. `slop-code advise --findings` asks a model for defects with quoted code. It keeps a finding only when the quote occurs in the new version. Run it on the 59 development pairs, then once on the holdout. Next, add the context the deterministic layer already finds: callers, retained tests and test history. Use the traces to filter the model's findings, not as a separate list of warnings. Keep providers out of the GitHub workflow for forks, and never give the model tools or secrets.
4. Keep it free. The owner wants a reviewer that costs nothing to run. Measure and tune with open-weight models served locally through the `ollama`, `llamacpp` or `vllm` presets. Report the model, its size and the hardware with every score. A paid API may appear as an optional comparison, never as a requirement. Free hosted tiers have rate limits, may keep or train on code, and can be withdrawn, so do not build the default on them. A small model makes more mistakes, which raises the value of the quote check and the deterministic traces.
5. Stop growing the rule set. Add a heuristic rule only when it raises holdout recall without lowering strict precision.
6. Merge with a second reader. Follow rules 4 and 5 in [the merging rules](AGENTS.md#before-merging-a-pull-request).

Targets for the next 90 days, with a free open-weight model: 50% holdout recall at 65% strict precision, with at most five comments on a pull request and zero cost for each review.

Where it stands on 14 December 2026: on the 59 development pull requests that undo a real fix, `qwen3:14b` on a free runner, asked three times with the recall prompt and keeping findings on changed lines only, named the right cause for 38 (27 under strict labels), with 38 of 87 findings correct. The scanner found 3. Read [the study](evals/results/2026-12-13-free-model/#the-best-free-setup-so-far) before quoting any of it. The [free model review](examples/pr-review/model-review.md) uses the same model, prompt, samples and filter, but it sends GitHub's patches with 3 lines of context and up to 16 hunks in a request. Run the benchmark with `product` ticked to measure exactly that. A 16B model that looked best on 11 Day.js fixes scored 7 of 59, so decide on all cases, never on a small sample. A `qwen3:8b` judge agreed with hand labels on 7 of 12 Day.js claims ([verdicts](evals/results/2026-12-13-free-model/dayjs/)), so hand labels remain the reference.

The same review sent exactly as the pull request workflow sends it, 3 lines of context and up to 16 hunks in a request, named the right cause for 43 of 59 (34 strict). Lines that two or more of three samples report were right 59% of the time, against 41% for all findings, so the review lists them first ([study](evals/results/2026-12-13-free-model/#the-pull-request-review-exactly-as-it-runs)).

On the [frozen holdout](evals/results/2026-12-14-holdout/#results) of 58 fresh fixes, scored once, the same setup named the right cause for 31 (53%, interval 41% to 66%; 24 under strict labels), with 31 of 70 findings correct. Python reached 17 of 30 although the setup was tuned on JavaScript and TypeScript. This is the number to quote for a pull request that undoes a fix. The holdout is now spent for this setup.

On the [frozen set of 50 commits that introduced a bug](evals/results/2026-12-15-introduced/#results), in Python, JavaScript, TypeScript, Go, Rust and Java, scored once on 14 December 2026, the same setup named the right cause for 8 (16%, interval 8% to 29%; 1 under strict labels), with 8 of 128 findings correct. It put a finding within three lines of 33 defects, but most of those claims named another problem. The findings the comment shows open found 5. Quote this figure next to the holdout: it is the everyday task. That set is now spent for this setup too.

Decisions the owner made on 14 December 2026:

- The review check will block only findings that a pull request introduces. Older findings stay in the comment but do not block. [#248](https://github.com/Davmunrey/anti-slop-index/pull/248) made this change.
- Holdout scores are published as they come out, in the README, the landing page, a release and a public leaderboard.
- Rule pull requests are measured on the bench before review. Two earlier ones, 243 and 245, were closed without merging. A rule that does not raise holdout recall without lowering strict precision is closed with the numbers.
- The free review stays free by default. Teams may run it on their own runner, for example one with a GPU, to use a larger model. In the [GPU trial](evals/results/2026-12-24-gpu-trial/#results), `qwen3.8:27b` with reasoning was the best candidate. On 106 frozen bugs, scored once, it named the right cause of 25, against 17 for the model in use, which chance could explain (p = 0.22). Under the strict rule it was 22 against 2, and 29% of its findings were correct, against 4%. That third frozen set is spent, so a new setup needs new bugs.

Next tasks, in order. The third frozen set that task 1 asks for was spent on 28 December 2026, so the next score needs a fourth:

1. Raise right-cause recall on pull requests that bring a bug in. The free review reached 16% there, against 53% on undone fixes, and it already looks near the defect in 33 of 50 cases. Build development cases of this kind from projects not in `evals/results`, tune on them alone, then freeze a third set and score the new setup once. Ideas worth measuring: ask for the consequence of each change rather than a list of defect types, and send the callers and tests that the static review already finds.
2. Raise strict precision without losing recall: 34% on the holdout and 1% on the introduced set, against a target of 65%.
3. Reach more of a large pull request within the time budget. On [Qodo's public set](evals/results/2026-12-24-qodo/#result) the review never sent the model a line near 76 of 273 bugs, and 15% of its requests failed. Measure on development cases, not on that set.
4. Add Rust and Java cases. The introduced set has 4 and 6, so those languages give only a rough figure.
5. Add a heuristic rule only when it raises holdout recall without lowering strict precision.

Done on 28 December 2026: the free review scored once on Qodo's public set. It named the right cause for 42 of 273 bugs, or 15%. The bugs were injected and the set is public, so it is a second score. Do not copy Augment's set: its repository has no license and its comments give no file or line.

Done on 14 December 2026: the second frozen set, built from introducing commits ([#259](https://github.com/Davmunrey/anti-slop-index/pull/259)); Go, Rust and Java cases in it; and at most five open findings in the model review comment ([#261](https://github.com/Davmunrey/anti-slop-index/pull/261)). Version 0.16.0 is [published](https://github.com/Davmunrey/anti-slop-index/releases/tag/v0.16.0).

When the static review sees a pull request change during a scan, it fails on the old commit and a new run reviews the new one. Leave that as it is: a pass would mark a commit that nobody reviewed as reviewed.

## Check what changed

Use a full trusted clone of [Davmunrey/anti-slop-index](https://github.com/Davmunrey/anti-slop-index). Check for local work, [open PRs](https://github.com/Davmunrey/anti-slop-index/pulls), [Actions](https://github.com/Davmunrey/anti-slop-index/actions) and the [latest release](https://github.com/Davmunrey/anti-slop-index/releases/latest). Resume related work in progress first.

```sh
git status --short --branch
git fetch origin main --tags
git rev-parse origin/main
git log --oneline 2f90c0fe1942a7114c443d6ed20f06ca82383fda..origin/main
```

**Checkpoint on 13 December 2026.** The last main commit before this template update was [#239](https://github.com/Davmunrey/anti-slop-index/pull/239) at `2f90c0f`. The [published version](https://github.com/Davmunrey/anti-slop-index/releases/tag/v0.15.0) was still v0.15.0. Its [template](examples/pr-review/anti-slop.yml) stays separate.

The [current template](examples/pr-review/current-review.yml) calls workflow `30e5c16`. The [review jobs](.github/workflows/review.yml), the [free model review](.github/workflows/model-review.yml) and [PR comparison](.github/workflows/compare-prs.yml) pin scanner `a497e32`. The first review guide installs `be58d2d`, the scanner that the template's workflow pins. An existing installation needs to update its pinned workflow or its copy. Follow [the first review](examples/pr-review/first-review.md) and check both hashes before attributing a result to a revision. The bot reads submitted code as data.

- [#224](https://github.com/Davmunrey/anti-slop-index/pull/224) added this guide. [#225](https://github.com/Davmunrey/anti-slop-index/pull/225) gave single `test-` and `test_` prefixes equal rank for exact reversals. Four of six name and order combinations failed before the change. All six pass with no suggestions on six forward controls. A true tie still gives no suggestion. [#237](https://github.com/Davmunrey/anti-slop-index/pull/237) recognizes JS and TS candidates in import previews and explains changed assertions. A helper can share the prefix.
- [#226](https://github.com/Davmunrey/anti-slop-index/pull/226) explains the result, the risk of an edit and a check the reviewer can try. See [the automatic comment on #227](https://github.com/Davmunrey/anti-slop-index/pull/227#issuecomment-7681526173). [#233](https://github.com/Davmunrey/anti-slop-index/pull/233) adds guidance for simple conditions. [#234](https://github.com/Davmunrey/anti-slop-index/pull/234) calls out removed examples and preserves a complete explanation when space permits. Across 1,584 synthetic comments, 197 lost every edit explanation before the change and zero did after. [#235](https://github.com/Davmunrey/anti-slop-index/pull/235) fixes omission notices in the GitHub App.
- [#229](https://github.com/Davmunrey/anti-slop-index/pull/229) follows static parent paths from known aliases. Replaying [#223](https://github.com/Davmunrey/anti-slop-index/pull/223#issuecomment-7681110367) reduced unresolved references from ten to four. The scanner read 533 of 566 unchanged files both times. The 512-object budget left 33 unread. Dynamic paths still require review. [#230](https://github.com/Davmunrey/anti-slop-index/pull/230) follows explicit Python module imports in retained assertions. Test both a changed return and a valid control with [test_behavior_trace.py](tests/test_behavior_trace.py).
- [#231](https://github.com/Davmunrey/anti-slop-index/pull/231) follows missing array matches. [#236](https://github.com/Davmunrey/anti-slop-index/pull/236) finds duplicate completions in selected loops and promise handlers. [#238](https://github.com/Davmunrey/anti-slop-index/pull/238) suggests a host clock change test when a formatted date feeds an offset calculation. All three are [suggestions](examples/pr-review/javascript-flow.md).
- Validation passed. The standard suite ran 1,336 tests with 52 optional skips. All 1,374 passed with the parser enabled. Coverage across the measured Python packages was 99.79% of lines and 99.31% of branches. [One load run](https://github.com/Davmunrey/anti-slop-index/actions/runs/49172511687) had one admission 503. Repeating the unchanged job stored 105 of 105 imports. A local delay reproduced the symptom. Between 18 and 25 December 2026 the same 503 failed five of 70 CI runs, and each passed when repeated. Slow disk syncs reproduce it and are the likely cause. Nobody measured the runner's disk. CI now keeps that database in memory. A pause of the whole runner could still fail the step. See [the load test notes](tests/performance.md#team-console). Keep the limits intact.

## What the numbers mean

Treat 95% as a target. Freeze fresh inputs and expected outcomes before tuning. Have maintainers label each reported defect and known miss. Report precision (confirmed findings divided by adjudicated findings) and recall (detected defects divided by known defects) separately, with counts by language. Record unreviewed alerts, suggestions, incomplete scans and valid controls separately. These public cases are now development data.

| Experiment | Observation | Limit |
| --- | --- | --- |
| [48 fixes from six projects](evals/results/2026-12-13-projects/) | Two matching suggestions, zero blocking hits, 46 misses. All 48 checked. | [#232](https://github.com/Davmunrey/anti-slop-index/pull/232) explains three React false positives on two corrected Node.js constructors. The warnings remain enabled. |
| [Six Day.js fixes](evals/results/2026-12-13-projects/#a-separate-check-on-six-dayjs-changes) | First run in [#228](https://github.com/Davmunrey/anti-slop-index/pull/228) missed all six. Now one matching suggestion at line 99 in the spring clock change case. No signals on the fixes. | Five misses. The new suggestion was developed after reading the case. |
| [Five more Day.js fixes](evals/results/2026-12-13-projects/#five-more-dayjs-changes) | Zero alerts on originals or corrections. All five defects missed. | Inputs frozen after the clock change work, before scoring. Too few examples from one project to generalize. |
| Exact reversals of the 48 files | 46 correct tests and commits, one other Vite test, one Vue tie. Zero of 48 forward controls flagged. | All searches had a 32-commit limit. This measures retrieval only. |
| [Local rendering](evals/results/2026-12-13-projects/#what-does-an-author-see-on-a-correction) of one corrected file per pair | Both explanations in comment and summary rose from 0/48 to 48/48. Specific descriptions rose from 8 to 18, including 15 links to changed conditions. | 30 general descriptions. Same whole-file decisions. No upstream tests ran. |
| [Public JS and TS group](evals/results/2026-12-13-js-flow/) | 30 of 36 originals before tuning, 33 after the lookup work and 36 after the callback work. Zero flags on 36 fixes and 24 valid controls. | Three selected causes. Use fresh cases for the next measurement. |

The history fix also retrieved the expected tests for [BlockList](https://github.com/nodejs/node/commit/bc6e1ad8f9aa620bc20b8771509d1fcb26d7ee23) and [SQLite](https://github.com/nodejs/node/commit/f2b698f1cf7e03581e9a4a36e66424cecb153520) after previously returning none. These examples were selected after the change. Keep them out of the frozen score.

## A development task

Reproduce the lost sibling setting in the [second Day.js pair](evals/results/2026-12-13-projects/dayjs.json). Inspect the [old assignment](https://github.com/iamkun/dayjs/blob/9d2b6a1ec744ad5db13afd4d701f93349135dfec/src/plugin/updateLocale/index.js#L8) and the [regression and array control](https://github.com/iamkun/dayjs/blob/99691c5f3bd1371d3b763d5f9dfaed9a1945a477/test/plugin/updateLocale.test.js#L72-L99) as data. Start with this local example and the tools below.

```sh
ANTI_SLOP_AST=1 python3 - <<'PY'
from scorer import verify
src = b"""export function apply(state, patch) {
  Object.keys(patch).forEach(key => { state[key] = patch[key] })
  return state
}"""
r = verify.review_bytes("settings.js", src)
print(r["status"], r.get("advice", []))
PY
```

At the checkpoint the output is `passed []`. Start with a theme containing a color and a font. Supply a patch containing just a new color. A partial update should keep the font. A deliberate replacement should drop it. The same assignment can implement either contract.

Write a failing regression and controls for intended replacement, lists, scalar values and a merge that keeps siblings. Look for evidence in retained tests or contracts before claiming a defect. If the intent is unknown, try a focused question in the explanation and measure how often it helps. Never flag every assignment by key. Replay all six Day.js pairs and the 48 other pairs, then check fresh cases separately.

## Check the experience in another project

Try the [checkout example](examples/pr-review/checkout/shipping.ts). Changing `>=` to `>` at the shipping threshold should flag `LOGIC001` on line 5 and link the caller in `cart.ts` on line 3. Check 4,999, 5,000 and 5,001 cents. Only the middle answer changes. The local PR simulation did this and the formatting control stayed clean. Keep demos separate from feedback by actual users. Check both the comment and the Actions summary.

## Checks before merging

```sh
python3 scripts/validate.py
python3 -m unittest discover -s tests
python3 -m unittest discover -s tests -p test_verify_history.py
python3 -m unittest discover -s tests -p test_pr_reasons.py
python3 -m unittest discover -s tests -p test_current_review.py
node bin/anti-slop.cjs code cases --replay examples/booking/pair.json
```

Expect `LOGIC001` on line 4 of the original and no findings on the correction. Use the versions in [Review evidence](.github/workflows/review-evidence.yml) for `ANTI_SLOP_AST=1 python3 -I evals/results/2026-12-13-js-flow/check.py`. The historical study needs its [six Git mirrors](evals/results/2026-12-13-projects/#repeat-the-comparison). Never run the external projects.

Follow [the review rules](AGENTS.md#before-merging-a-pull-request). Match the bot report, changed paths, review threads and CI to the latest head. Check the Actions summary for forks and Dependabot. The [owner policy](.github/ci/owner.cjs) requires approval from @Davmunrey on the current commit for every other author. Recheck the SHA before a [squash merge](REVIEW.md#merging). Update this checkpoint with verified results, open blockers and one reproducible next step. Keep private reports and local paths out.
