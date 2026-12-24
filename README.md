<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <img src="assets/banner-light.svg" alt="Anti-Slop with a red proofreader’s loop through Slop and a magnifying glass over a code diff" width="380">
</picture>

# Anti-Slop Index

[![CI](https://img.shields.io/github/actions/workflow/status/Davmunrey/anti-slop-index/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/Davmunrey/anti-slop-index/actions/workflows/ci.yml)
[![Latest release](https://img.shields.io/github/v/release/Davmunrey/anti-slop-index?style=flat-square&label=release&labelColor=6B7078&color=474C54)](https://github.com/Davmunrey/anti-slop-index/releases/latest)
[![License: CC BY 4.0 for the content, Apache 2.0 for the code](https://img.shields.io/badge/license-CC%20BY%204.0%20%2B%20Apache%202.0-474C54?style=flat-square&labelColor=6B7078)](#license-and-credit)

**A free code reviewer for pull requests written with AI, measured in public.**

Anti-Slop reviews each pull request with an open-weight model on a free GitHub runner in your repository. It needs no model key and no paid service, and the code goes to no one else. Each finding quotes the code it is about. Each score links to the cases, the outputs and the labels behind it, misses included.

| Bugs it never saw | Found with the right cause | Precision | Cost of a review |
| --- | --- | --- | --- |
| 58 pull requests that undo a fix | [31](evals/results/2026-12-14-holdout/#results) (53%, 95% interval 41% to 66%) | 44% of findings correct | $0 on a public repository |
| 50 commits that brought a bug in | [8](evals/results/2026-12-15-introduced/#results) (16%, 95% interval 8% to 29%) | 6% of findings correct | $0 on a public repository |

[**Try the booking demo**](https://davmunrey.github.io/anti-slop-index/#playground) · [Add it to your repository](https://davmunrey.github.io/anti-slop-index/setup/) · [Reviewer scores](https://davmunrey.github.io/anti-slop-index/bench/) · [Where we stand](#where-we-stand) · [Wiki](https://github.com/Davmunrey/anti-slop-index/wiki)

Translations: [Español](i18n/README.es.md) · [Português](i18n/README.pt-BR.md) · [Français](i18n/README.fr.md) · [Deutsch](i18n/README.de.md) · [日本語](i18n/README.ja.md) · [简体中文](i18n/README.zh-CN.md) · [한국어](i18n/README.ko.md) · [Русский](i18n/README.ru.md) · [all 51 languages](i18n/README.md)

## Quick start

**Would you merge this change?** A customer is paying for seat **C4**. Checking only `sold` lets someone else book the seat while it is on hold. The second request gets `201 Created` instead of `409 Conflict`.

[![The booking diff drops the check for held seats. The terminal flags line 4 and the seat map highlights four seats at risk. Open the interactive demo.](assets/booking-review.png)](https://davmunrey.github.io/anti-slop-index/#playground)

Open the demo and select **Apply fix**, then **Run checks**. All four seat states should pass. Try `held` alone to see why fixing C4 can still leave a sold seat available.

To replay [the C4 case](examples/booking/) on your machine, you need Git, Node 18+ and Python 3.9+. Nothing gets installed.

```sh
git clone --depth 1 https://github.com/Davmunrey/anti-slop-index.git
cd anti-slop-index
node bin/anti-slop.cjs code cases --replay examples/booking/pair.json
```

```text
Local pair  matched  Business contracts only. No linters or sample code ran.
Original LOGIC001 on line 4
Correction no findings
```

Here `matched` means the checker reproduced the bug in the original and confirmed the correction for this input. The same replay works in [v0.16.0](https://github.com/Davmunrey/anti-slop-index/releases/tag/v0.16.0). The browser demo replays precomputed results. To send real HTTP requests, try the [isolated Docker example](integrations/runtime/).

Next, [review a change in your own project](examples/pr-review/first-review.md). Pick a caller you expect the review to find, then [tell us what it found or missed](https://github.com/Davmunrey/anti-slop-index/issues/new?template=first-review.yml) or [contribute a small case](CONTRIBUTING.md#reproduce-a-missed-bug).

## Add it to your repository

**[Open the setup page](https://davmunrey.github.io/anti-slop-index/setup/)** and name your repository. GitHub opens with the workflow filled in, and you commit it. There is no account to create with us and no API key.

Both reviews run in your own GitHub Actions, from one workflow file. Neither checks out the pull request's code.

| Review | What it does | Set it up |
| --- | --- | --- |
| Free model review | An open-weight model reads each pull request that is ready for review, three times. It keeps findings that quote changed code and lists first those that more samples agree on. It never blocks a merge. | [Add the free model review](examples/pr-review/model-review.md#add-it-to-your-repository) |
| Static review | Linters, business examples you write down and an import scan. It blocks only findings that the pull request introduces, and updates a single comment on each push. For a fork or Dependabot it writes to the Actions summary instead. | [Install the review workflow](examples/pr-review/) |

[Read a real review](https://github.com/Davmunrey/anti-slop-index/pull/93#issuecomment-7662029122). The function accepts `discount_cents` but tries to subtract `discount`.

```diff
 def subtotal(price_cents, discount_cents):
-    return price_cents - discount
+    return price_cents - discount_cents
```

[**before.py · line 5, column 26**](examples/pr-review/before.py#L5) · [F821](https://docs.astral.sh/ruff/rules/undefined-name/) · The name has no definition in scope.

The author of a pull request or a collaborator can ask the bot for more with a standalone comment.

| Comment | What to look for |
| --- | --- |
| `/anti-slop explain` | Which finding to address first and where to look. |
| `/anti-slop tests` | Which examples to replay and which nearby inputs to try. |
| `/anti-slop coverage` | Files with limited checks, deletions and paths outside the scan. |
| `/anti-slop review` | A fresh static review of the current commit. |
| `/anti-slop model` | A fresh free model review, also for a pull request from a fork. |

In [PR #213](https://github.com/Davmunrey/anti-slop-index/pull/213#issuecomment-7677581753), the bot traced a change in `shipping.ts` to [line 3 of `cart.ts`](https://github.com/Davmunrey/anti-slop-index/blob/95fa77c18ed6c816b8f74a28c691b2c2f5eeeabc/examples/pr-review/checkout/cart.ts#L3) and listed the gaps in its import scan. Expand **File coverage** in a static review to see how each path was checked. For the lines your tests ran, use [test coverage](examples/project-guides/#which-changed-lines-did-the-tests-miss).

[Private GitHub App](examples/pr-review/github-app.md) · [Use your own runner and a larger model](examples/pr-review/model-review.md#use-your-own-runner-and-a-larger-model) · [Choose a model](examples/pr-review/models.md) · [Review inside OpenCode](examples/opencode/) · [Inspect four missed errors](evals/results/2026-12-13-code-review/)

## Where we stand

We publish what the reviewer misses. The static review catches the C4 bug because a business example says what a held seat must return. Without examples like that, it finds few defects in real projects. The free model review finds far more, at a cost in wrong findings.

| Measurement | Result | Limits |
| --- | --- | --- |
| [Frozen holdout](evals/results/2026-12-14-holdout/#results) of 58 fresh fixes from nine projects not used anywhere else, in Python, JavaScript and TypeScript | The free model review, `qwen3:14b` on a free GitHub runner, named the right cause for 31 (53%, interval 41% to 66%). 31 of its 70 findings were correct. The static review found 1. | Scored once, with every claim read by hand. Strict labels give 24 of 58. Each pull request undoes a real fix. The set below suggests that this is easier to spot than a new defect. |
| [Frozen set of 50 commits that introduced a bug](evals/results/2026-12-15-introduced/#results), from ten projects not used anywhere else, in Python, JavaScript, TypeScript, Go, Rust and Java | The same setup named the right cause for 8 (16%, interval 8% to 29%). 8 of its 128 findings were correct. It put a finding within three lines of 33 defects, but most of those claims named another problem. The static review found none. | Scored once, with every claim read by hand. A second, blind labelling agreed on 56 of 57 claims. Strict labels give 1 of 50. This is the everyday task, and on this evidence the harder one: quote it next to the holdout. |
| [Free model review](evals/results/2026-12-13-free-model/#the-pull-request-review-exactly-as-it-runs) on 59 development pull requests that undo a real fix | The same setup named the right cause for 43. 43 of its 105 findings were correct. The static review found 3. | Development cases, read while the setup was chosen, so they overstate it: the holdout above is the figure to quote. Strict labels give 34 of 59. |
| [48 historical fixes](evals/results/2026-12-13-projects/) from Angular, ESLint, Node.js, VS Code, Vite and Vue | The static review made a matching suggestion on 2 and missed 46. | Chosen by hand and reviewed one file at a time. 24 of the 48 corrected files still drew a warning somewhere. |
| [11 Day.js fixes](evals/results/2026-12-13-projects/#dayjs-after-tuning) | The static review made a matching suggestion on 1 and missed 10. | The rule behind the one hit was written after reading that case. |
| [Restoring an old file](evals/results/2026-12-13-projects/#can-the-tool-retrieve-a-test-for-a-reversal) | Found the test that guarded the fix in 46 of 48. Flagged none of 48 controls. | Measures retrieval on known reversals, not detection of new bugs. |

Published results for commercial reviewers come from their own data. On 50 pull requests, Augment reports [57% recall and 65% precision](https://www.augmentcode.com/blog/we-benchmarked-7-ai-code-review-tools-on-real-world-prs-here-are-the-results) for its own reviewer and 41% and 60% for Cursor Bugbot. Nutanix's [CR-Bench](https://www.nutanix.com/blog/the-state-of-ai-report) found that the best tool it tested detected 40% of known defects. Greptile reports an [82% catch rate](https://www.greptile.com/benchmarks) on 50 bugs without counting false positives. These figures cannot be compared with each other or with ours. On our holdout the free model review reaches a similar recall at lower precision. On commits that brought a bug in, it finds far fewer. Qodo [notes](https://www.qodo.ai/glossary/what-is-ai-code-review-benchmarks/) that there is no standard benchmark.

To put any reviewer on the same cases, run [`slop-code bench`](examples/pr-review/models.md#score-a-reviewer-on-known-defects). It scores a reviewer's JSON or SARIF output against known defects and reports recall and precision with 95% intervals. Add your reviewer to the [scores page](https://davmunrey.github.io/anti-slop-index/bench/) or [share what you measured](https://github.com/Davmunrey/anti-slop-index/discussions). [Repeat our comparisons](evals/results/2026-12-13-projects/#repeat-the-comparison) from bare Git mirrors. The runner reads Git objects and never runs the projects' code. Smaller studies cover [20 historical Python fixes](evals/results/2026-12-13-review-trial/) and [synthetic Python boundary cases](evals/results/2026-12-13-boundary-control/).

## What can I check?

| Question | Try it |
| --- | --- |
| Can a change to shipping break an invoice nobody edited? | [Trace a €3.99 overcharge across two Python files](examples/pr-review/python-invoices.md). |
| Which files depend on the shipping module? | [Follow imports in a diff](examples/pr-review/impact.md) or use [`slop-code graph`](examples/pr-review/repository-graph.md) to link local repositories and trace dependents. |
| Can I keep the failing example as a test? | [Generate Python or Node tests](examples/pr-review/generate-tests.md) from your expected results. |
| Can a free account export exactly 100 contacts? | [Preview a boundary fix](examples/pr-review/repair/) and apply it by its reviewed hash. |
| Does this condition allow every row count? | [Check integer ranges](examples/pr-review/integer-guards.md) in Java, C#, Go, Rust and PHP with the optional parser. |
| Which of two PRs follows the original rule? | [Compare both against the same examples](examples/pr-review/#compare-the-same-business-example) or [open a report](https://davmunrey.github.io/anti-slop-index/reports/). |
| How did we handle this finding before? | [Look up prior team decisions](examples/pr-review/team-feedback.md) in a local export, or [review with your team](#review-with-your-team) in the console. |

Guides that use `slop-code` need the checkout installed with `python3 -m pip install .` in a virtual environment. You can also use `node bin/anti-slop.cjs code` in place of `slop-code`.

[Review a renewal reminder across nine languages](evals/results/2026-12-13-mixed-review/) · [Replay 12 business cases](examples/maintenance/#check-a-discount-in-memory) · [Cloud test results](https://github.com/Davmunrey/anti-slop-index/actions/workflows/cloud-tests.yml) · [Load tests](tests/cloud.md)

## More in the toolkit

The same project gives your agent a short brief before it writes, scores generated prose and pages, and lists the anti-slop projects worth reading.

| Tool | What it does | Start here |
| --- | --- | --- |
| Team console | Compare two pull requests and record decisions. | [Review with your team](#review-with-your-team) |
| Agent briefs | Short instructions for your coding agent, added to `AGENTS.md`. | [Give your agent a brief](#give-your-agent-a-brief) |
| Writing scorer | Counts detectable tells in prose in 33 languages, and in code, pages, charts and slides. | [Score a draft](#score-a-draft) |
| The index | Anti-slop repositories, each with a verdict based on reading its main files. | [The index](#the-index) |
| Skills | One short file per area that tells an agent what to do instead. | [Use the skills](#use-the-skills) |

[Does it work](#does-it-work) · [Why an index and not one big merge](#why-an-index-and-not-one-big-merge) · [Contribute](#contribute) · [License and credit](#license-and-credit)

### Review with your team

[Try the console](https://davmunrey.github.io/anti-slop-index/console/) to [compare two PRs](examples/pr-review/#compare-by-pr-number-in-github-actions), inspect the failed example and record a decision. For your own reports, start a local server from the checkout above.

```sh
python3 -m scorer.console start
```

Save the owner key, open [your local console](http://127.0.0.1:8787) and import [the shipping comparison](examples/console/shipping.json).

[Install options](examples/console/) · [Docker Compose](examples/console/container.md) · [Host the viewer](infra/amplify/) · [Reuse team decisions](examples/console/memory.md) · [Model usage](examples/console/trazum.md)

### Give your agent a brief

Run one or both commands in your project with [uv](https://docs.astral.sh/uv/). Each adds a distinct section to `AGENTS.md`. Replace `init` with `show` to preview it first.

```sh
uvx --from git+https://github.com/Davmunrey/anti-slop-index@v0.16.0 slop-web init
uvx --from git+https://github.com/Davmunrey/anti-slop-index@v0.16.0 slop-code init
```

[Claude Code, Copilot and local verification](examples/project-guides/) · [Read the website brief](scorer/website.md) · [Read the code brief](scorer/coding.md)

Separate agents built these working pages from the same website instructions: a quote for 100 posters and a side-by-side view of two prints.

<a href="evals/results/2026-12-13-web-build/pages/2.html"><img src="assets/estimate.jpg" width="49%" alt="Poster quote with a two-ink print preview and a final price of £121"></a>
<a href="evals/results/2026-12-13-web-build/pages/3.html"><img src="assets/collection.jpg" width="49%" alt="Two woodcuts at the same scale with a private shortlist"></a>

[Run the four pages and repeat the keyboard checks](evals/results/2026-12-13-web-build/). A reviewer who did not see the instructions preferred one page from each approach. The visual comparison was a tie.

<details>
<summary><strong>Why we test the page even when the score is zero</strong></summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/checks-dark.svg">
  <img src="assets/checks-light.svg" alt="46 of 54 archived design pages scored zero. One failed at runtime. Four new pages passed eight keyboard journeys across two widths." width="100%">
</picture>

In [the archived runs](evals/results/2026-12-09-haiku-opus/), a dashboard scored zero while a script error kept its data off the screen. The [browser exercise](evals/results/2026-12-13-web-build/) checked prices, selections, reset and overflow at phone and desktop widths.

</details>

### Score a draft

From the checkout above, score a sentence.

```bash
printf '%s\n' 'It’s worth noting that search now takes 80 ms.' | python3 scorer/slop_score.py - --domain writing
```

```text
<stdin>  [writing]  9 words  score 10.0 per 1,000 words
  W006  x1   Announcing in place of saying: L1 "It's worth noting"
```

Then `python3 scorer/slop_score.py --explain W006` shows what the rule counts, its sources and examples that pass and fail.

Without a checkout, score a file with uv, or [try a draft in your browser](https://davmunrey.github.io/anti-slop-index/review/#demo-writing). The editor reviews writing in 33 languages and lets you share scores without sharing the draft.

```sh
uvx --from git+https://github.com/Davmunrey/anti-slop-index@v0.16.0 slop-score README.md
```

The scorer needs Python 3.9 or newer and nothing else. It sees surface patterns only: a low score does not mean the work is good, and no score says who wrote a text. The [scorer's page](scorer/README.md) covers the GitHub Action, the pre-commit hook, the limits, and how every rule was tested on work people wrote.

[Two READMEs score zero. Which one would you use?](examples/readme-review/) · [Check changed lines on pull requests](examples/readme-review/readme-review.yml) · [Download the offline editor](https://github.com/Davmunrey/anti-slop-index/releases/download/v0.16.0/anti-slop-editor-0.16.0.html)

### The index

[Choose a library by the problem you need to solve](index/LIBRARIES.md), from a broken quickstart to a menu that opens offscreen. In the [searchable directory](https://davmunrey.github.io/anti-slop-index/directory/#index?area=writing&tier=core), narrow the list by language, license or evidence, then share the search link or export a shortlist as Markdown. To check gaps in the evidence, [query the full source catalog in SQLite](examples/maintenance/source-catalog.md).

<!-- index:start -->

| Area | Entries | Read first | Skill and scorer rules |
|---|---|---|---|
| [Writing](index/writing.md) | 21 | [blader/humanizer](https://github.com/blader/humanizer) | [`anti-slop-writing`](skills/anti-slop-writing/SKILL.md) · [`writing.json`](scorer/rules/writing.json) |
| [Documentation](index/docs.md) | 10 | [evildmp/diataxis-documentation-framework](https://github.com/evildmp/diataxis-documentation-framework) | [`anti-slop-docs`](skills/anti-slop-docs/SKILL.md) |
| [Code](index/code.md) | 13 | [multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills) | [`anti-slop-code`](skills/anti-slop-code/SKILL.md) · [`code.json`](scorer/rules/code.json) |
| [Interface design](index/design.md) | 29 | [anthropics/skills: frontend-design](https://github.com/anthropics/skills/tree/HEAD/skills/frontend-design) | [`anti-slop-design`](skills/anti-slop-design/SKILL.md) · [`design.json`](scorer/rules/design.json) |
| [UI kits and design systems](index/ui-kits.md) | 63 | [twbs/bootstrap](https://github.com/twbs/bootstrap) | none yet |
| [Shipping and launch](index/shipping.md) | 18 | [addyosmani/agent-skills: shipping-and-launch](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/shipping-and-launch) | [`anti-slop-shipping`](skills/anti-slop-shipping/SKILL.md) · [`shipping.json`](scorer/rules/shipping.json) |
| [Charts and diagrams](index/dataviz.md) | 12 | [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) | [`anti-slop-dataviz`](skills/anti-slop-dataviz/SKILL.md) · [`dataviz.json`](scorer/rules/dataviz.json) |
| [Slides](index/slides.md) | 7 | [anthropics/skills: pptx](https://github.com/anthropics/skills/tree/HEAD/skills/pptx) | [`anti-slop-slides`](skills/anti-slop-slides/SKILL.md) · [`slides.json`](scorer/rules/slides.json) |
| [Images](index/images.md) | 3 | [yanliudesign/mono-color-skill](https://github.com/yanliudesign/mono-color-skill) | [`anti-slop-images`](skills/anti-slop-images/SKILL.md) · [`images.json`](scorer/rules/images.json) |
| [Video and motion](index/video.md) | 9 | [Tejashmakwana/motionmaxxing](https://github.com/Tejashmakwana/motionmaxxing) | [`anti-slop-video`](skills/anti-slop-video/SKILL.md) · [`video.json`](scorer/rules/video.json) |
| [Agent reply style](index/chat-style.md) | 8 | [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | [`anti-slop-chat-style`](skills/anti-slop-chat-style/SKILL.md) · [`chat-style.json`](scorer/rules/chat-style.json) |
| [Measurement](index/measurement.md) | 6 | [NVIDIA/SkillEvaluator](https://github.com/NVIDIA/SkillEvaluator) | none yet |
| [Defences](index/defences.md) | 14 | [llvm/llvm-project: AIToolPolicy.md](https://github.com/llvm/llvm-project/tree/HEAD/llvm/docs/AIToolPolicy.md) | none yet |

213 entries in 13 areas. Each repository had at least 500 GitHub stars at its last check. Latest check on 2026-12-21. The [index overview](index/README.md) lists the best-known repositories and says how entries are chosen.

<!-- index:end -->

### Use the skills

Run this in your project and choose the skills to install.

```sh
npx skills add Davmunrey/anti-slop-index
```

[Choose a skill](https://davmunrey.github.io/anti-slop-index/skills/#skill-writing), read it and copy the instructions into a chat. You can also download the full `SKILL.md` or send a teammate a link to that skill.

<!-- skills:start -->

| Skill | Use it when you are | Words |
|---|---|---|
| [`anti-slop-chat-style`](skills/anti-slop-chat-style/SKILL.md) | replying in a chat or agent session | 547 |
| [`anti-slop-code`](skills/anti-slop-code/SKILL.md) | writing, editing or reviewing code | 660 |
| [`anti-slop-dataviz`](skills/anti-slop-dataviz/SKILL.md) | making or reviewing a chart, plot, dashboard figure or diagram | 765 |
| [`anti-slop-design`](skills/anti-slop-design/SKILL.md) | designing or building a web page, app screen or component | 798 |
| [`anti-slop-docs`](skills/anti-slop-docs/SKILL.md) | writing or reviewing developer documentation | 588 |
| [`anti-slop-images`](skills/anti-slop-images/SKILL.md) | writing a prompt for an image model, drawing a picture in code, or reviewing a generated image | 798 |
| [`anti-slop-shipping`](skills/anti-slop-shipping/SKILL.md) | building an app or feature that real users will reach, or when asked whether one is ready to launch | 752 |
| [`anti-slop-slides`](skills/anti-slop-slides/SKILL.md) | writing or building a slide deck or presentation in any format | 696 |
| [`anti-slop-video`](skills/anti-slop-video/SKILL.md) | making a video or an animated film, built in code or prompted from a video model | 724 |
| [`anti-slop-writing`](skills/anti-slop-writing/SKILL.md) | writing or editing prose that people will read, such as documents, emails, posts, READMEs and reports | 793 |

<!-- skills:end -->

Each skill is one Markdown file under 800 words, with its sources credited in the `SOURCES.md` beside it. In the projects we read, a list of banned patterns on its own moved the model to its next default, so each skill starts with what to do and ends with guards against over-correcting.

In Claude Code, install all of them as a plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Or copy one skill by hand:

```bash
git clone https://github.com/Davmunrey/anti-slop-index
cp -r anti-slop-index/skills/anti-slop-writing ~/.claude/skills/
```

In any other agent, paste the body of a `SKILL.md` into the rules file your agent reads, and keep the credit line at the end.

A skill is text that an agent will obey, so read one before you install it, ours included. Ours contain no commands and no links outside this repository, and CI rejects a change that adds either.

## Does it work

This table measures the skills, not the code reviewer, which has [its own numbers](#where-we-stand). When you change a prompt, skill or model, [check individual tasks for regressions](evals/OUTCOMES.md).

<!-- evals:start -->

| Area | Prompts | Score without the skill | Score with it | Size of the replies |
|---|---|---|---|---|
| Writing | 6 | 10.2 (4.8 to 13.4) | 0.0 (0.0 to 0.0) | 282 words without, 290 with |
| Code | 6 | 1.7 (1.7 to 1.7) | 0.0 (0.0 to 0.0) | 27 lines without, 12 with |
| Interface design | 6 | 6.5 (5.2 to 7.5) | 0.1 (0.0 to 0.2) | 133 lines without, 147 with |
| Shipping and launch | 6 | 0.0 (0.0 to 0.0) | 0.0 (0.0 to 0.0) | 119 lines without, 135 with |
| Charts and diagrams | 6 | 7.0 (6.4 to 7.4) | 0.1 (0.0 to 0.1) | 34 lines without, 72 with |
| Slides | 4 | 1.6 (1.2 to 2.4) | 0.0 (0.0 to 0.0) | 45 lines without, 65 with |
| Images | 6 | 2.1 (1.2 to 2.9) | 0.0 (0.0 to 0.0) | 86 words without, 277 with |
| Video and motion | 6 | 5.6 (4.2 to 7.1) | 0.0 (0.0 to 0.0) | 119 words without, 231 with |
| Agent reply style | 6 | 0.4 (0.0 to 1.3) | 0.0 (0.0 to 0.0) | 149 words without, 82 with |

Run [`2026-12-08-sonnet-3runs`](evals/results/2026-12-08-sonnet-3runs/), 3 runs per prompt. Images, Video and motion: run [`2026-12-09-images-video`](evals/results/2026-12-09-images-video/), 3 runs per prompt. Shipping and launch: run [`2026-12-08-shipping`](evals/results/2026-12-08-shipping/), 3 runs per prompt. Each score is the mean of the runs, and the bracket gives the lowest and highest run. Lower scores are better. Every reply is in the run's folder, with the table for each prompt. The code and slides skills changed after the main run; the [evals page](evals/README.md#later-runs) gives their reruns.

<!-- evals:end -->

A lower score shows that the model followed the skill. It does not show that readers prefer the result, and no blind comparison by people has been run yet. [Take part on the comparison page](https://davmunrey.github.io/anti-slop-index/compare/), which hides which reply had the skill. The [issue](https://github.com/Davmunrey/anti-slop-index/issues/9) gives the protocol. Where the rules find nothing to count, as with the [shipping skill](evals/results/2026-12-08-shipping/README.md) and [pictures and films built in code](evals/results/2026-12-10-drawing-film-review/README.md), a separate agent graded the replies blind against a rubric written in advance. [Compare the saved replies offline](evals/README.md#compare-saved-replies-offline) and check the length alongside the score, since longer replies dilute the same number of hits. The [evals page](evals/README.md) gives the other cautions and how to repeat a run on your own model. The [gallery](evals/GALLERY.md) shows twelve pairs of replies, five of them where a skill made things worse or changed little.

## Why an index and not one big merge

The obvious project is to copy every anti-slop prompt on GitHub into one repository. We read the sources first. Long rule sets are followed less closely and cost more, and the two most-starred coding rules files are both under 600 words. The sources contradict each other: one bans comments and another asks for more. Much of it is copies, and licenses differ.

So the project links to the sources with a verdict on each, distils one short skill per area from the rules that several independent sources agree on, and measures what the skills change.

The maintainer directed AI agents to read the listed projects. The reviews describe the files and published evidence, and a link does not mean we ran the software. To check the work, read the [reading notes](research/), see the scorer run on every document here in CI, and [report](https://github.com/Davmunrey/anti-slop-index/issues/new?template=dispute-verdict.yml) a wrong verdict as a bug.

## Contribute

Start with [a first contribution](CONTRIBUTING.md#pick-a-first-contribution). You can reproduce a missed bug, [compare two screenshots](https://davmunrey.github.io/anti-slop-index/reports/#screenshots) or check keyboard access. [CONTRIBUTING.md](CONTRIBUTING.md) also explains how to add a repository, propose a rule or improve a skill. A real defect the reviewer missed, with the fix and the test that guards it, is the most useful case you can send.

Questions and ideas that are not yet an issue go to [Discussions](https://github.com/Davmunrey/anti-slop-index/discussions). If the project is useful to you, star it so other people can find it.

## License and credit

Content (the index, skills, rule sets, prompts and notes) is licensed under [CC BY 4.0](LICENSE). Code is licensed under [Apache 2.0](LICENSE-CODE). Both require credit.

If you copy, republish, translate, bundle or adapt anything here, show this where your readers will see it:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Say so if you changed the material, and keep the credit line at the end of each skill. [NOTICE](NOTICE) has the details. You owe no credit for text, code or designs you produce while using the skills or the scorer.

The repositories in the index belong to their authors and keep their own licenses. This project links to them and does not redistribute them.
