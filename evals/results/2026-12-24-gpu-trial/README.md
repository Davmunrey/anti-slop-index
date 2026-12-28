# One paid trial on a rented GPU

The [free model review](../../../examples/pr-review/model-review.md) runs on a CPU and stays free. This trial asks two questions that a CPU cannot answer in reasonable time:

1. How many seconds and how much money does one review take on a GPU, with the cold start included?
2. Does a larger open model name the right cause more often, with the same prompt, samples and guardrails?

**The trial ended on 28 December 2026.** The final score used [106 frozen bugs](#the-final-score-106-frozen-bugs), read once. `qwen3.8:27b` with reasoning named the right cause of 25 and the model in use of 17. Chance could explain that gap (p = 0.22), so we do not say that the larger model finds more bugs. It did explain them far better: 22 against 2 under the strict rule, which also asks for the mechanism and the consequence. It wrote a fifth of the findings, and 29% of them were correct, not 4%. On 93 development bugs the gap in right causes had been larger, 24 against 13. A larger model without reasoning did not help.

## Results

A run scores a bug when a claim within three lines of it names the right cause. "Strict" also asks for the right mechanism and consequence. Agents that were not told which model wrote a claim labelled each one next to the known cause and the code. A second blind reading of 20 claims from the first set agreed on 19, and separate labels for 55 claims of the second set agreed on all 55, or 53 under the strict rule.

First set, 42 bugs, three samples:

| Model | Right cause | Strict | Findings | Correct findings | Seconds per file | Booked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `qwen3:14b`, the model in use, A10 | 5 | 1 | 203 | 2.5% | 25 | $0.65 |
| `qwen3.8:27b`, L40S | 4 | 2 | 81 | 4.9% | 8 | $0.46 |
| `qwen3:14b` with reasoning, A10 | 8 | 1 | 155 | 5.2% | 170 | $3.84 |
| `qwen3.8:27b` with reasoning, L40S | 9 | 7 | 54 | 16.7% | 219 | $7.52 |

Second set, 49 newer bugs. The money left did not cover all 164, so `sample` took 49 of the 71 in the first batch, eight or nine from each of six languages:

| Model | Right cause | Strict | Findings | Correct findings |
| --- | ---: | ---: | ---: | ---: |
| `qwen3:14b`, three samples, on a free runner | 8 | 3 | 200 | 4.0% |
| `qwen3:14b`, the first of those samples | 5 | 1 | 106 | 4.7% |
| `qwen3.8:27b` with reasoning, one sample, L40S | 10 | 7 | 36 | 27.8% |

Over both sets, against three samples of the model in use, `qwen3.8:27b` with reasoning named 19 causes of 91 and not 13. It found 14 that the other missed and missed 8 that the other found (exact McNemar p = 0.29). Under the strict rule it was 14 against 4 (13 gained, 3 lost, p = 0.02). That last margin is fragile. The two labels in dispute in the second set both belong to `qwen3:14b`, and with the other reading it is 14 against 6 (p = 0.08). It wrote 90 findings and not 403, and 21% were correct and not 3%.

**Time and cost.** With reasoning and one sample, a file took 63 seconds on an L40S and booked about 5 cents. A cold start adds about 45 seconds for the server and the weights. With `qwen3:14b` without reasoning, [three cold reviews](https://github.com/Davmunrey/anti-slop-index/actions/runs/51605160733) of one change of five hunks took 134 to 136 seconds each on an A10, for about 7 cents at most. These two sets booked 17.38 dollars, and the whole trial 26.80. Modal gave no billing report to compare it with.

**Limits.**

- A finding counts as correct only when it names the known bug. A finding about another real bug counts as wrong, for every model, because nobody read those.
- A long answer can run out of tokens and return nothing: 22 of 129 requests in the first set and 7 of 50 in the second. In the second set those files count as misses. In the first set, 12 files lost at least one of three answers, 4 of them lost all three, and the rest were scored on what was left.
- The second set is one batch, balanced by language, and its larger model had one sample against three. It is not a score for unseen code.
- Nobody read these 71 commits twice before the run. The labeller compared the parent commit for the 37 bugs with a claim nearby, found that `apache/datafusion@8cf70ec76c6f` had the bug before the commit, and could not settle `astral-sh/uv@9b635cfe8d7c`. Both stay in the count. The other 12 bugs were not compared.
- The trial did not run `qwen4:35b-a3b` or `qwen3-coder-next`.
- The first full run stopped at the fifth of eight shards, because its answer was longer than Modal returns from a spawned call. It is not scored.

The runs come from GitHub Actions: [1](https://github.com/Davmunrey/anti-slop-index/actions/runs/51619478946), [2](https://github.com/Davmunrey/anti-slop-index/actions/runs/51625095084), [3](https://github.com/Davmunrey/anti-slop-index/actions/runs/51625173823), [4](https://github.com/Davmunrey/anti-slop-index/actions/runs/51632677289) for the first table and [this one](https://github.com/Davmunrey/anti-slop-index/actions/runs/51677704675) for the sample. The fourth ends as failed because the workflow rejects a full run with failed requests; all its shards finished. The findings, labels and known causes are in [first-42](first-42/) and [sample-49](sample-49/):

```sh
d=evals/results/2026-12-24-gpu-trial/sample-49
slop-code bench $d/truth.json $d/qwen3-14b-3-samples.json $d/qwen3.8-27b-think-1-sample.json \
  --labels $d/labels.json --tolerance 3 --markdown
```

## The development comparison: 93 more bugs

On 28 December 2026 the owner approved up to 8 more dollars. `sample` then measured `qwen3.8:27b` with reasoning on the two batches that nobody had read, 43 and 50 bugs. The pinned reviewer, the settings and the single sample are those of the second set.

| Model | Right cause | Strict | Findings | Correct findings |
| --- | ---: | ---: | ---: | ---: |
| `qwen3:14b`, three samples, on a free runner | 13 | 4 | 396 | 3.3% |
| `qwen3.8:27b` with reasoning, one sample, L40S | 24 | 21 | 92 | 26.1% |

The larger model found 15 bugs that the other missed and missed 4 that the other found (exact McNemar p = 0.019). By the rule below, it finds more bugs. Under the strict rule it gained 17 and lost none (p < 0.001).

- **Without older faults:** 3 bugs were already in the parent commit. Without them it is 24 against 13 of 90, with the same p. Without the 2 unclear ones too, it is 23 against 13 of 88 (p = 0.03).
- **With the 91 bugs above:** 43 against 26 of 184, with 29 gained and 12 lost (p = 0.01). Those bugs chose the model, so this figure is secondary.
- **Lost answers:** 5 of 94 requests to the larger model ended without an answer, and 1 of the 282 to the other. They count as finding nothing. One more answer of `qwen3:14b` was not valid.
- **Time and money:** 55 seconds a file, and 4.30 dollars booked for the 93 bugs, about 5 cents each.

**How much the labels matter.** This check was not in the rules. A second blind reader labelled 80 of the 185 claims again: every claim marked valid, the 12 invalid ones that the first reader called borderline, and 31 others. They agreed on 75, and on 79 under the strict rule. With the second reader's labels it is 25 against 14 (p = 0.03), and 20 against 4 strict. The main figure does depend on where the line is drawn, and two labels are enough to change it. The second reader marked `2a539e692712a3ca` and `ed0c99d6456403ad` valid. With only those two changes it is 24 against 15 (p = 0.08). In the other direction, the first reader accepted `51f03e7431ef2ef0`, which the second rejected and which seems to reverse what the code does. With only that change it is 24 against 12 (p = 0.008). If all 12 borderline claims counted as valid, it would be 26 against 22 (p = 0.57), because `qwen3:14b` wrote 10 of them: it more often points at the right code without saying what is wrong. The strict count has no such doubt.

**Rules.** They were fixed on 28 December 2026, before the larger model read either set and before anyone read a claim about them. The runs of the model in use came first or were already under way: [51698149321](https://github.com/Davmunrey/anti-slop-index/actions/runs/51698149321) on the 43 bugs, whose log shows how often a finding was near the bug, and [52255910230](https://github.com/Davmunrey/anti-slop-index/actions/runs/52255910230) on the 50. Another [run](https://github.com/Davmunrey/anti-slop-index/actions/runs/51739195886) printed the answers for the 43, to save them to a file.

- **Main figure:** bugs with the right cause, not the strict count, out of 93, compared with the exact McNemar test. We say that the larger model finds more bugs only if p is below 0.05. The strict count and the share of correct findings come next to it.
- **Baseline:** every finding of the three samples counts, as in the earlier comparison.
- **Older bugs:** the 91 above count only in a second, pooled figure, because they chose the model.
- **Labels:** one reader labels the claims of both models mixed together, without knowing which model wrote them, and marks each bug that was already in the parent commit. The main count keeps those bugs, and a second one leaves them out for both models.
- **Lost answers:** a request that ends without an answer finds nothing, for both models.
- **Early stop or repeat:** the first completed run of a case counts. If some cases are never read, both models are compared on the cases that both read, and we give that number. A case whose run hangs counts as never read. All 93 cases were read once, so this was not needed.

**Limits.**

- These are development bugs, one per file, and the model saw only that file's change. This is not a score for unseen code, and no frozen set had been used by then.
- The reader compared the parent commit for the 80 bugs with a claim nearby. The other 13 were not compared. [parents.json](next-93/parents.json) holds the result for each bug, and [reasons.json](next-93/reasons.json) the reason for each label.
- The reader doubts the known cause of two bugs, `google/shaka-player@5ee6a4d2f541` and `Textualize/textual@c6aeb1ee01c7`. Both stay in the count.
- A finding about another real bug counts as wrong, for both models.

The larger model ran in [this run](https://github.com/Davmunrey/anti-slop-index/actions/runs/52264341102) and [this one](https://github.com/Davmunrey/anti-slop-index/actions/runs/52264415594). The findings, labels and known causes are in [next-93](next-93/):

```sh
d=evals/results/2026-12-24-gpu-trial/next-93
slop-code bench $d/truth.json $d/qwen3-14b-3-samples.json $d/qwen3.8-27b-think-1-sample.json \
  --labels $d/labels.json --tolerance 3 --markdown
```

## The final score: 106 frozen bugs

On 28 December 2026 the owner approved up to 7 more dollars to score the winner once on 106 bugs that no reviewer had read and nobody had tuned on. The [rules](https://github.com/Davmunrey/anti-slop-index/blob/1e46c2d9a89b0368b0b11b8da31610845791439e/evals/results/2026-12-13-free-model/README.md#rules-for-the-third-frozen-set) were fixed before any model read the set.

| Model | Right cause | 95% interval | Strict | Findings | Correct findings |
| --- | ---: | ---: | ---: | ---: | ---: |
| `qwen3:14b`, three samples, on a free runner | 17 (16%) | 10–24% | 2 | 456 | 3.7% |
| `qwen3.8:27b` with reasoning, one sample, L40S | 25 (24%) | 17–32% | 22 | 86 | 29.1% |

- **Main figure, right cause:** the larger model found 20 bugs that the other missed and missed 12 that the other found (exact McNemar p = 0.22). That does not show that it finds more bugs.
- **Strict:** 21 gained and 1 lost (p < 0.001). When `qwen3:14b` names a cause, it rarely says how the code fails.
- **Second figure, only findings marked `bug`:** 19 (18%, interval 12–26%) against 15 (14%, 9–22%), p = 0.58, and 19 against 1 strict. 39.6% of 48 findings were correct, against 3.5% of 430.
- **Lost answers:** 13 of 112 requests to the larger model ended without an answer and count as finding nothing. The other model lost none.
- **Time and money:** 58 seconds a file, and 5.12 dollars booked.

**Labels.** Two blind readers labelled all 187 claims within three lines of a bug. They disagreed on 8, on the right cause for 6 and on the strict label for 2, and a third reader settled those. With the first reader alone the right cause is 25 against 18 (p = 0.30), and with the second 28 against 17 (p = 0.06). None passes 0.05. The strict count is 22 or 24 against 2.

The agent that reviewed these results questioned four vague claims of `qwen3:14b` that both readers accepted: `b063419f0e603c6c`, `c16a67b241c8b541`, `83b4c673c5c4924e` and `235fdb3ce2a9c97d`. Without them it would be 25 against 13 (p = 0.04). They were picked after seeing the result, so the labels and the conclusion stay.

**Limits.** The larger model still missed three of every four bugs, and about seven of ten findings did not name the known bug. A finding about another real bug counts as wrong, for both models. The set is spent: a new setup needs new bugs. The projects are public, so either model may have seen a later fix in training. The readers were agents, and no person has checked the cases or the labels.

The larger model ran in [this run](https://github.com/Davmunrey/anti-slop-index/actions/runs/52292209118) and the baseline in [this one](https://github.com/Davmunrey/anti-slop-index/actions/runs/52284727976). The findings, the known causes, the settled labels and what each reader wrote are in [frozen-106](frozen-106/):

```sh
d=evals/results/2026-12-24-gpu-trial/frozen-106
slop-code bench $d/truth.json $d/qwen3-14b-3-samples.json $d/qwen3.8-27b-think-1-sample.json \
  --labels $d/labels.json --tolerance 3 --markdown
```

`sample` accepted the set only with that setup, and [budget.py](budget.py) refuses any other before it books money. The run used a newer commit of pull request 271, which knows the set. The prompt, the hunks and the token limit are the same.

## What it runs

The [workflow](../../../.github/workflows/gpu-trial.yml) checks out the benchmark at one pinned commit of [pull request 271](https://github.com/Davmunrey/anti-slop-index/pull/271) and uses its runner unchanged. The settings are those of the free review: the recall prompt, three samples (or one, to save money) at temperature 0.7, three lines of context and up to 16 hunks in a request. One setting is newer: a badly copied quote is repaired instead of losing the finding, for every model. Without it, a model that copies better would look like one that reviews better. The server is the same Ollama release. All the code under review is public, and the comparisons before the final score use only development cases: the [42 introducing commits](https://github.com/Davmunrey/anti-slop-index/pull/269) first, as a filter, and then the [164 newer ones](https://github.com/Davmunrey/anti-slop-index/pull/275) for the current model and the best candidate. Nobody has read 144 of those 164 a second time, and about one in four of these may blame the wrong commit, so whoever labels them checks that first. The two older frozen sets never leave the repository, and the third was open to the final score only.

| Model | Size | License | GPU |
| --- | ---: | --- | --- |
| [`qwen3:14b`](https://ollama.com/library/qwen3), the model in use | 9 GB | Apache 2.0 | A10, 24 GB |
| [`qwen3.8:27b`](https://ollama.com/library/qwen3.8:27b) | 19 GB | Apache 2.0 | L40S, 48 GB |
| [`qwen4:35b-a3b`](https://ollama.com/library/qwen4:35b-a3b) | 37 GB | Apache 2.0 | L40S, 48 GB |
| [`qwen3-coder-next`](https://ollama.com/library/qwen3-coder-next) | 52 GB | Apache 2.0 | A100, 80 GB |

The order is fixed before the first run. `smoke` reviews one case three times, each in a new container, and gives the cold start. `full` reviews the whole set. `sample` spends most of what is left on one answer for each of some cases of a set. [budget.py](budget.py) shuffles the cases by a hash that was fixed before the first sample ran, and takes the languages in turn. Rare languages therefore weigh more than in the set, so compare models on the same sampled cases only. A second sample would start with the same cases. Then someone labels the claims without knowing which model wrote them, as in the [earlier study](../2026-12-13-free-model/). A score by location alone does not count, because a model often points at the right line for the wrong reason.

## How it stays inside the approved money

- [budget.py](budget.py) stops at 28.60 dollars over all runs. The owner approved 20 on 24 December, 8 more on 28 December, when 17.38 were booked, and later that day up to 7 more, when 21.68 were. The limit was 18 and then 25 before. It books the most a call can cost before the call starts and refuses a call that could pass the limit. Prices come from the [Modal price list](https://modal.com/pricing) on 24 December 2026.
- Each call has a time limit, there are no retries, and one container runs at a time. An idle container stops after 20 seconds.
- A call that hangs stops the whole run and its container, and its full amount stays booked.
- The weights live in the container image. The trial creates no storage volume, which would be billed outside the account's spend limit.
- The trial closes on 30 December 2026. Modal drops an idle ledger after seven days, and an empty one would allow the money again.
- The account has its own limits as a second barrier. Its usage limit is 28 dollars of real use in a month, and the ledger overstates use.

The ledger counts waiting time and the highest CPU and memory use, so it overstates the bill. The `report` action prints it next to what Modal billed.

## How the secrets stay safe

`MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` reach one step of one job. The workflow only starts by hand and only runs on the default branch, so a fork or its pull requests cannot read them. They are repository secrets, so someone with write access could still reach them. The owner deletes them and revokes the token when the trial ends. The Modal client is installed from pinned digests. The GPU container has no secret, no network and no public address: the model server listens on the loopback interface, next to the runner.
