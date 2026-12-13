# One review workflow for maintainers, teams and contributors

Decision on 13 December 2026 for the code review work in [the project roadmap](https://github.com/Davmunrey/anti-slop-index/issues/31).

**Run the three tracks together.** A maintainer writes an expected price or eligibility rule. Two proposed fixes face the same example. A reviewer can identify the exact disagreement, turn it into a small invented pair and check both versions locally. A contributor can send that pair back for a regression test after removing private details.

## The next 90 days

| Period | Work across all three tracks | Evidence for the next decision |
| --- | --- | --- |
| Days 1–30 | Check the boundary, compare A and B in the [team console](../../../examples/console/) and [replay a small pair](../../../examples/maintenance/). | Keep a failing original, a clean correction and the numbered example. |
| Days 31–60 | Recruit three projects and three teams with permission. Observe ten newcomers separately. | Label changes in advance. Record all decisions, unsuccessful attempts and coverage gaps. |
| Days 61–90 | Repeat on new revisions, verify the cited examples and turn independent reports into tests. | Publish aggregate results with consent. Use the separate targets below to decide what to improve. |

Use the [offline scorecard](scorecard.md) to record the three trials in one local file. A demo, a page decision or a CLI retry cannot count as a new participant. A failed trial changes the work for that track. A successful trial on another track cannot cancel it out.

## What each track measures

### A. Verify business rules

- Days 1–30. Catch boundary errors using existing Python assertions and JS or TS fee examples. Publish the clean rewrites and the misses.
- Days 31–60. Collect 20 previously unseen changes from at least three consenting projects. Have a maintainer label each change before the checker runs. Include ten regressions and ten correct rewrites.
- Days 61–90. Repeat on a second revision. Count detected regressions, false alarms, skipped inputs and incomplete checks separately.

Expand only if at least eight regressions surface, all ten controls are checked without alarms and two projects use it again. Otherwise publish the failures and fix the most common gap.

### B. Help teams choose between two changes

- Days 1–30. Preserve the failed example through import and export. Distinguish the base requirement from a new expectation.
- Days 31–60. Ask three teams to review five genuine pairs each. Randomize which proposal appears first. Record decisions on complete pairs separately from pages and retries.
- Days 61–90. Compare time to a justified decision with and without the case reference. Have a second reviewer check the cited evidence.

Invest if two teams return and at least 12 of 15 decisions cite the right evidence. Stop if duplicate or incomplete reports distort counts.

### C. Grow through open source contributions

- Days 1–30. Offer one local command to check a known error and its correction. Keep issue drafts local.
- Days 31–60. Observe ten first-time users trying it without help. Count successful reproductions within five minutes and the step where others stop.
- Days 61–90. Turn external bug reports into small, consented pairs of a regression and a clean control. Publish results with the next release.

Expand distribution if eight users succeed and two independent reports become reproducible tests. Otherwise fix onboarding first.

These thresholds are proposed product decisions. No customers or community members took part in the local measurements below. Track participation through voluntary reports. Keep private source, prices and prompts out of reports.

## What we tested

From a trusted checkout with Python 3.9 or later, run the [trial](check.py). CI runs the same command on each pull request. It uses the standard library and the local checker. It never runs the sample programs or contacts a model.

```sh
python3 evals/results/2026-12-13-review-roadmap/check.py
```

| Trial | Before, at [70b7022](https://github.com/Davmunrey/anti-slop-index/tree/70b70220e31f4b168c8743653e8e4bd08140b771) | With the changes |
| --- | --- | --- |
| A · Two subscription fee implementations in each of JS and TS | 0 of 28 predictions completed | 28 completed. The two wrong prices in each language were flagged. The other 24 predictions stayed clear. |
| A · Python eligibility with two implementations | 0 of 8 assertions compared | 8 compared. One wrong answer traced to its test. The other seven stayed clear. |
| B · Pass the shipping report through the console upload and import functions | Lost the failing case reference | Kept base example 3 on proposal A. Proposal B stayed clear. |
| C · Replay the bundled pairs from the CLI | The catalog described the cases. The new option returned exit 2. | 12 original findings reproduced at the expected lines. All 12 corrections passed. |

The subscription rules use a different example from the shipping tests. An inactive account pays zero. Active accounts pay zero through five seats, 900 cents through twenty and 1,900 cents above twenty. The incorrect implementation moves both boundaries by one. The control checks the highest tier first. Python checks the first paid seat separately. Its assertions cover a bare predicate, negation, identity and reversed equality.

The 36 predictions and comparisons share a small set of conditions. The five disagreements include the same two mistakes in two languages. They measure coverage of those expressions, with no estimate of accuracy on other projects. The handoff trial tests data retention. It cannot establish that reviewers decide faster. The catalog exercise replays published examples, so it cannot establish adoption.

To reproduce the earlier column, copy only this script to the same relative path in a separate checkout at the linked commit. The trial runs all four rows and exits 1 if any expected outcome is missing. Exit 0 means the current outcomes matched.

## What the alternatives change

The [2026 Stack Overflow survey](https://survey.stackoverflow.co/2026/ai/data) reports that 6,872 of 14,304 respondents trust AI output when they can verify it easily. In a separate question, 40.5% already use AI for code review, pull requests or design decisions. This is a reason to test verification. Willingness to pay remains unknown.

| Alternative, checked 13 December 2026 | Evidence from the product | Implication |
| --- | --- | --- |
| [CodeRabbit](https://www.coderabbit.ai/blog/pre-merge-checks-built-in-and-custom-pr-enforced) | Teams can express review rules in ordinary language. [Essentials](https://www.coderabbit.ai/pricing) lists one dollar per review unit and includes slop detection. | A generic promise to find slop already has competition. Lead with the specific amount charged at a boundary. |
| [Greptile](https://www.greptile.com/docs/introduction) | Uses a repository graph for context. [Pro](https://www.greptile.com/pricing) lists one dollar per credit, with 1, 3 or 10 credits per review by tier. | Show exactly which related calls and tests were checked. Review sizes and services differ, so unit prices alone cannot establish savings. |
| [Semgrep Community Edition](https://semgrep.dev/products/community-edition/) | Runs local static rules without a login. | Local execution is useful but easy to find elsewhere. Make it easy to bring an expected result from a test. |
| [CrossHair](https://crosshair.readthedocs.io/en/latest/diff_behavior.html) | Looks for inputs where two Python functions behave differently. | A difference can be intentional. Tie findings to a requirement the maintainer already accepted. |
| [Promptfoo](https://www.promptfoo.dev/docs/guides/evaluate-coding-agents/) | Evaluates coding agents and can check [provider-reported costs](https://www.promptfoo.dev/docs/configuration/expected-outputs/deterministic/#cost). | Compare the patches against one baseline. A review bill cannot identify what it cost to generate each patch. |

This comparison uses public documentation and list prices. We did not run competing products on the sample.

## How the tracks depend on each other

B makes the strongest case when a team routinely has two proposals. Its biggest risk is that comparing incomplete reviews rewards a proposal that was checked less. The [viewer](../../../examples/amplify/) can show missing evidence. The [console](../../../examples/pr-review/pages.md) still treats distinct page summaries as separate records. Keep page-level decisions out of any claim about win rates.

C is the fastest route to a first result. A successful demo can still leave a user with no usable check in their own code. The [root Action](../../../action.yml) scores text. Use the [review workflow](../../../examples/pr-review/) to check a pull request. Consider a separate [Marketplace listing](https://docs.github.com/en/actions/how-tos/create-and-publish-actions/publish-in-github-marketplace) after observing the first installations.

A works on a single change and gives B a reason to show a preference. Its risk is narrow syntax support. An unrecognized expression can leave a claim unchecked. Keep runtime tests and show the gaps. Use reports from C to prioritize new expressions, then replay each regression and its correction through A and B.
