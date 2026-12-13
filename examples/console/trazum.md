# Track optional model reviews with Trazum

Use [Trazum](https://github.com/TrazumAPP/Trazum) to estimate the API cost of `slop-code advise` calls. The export is off by default. Local comparisons and console imports need no model or provider key. The console does not collect usage logs.

## Record one review

Use [the CLI](README.md#start-locally) in a trusted clone. On Linux or macOS, choose a private folder outside the repository. This example uses OpenAI. Set `REVIEW_MODEL` to an available model ID and choose two local commits with a small diff.

```sh
mkdir -p -m 700 "$HOME/.anti-slop"
usage="$HOME/.anti-slop/advice.jsonl"
slop-code advise --provider openai --model "$REVIEW_MODEL" \
  --base main --head HEAD --show-request
```

Inspect the destination and code in the [preview](../pr-review/models.md#preview-a-patch). If you approve, load `OPENAI_API_KEY` from your secret manager. Replace `PREVIEW_ID` with the printed ID. Each send can cost money.

```sh
slop-code advise --provider openai --model "$REVIEW_MODEL" \
  --base main --head HEAD --send PREVIEW_ID --trazum-usage "$usage"
```

Only `--send` accepts `--trazum-usage`. Each usable response adds one [JSON line](https://github.com/TrazumAPP/Trazum/blob/v3.0.6/docs/usage-logs.md) with the UTC timestamp, requested model, fixed label `anti-slop-advise`, interactive flag and token counts. The log excludes prompts, patches, answers, paths and API keys. Avoid sensitive model names.

The CLI creates the file with mode `0600`. To append, use a regular file you own with the same permissions, a single hard link and no symlinks in its path. A nonempty file must end in a newline. A failed request can leave an empty file. Check warnings for missing counts or write errors. A missing row does not rule out a charge. Avoid repeating a paid request to repair the log.

## Check the estimate

Use the [Trazum CLI](https://github.com/TrazumAPP/Trazum/tree/v3.0.6/packages/cli) with Node.js 20 or newer. Run these commands in a fresh terminal without provider credentials.

```sh
usage="$HOME/.anti-slop/advice.jsonl"
trazum conform "$usage"
trazum bill "$usage" --by day
trazum profile "$usage" --max-usd 5
```

The first command checks the log format. For Gemini logs, skip `conform`. In Trazum 3.0.6 its [validator](https://github.com/TrazumAPP/Trazum/blob/v3.0.6/packages/core/src/conform.ts#L149-L199) rejects Gemini's native `usageMetadata` even though the [billing parser](https://github.com/TrazumAPP/Trazum/blob/v3.0.6/packages/core/src/usage.ts#L926-L981) reads it.

`bill` groups costs by day. `profile` checks a sample $5 budget across the whole file after the calls have run. It cannot stop a request.

Check pricing gaps before relying on a total. A proxy alias or deployment name may hide the actual model. Unpriced calls fall outside the estimate. The export omits service tiers and discounts. Compare the estimate with your invoice, especially on a subscription.
