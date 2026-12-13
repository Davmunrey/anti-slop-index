# Bring prior review decisions to a new change

An agent reviewing checkout can look up the exact shipping example on which two past proposals disagreed. The team's choice tells the agent where to start. Verify that the current order still qualifies for free shipping.

## Make a brief for one repository

1. Open the [review console](README.md) and choose **Analytics**. Select the repository and import period, then choose **Export JSON**. Keep the download in a private folder outside the project.
2. Run the command below from the root of a trusted Anti-Slop Index source checkout with Python 3.9 or later. Replace the filename and repository label with yours.
3. Read the Markdown in the terminal. Give your agent only the parts you approve for this project. For example, ask it to reproduce the earlier disagreement and check the same input against the current change.

```sh
python3 -m scripts.review_memory "$HOME/Downloads/anti-slop-reviews.json" --repo example/checkout
```

To try this with sample history, open [the demo](https://davmunrey.github.io/anti-slop-index/console/), select **Compare two shipping proposals** and **Prefer B**. Export before reloading. The brief includes this decision.

> Preferred B `68977b914508` against base `452353459df5` (review 3). Base example 3 (A mismatch, B match).

Read example 3 in `anti-slop.contracts.json` at that base. A later manifest can number a different order as example 3. See [how to compare the same example](../pr-review/README.md#compare-the-same-business-example).

## Read the evidence

- The exact repository label selects a single project from one team's export. The dates cover imports in UTC. Re-export after changing a decision. A saved copy outlives the console's retention policy.
- Up to ten recurring rules appear. Each rule counts once per distinct head commit across both sides and all decision states. Seeing the same commit alone and again in a pair adds no repetition. A recurring rule is a prompt to investigate, even if a reviewer dismissed an earlier report.
- The five most recent choices show accepted revisions and explicit preferences. The brief includes up to five rule IDs on the chosen side and three differences between recorded base examples per pair. A missing result stays **not checked**. An accepted pair with two different commits and no preference supplies no choice.
- Business replays and identified pages of multipage reports stay out of the findings and choices. Older reports may lack page metadata. Check the original comparison when coverage is limited.

The command reads local files and prints to standard output. It does not update agent instructions, disable checks, contact a model or upload data. The brief includes the repository label, short commit IDs, review IDs and rule IDs. It omits paths, free-form labels, code, model names and diagnostics. Inspect these identifiers before sharing. A choice records a local decision. Check GitHub for the merge and run the project's own tests.

To ask about a single rule or bring earlier decisions to an incoming report, [query the same export](../pr-review/team-feedback.md).

## Include optional model costs

Use a separate [Trazum usage log](trazum.md) for this project's `slop-code advise` calls within the selected period. The log carries no repository or PR identifier. You choose which log belongs to the project. Skip this step if the log mixes projects.

With Trazum CLI 3.0.6 installed, run the following in a terminal without provider credentials. Use fresh private filenames. The first command reads the existing log and writes a local receipt.

```sh
umask 077
usage="$HOME/.anti-slop/checkout.jsonl"
bill="$HOME/.anti-slop/checkout-bill.json"
trazum bill "$usage" --by day > "$bill" &&
  python3 -m scripts.review_memory "$HOME/Downloads/anti-slop-reviews.json" \
    --repo example/checkout --trazum "$bill"
```

The brief accepts a [Trazum v1 receipt](https://github.com/TrazumAPP/Trazum/blob/v3.0.6/packages/core/src/receipt.ts) with a dated span inside the export window. Every priced line must carry the `anti-slop-advise` label. The brief prints the recorded input and output token counts for priced calls and their estimated USD subtotal. Check the receipt for cache accounting, missing rates and other gaps.

With no receipt or only unpriced calls, the estimate is unavailable. A priced call can have a recorded estimate of zero. Compare estimates with the provider's bill. The log can miss charged requests and cannot tell you what it cost to generate a patch or which PR used the tokens.
