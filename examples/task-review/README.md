# Catch a lost requirement on a pull request

An edit can pass more checks overall and still remove a condition for retrying an export. This [workflow](task-review.yml) compares paired test results and shows exactly which checks went backwards. It runs without a model key.

## Replay the failing case

From this repository, run the checker on the [first documentation trial](../../evals/results/2026-12-12-docs-review/). The command intentionally exits 1. In one reply the instructions allowed a retry without first requiring the status to say **Ready**.

```sh
python3 evals/check_outcomes.py evals/results/2026-12-12-docs-review/outcomes-1.json --fail-on-regression
```

| Case | Check | Times tested | New failures | Fixes | Failed both |
| --- | --- | ---: | ---: | ---: | ---: |
| `error` | `ready-before-retry` | 3 | 1 | 0 | 0 |

Replace `outcomes-1.json` with `outcomes-2.json` to see the revised trial pass. Add `--json` to find the run numbers. The two trials have different sample sizes. Compare the candidate and baseline within each trial.

## Try it in another repository

1. Copy [task-review.yml](task-review.yml) to `.github/workflows/task-review.yml`.
2. Save the [example results](../../evals/OUTCOMES.md#try-two-runs) as `outcomes.json` in the repository root and open a pull request. Open the **Review task results** summary in Actions.
3. Look for the lost `api` check in run 1. The candidate passes four of six checks, up from three, yet the job fails. Change the candidate's first `api` result to `true` in the demo and rerun by pushing the corrected example.
4. Replace the sample with [paired results](../../evals/OUTCOMES.md#record-your-own-results) from your tests. Keep the baseline fixed while you compare alternatives.

Only changes to `outcomes.json` trigger this example. The report depends on the accuracy of those results. For a required check, produce them in CI from a trusted baseline and the proposed change. Missing or invalid input fails the job. The summary can include case and check IDs, counts, token usage and tool calls. Keep private data out of IDs. The workflow never needs prompts or raw answers.
