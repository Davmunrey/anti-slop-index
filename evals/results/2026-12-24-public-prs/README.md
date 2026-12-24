# The free review on 50 public pull requests

[Code Review Bench](https://github.com/withmartian/code-review-benchmark) by Martian lists 50 pull requests from Sentry, Grafana, Keycloak, Discourse and Cal.com. For each one it publishes the real problems that people confirmed. It is MIT licensed. This folder runs our free model review, and only ours, on the same changes. It holds no result of any other product. No score exists yet.

## What runs

[cases.json](cases.json) names each pull request and the commit it pointed at on 24 December 2026. The [workflow](../../../.github/workflows/public-prs-bench.yml) reviews each one with `scorer/pr_model.py` and the settings of the [free model review](../../../examples/pr-review/model-review.md): `qwen3:14b`, the recall prompt, three samples, temperature 0.7 and the same size limits. It stops if a pull request moved. When the model gives no usable answer, the review counts as one with no findings, because that is what a user would see. It costs nothing on a public repository.

```sh
python3 -I evals/results/2026-12-24-public-prs/run.py candidates reviews.json candidates.json
```

`candidates.json` has the shape that Martian's judge reads. Add `--open` for only the findings that the comment shows open.

## Limits

- The review reads at most 16 hunks and 32 KiB. We rebuilt the 50 patches with Git: they hold 1,564 hunks, and the review would send 680 of them (43%). It reads 16 of the 50 pull requests whole. A bug in the rest cannot be found.
- The pull requests are public and most are old, so a model may have seen them. This is a second score, never a replacement for a frozen holdout.
- Martian compares meaning with a model as judge. A label by another judge is not the same score.
- Do not tune on these pull requests, and score each setup once.
