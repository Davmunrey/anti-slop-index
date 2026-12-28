# Score a free model and the scanner on the same 59 fixes

This study asks whether an open-weight model running on a free GitHub runner finds more of the 59 known regressions than the scanner, and at what precision. Each reviewer works in two modes.

In pull request mode, the reviewer sees the change that undoes each fix, with 12 lines of context. That change brings the defect back, so the reviewer sees what a reviewer of the original change saw near the defect. Commercial reviewers are measured on pull requests in the same way. The scanner reports only on the lines this change adds.

In whole file mode, each reviewer reads the original file of each fix. The scanner reads it whole. The model reads a file longer than 20 KiB in chunks, which applies to 23 of the 59 files. Neither sees the labelled lines, the cause or the test.

The 59 fixes are the [48 project pairs and the 11 Day.js pairs](../2026-12-13-projects/). Earlier work read these cases while tuning rules, so they are development data. A score here guides the work. It is not a claim about unseen code.

## Run it

Start the [Free model benchmark](../../../.github/workflows/free-model-bench.yml) workflow from the Actions tab. Choose the development fixes or the frozen holdout, an Ollama model tag, the modes, the prompt, the number of samples, the temperature and the vote. Tick `product` to send hunks as the free model review does: 3 lines of context, up to 16 hunks in a request, 4096 output tokens and findings on changed lines only. The workflow:

1. Refuses a vote higher than the number of samples before it starts any job.
2. Downloads the original and the fixed version of each file from `raw.githubusercontent.com` and keeps each only if its Git blob ID matches the frozen manifest.
3. Runs the scanner with the pinned linters in both modes.
4. Installs the pinned Ollama release after checking its SHA-256, pulls the model and reviews with `--json-mode --no-think` in one job for each mode and shard, 16 jobs for both modes. A lost runner then costs one shard.
5. Scores both reviewers with `slop-code bench`, once with exact lines and once with a tolerance of three lines, and writes the tables to the job summary. Each model finding counts at the first line of its quote, as each scanner finding counts at one line.
6. Fails the report if a shard is missing, a file was skipped or a request to the model failed. The tables stay in the summary for diagnosis.

A public repository pays nothing for these minutes. No job needs a secret.

To run it locally, start Ollama, then run each step of the [runner](run.py) from the repository root.

```sh
python3 -I evals/results/2026-12-13-free-model/run.py fetch bench
python3 -I evals/results/2026-12-13-free-model/run.py scanner bench bench/scanner-diff.json --mode diff
python3 -I evals/results/2026-12-13-free-model/run.py model bench bench/model-diff.json --model qwen3:14b --mode diff \
  --prompt recall --samples 3 --temperature 0.7 --changed-only --json-mode --no-think
slop-code bench bench/truth.json bench/scanner-diff.json bench/model-diff.json --markdown
```

Put `--set holdout` before each command to use the frozen holdout. Score each setup on it once, and never tune on what it shows.

## Compare prompts on commits that introduce a bug

The review named the right cause for 8 of 50 [introducing commits](../2026-12-15-introduced/#results). It often looked near the defect and named another problem. Two experimental prompts ask a different question from the recall prompt, which lists defect types.

- `consequence` asks what each change does to an input or caller that worked before, and assumes the author meant the change.
- `effects` asks the same, and makes the model write the old and new behaviour before its findings. The runner drops those notes, and the findings pass the same checks as before.

These rules were fixed before any run.

1. Run `recall`, `consequence` and `effects` on the 42 [development cases](../2026-12-24-introduced-dev/), with `product` ticked, `qwen3:14b`, three samples and temperature 0.7. The two frozen sets stay closed. The [162 cases of the three `introduced-more` sets](../2026-12-24-introduced-more/) arrived after the prompts, questions and guardrails were written, so their first run also shows what holds on code that nobody tuned on.
2. Pool the claims near each defect with `sheet`. It hides which run wrote each claim. Label each one `valid` or `invalid` against the cause. Keep a second set of strict labels.
3. Compare each new prompt with `recall` using `compare`. It counts the defects that only one of the two runs found and gives an exact McNemar test.
4. A prompt goes forward when it names more right causes than `recall` with p at most 0.05, and its strict precision is no lower. If both do, take the one with more right causes, or `consequence` on a tie.
5. Freeze a third set before the winner runs on it, and score the winner there once.

```sh
run=evals/results/2026-12-13-free-model/run.py
python3 -I $run --set introduced-dev sheet bench claims.json recall.json consequence.json effects.json
python3 -I $run --set introduced-dev compare bench claims.json recall.json consequence.json
```

#### Result on the 42 development cases

`impact`, a prompt from pull request 270, ran in place of `effects` because the two ask almost the same. One reader labelled the 79 claims within three lines of a defect without seeing which run wrote them. The [runs and labels](introduced-dev/) are in this folder.

| `qwen3:14b`, three samples | Near the defect | Right cause | Strict | Findings | Precision | Failed requests | Unusable answers |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [`recall`](https://github.com/Davmunrey/anti-slop-index/actions/runs/51575969585) | 23 of 42 | 4 of 42 | 2 of 42 | 130 | 3% | 2 | 22 |
| [`consequence`](https://github.com/Davmunrey/anti-slop-index/actions/runs/51576239753) | 21 of 42 | 5 of 42 | 1 of 42 | 129 | 4% | 1 | 17 |
| [`impact`](https://github.com/Davmunrey/anti-slop-index/actions/runs/51576155028) | 12 of 42 | 0 of 42 | 0 of 42 | 75 | 0% | 4 | 7 |

No prompt passes the rule. `consequence` finds three defects that `recall` misses and loses two (p = 1.0). A finding away from the known defect counts as wrong, although nobody read those claims, so precision here is a lower bound.

The model finds the place and misses the reason. Filters can't repair that, and here they remove right causes. With the first two guardrails, as the comment applies them, `recall` keeps 1 of its 4. With all of them it keeps none, and `consequence` keeps 2 of 5.

#### Findings lost to a badly copied quote

[Run 51597054861](https://github.com/Davmunrey/anti-slop-index/actions/runs/51597054861) repeated `recall` on 61 cases of `introduced-more-1` and recorded each answer. The parser threw away a third of the findings. In 21 of 189 answers one quote was longer than 300 characters, which discarded the whole answer. It rejected another 108 findings, and most of them carried a `+` from the diff, a written-out `\n`, an extra line or the number of the wrong hunk in their quote.

`--salvage` repairs those quotes. One whole line of the quote must still occur in the new version, or the finding is dropped. Both rows below read the same answers, and one reader labelled the pooled claims.

| 61 cases, same answers | Near the defect | Right cause | Strict | Findings | Precision |
| --- | ---: | ---: | ---: | ---: | ---: |
| Before | 35 of 61 | 7 of 61 | 4 of 61 | 171 | 4.1% |
| With `--salvage` | 41 of 61 | 10 of 61 | 6 of 61 | 247 | 4.0% |
| Before, two votes | - | 4 of 61 | 2 of 61 | 72 | 5.6% |
| With `--salvage`, two votes | - | 7 of 61 | 4 of 61 | 103 | 6.8% |

It gains three right causes and loses none (p = 0.25, so not proven on its own). The [frozen set](#result-on-the-third-frozen-set) later showed lower precision with it, so the free review does not use it. Case descriptions of this set were read for the labels, so it is a tuning set from now on.

### Check each finding before showing it

Most findings on introducing commits are wrong, so a second pass tries to refute each one. `verify` sends the model the patch, the new code up to 60 lines either side, and the claim. The model must trace the named input through the new and the old code before it answers. The check also writes the cause it found, because the review often marks the right line for the wrong reason. `merge --upheld 2 --causes` scores that cause in place of the first claim. Each finding records how many of the checks upheld it, and `merge --upheld 2` keeps those with two or more. Nothing is dropped before that, so the pass is scored on the same findings with and without it.

Put the ID of an earlier run in `check_run` to check its findings without reviewing again. The threshold is chosen on the development cases: the one with the highest F1 by right cause, provided it keeps at least 80% of the right causes.

[Run 51606336177](https://github.com/Davmunrey/anti-slop-index/actions/runs/51606336177) checked the `recall` findings with `qwen3:14b`, three checks each. The run is marked incomplete because two requests of the run it checks had failed.

| Findings kept | Right cause | Findings |
| --- | ---: | ---: |
| All | 4 | 130 |
| Upheld once or more | 1 | 56 |
| Upheld twice or more | 1 | 32 |
| Upheld three times | 1 | 17 |

The check does not go forward. It loses three of four right causes, and it upheld wrong claims all three times. It refuted "freeing the buffer without checking if it is nil will cause a panic", the clearest right finding, in all three checks. The causes it rewrote named one more defect at most. A check took about 86 seconds on a free runner.

### Guardrails without a model

[guardrails.py](../../../scorer/guardrails.py) holds a finding back when one of these plain rules applies.

- `one-sample`: only one of the samples reported the line.
- `generic-check`: the suggested test starts with words such as "verify that".
- `vague-gap`: the claim says that the code "may not handle" something and names no failing input.
- `empty-value`: the claim is about a null or undefined value, and the hunk removed no condition.
- `same-hunk`: another finding in the hunk has at least as many votes.

The rules were written after reading the 59 development fixes, so these figures show how they fit and not how they generalize. On the 42 introducing commits [they removed right causes](#result-on-the-42-development-cases), so the review does not use them.

| 59 development fixes | Open today, right cause | Precision | With guardrails, right cause | Precision |
| --- | ---: | ---: | ---: | ---: |
| `qwen3:14b` | 38 of 59 | 60% | 37 of 59 | 71% |
| `qwen2.5-coder:14b` | 33 of 59 | 43% | 32 of 59 | 52% |
| `gemma3:12b` | 25 of 59 | 40% | 23 of 59 | 40% |

"Open today" applies the first two rules, as the comment does. For `gemma3:12b` the new rules cost two right causes and gain nothing.

`--nearby` changes what the model reads instead. It sends unchanged code of the same file with each hunk: the lines around it and other uses of the names it changes. It does not help enough to pay for itself.

[Its run](https://github.com/Davmunrey/anti-slop-index/actions/runs/51698116721) on `introduced-more-1` lost four of its eight shards, because their runners shut down or lost contact with GitHub after 97 minutes or more. We scored the three shards that had finished, 17 cases. Before reading them we had decided to stop unless it gained more right causes than it lost. It named the right cause for the same 3 of 17 as `recall` with `--salvage`, with 69 findings against 67, and those shards took about a fifth longer than in the base run, whose shards may not hold exactly the same cases. The base findings are the 17 cases of `qwen3-14b-recall-69.json` that these shards cover. The [labels and findings](introduced-more-1/) are in this folder. Seventeen cases cannot rule out a small gain, so this is a decision to stop and not proof of no effect.

Each run also records what the model wrote. `model --replay RUN` with the settings of that run reads those answers again, so a change to the parser or a guardrail needs no new run.

`--questions` sends up to four questions with each hunk and 12 with each request. Rules in `scorer/guardrails.py` write them from the change itself: a search that can find nothing, a loop that may not end, an index from another list, a condition that was changed or dropped, a call that is gone. The model answers them before it reports anything. The rules were written after reading the 42 development causes, so a gain there still needs the third frozen set.

| 42 development cases, `qwen3:14b` | Near the defect | Right cause | Strict | Findings | Precision |
| --- | ---: | ---: | ---: | ---: | ---: |
| `recall` with `--salvage`, on a GPU | 30 | 5 | 1 | 203 | 2.5% |
| [with `--questions`](https://github.com/Davmunrey/anti-slop-index/actions/runs/51620820687), on free runners | 25 | 5 | 5 | 152 | 3.3% |
| `recall` with `--salvage`, three votes | 6 | 0 | 0 | 31 | 0% |
| with `--questions`, three votes | 19 | 4 | 4 | 67 | 6.0% |

Each finds four defects that the other misses, so the right-cause count does not move (p = 1.0). The questions make the explanations better, five strict against one (p = 0.22), and more stable between samples. Six of the 129 requests with questions passed the 15-minute limit, which the benchmark has now doubled. One reader labelled both runs in one sheet without their origin.

We then ran the questions on `introduced-more-1`, whose causes played no part in writing them. Two cases were withdrawn during the run because the defect may predate the commit, so 69 remain. Both rows used free runners, and no request failed.

| 69 cases of `introduced-more-1`, `qwen3:14b` | Near the defect | Right cause | Strict | Findings | Precision |
| --- | ---: | ---: | ---: | ---: | ---: |
| `recall` with `--salvage` | 44 | 12 | 6 | 281 | 4.3% |
| [with `--questions`](https://github.com/Davmunrey/anti-slop-index/actions/runs/51665522295) | 42 | 14 | 6 | 249 | 5.6% |
| `recall` with `--salvage`, two votes | 30 | 7 | 4 | 114 | 6.1% |
| with `--questions`, two votes | 32 | 10 | 4 | 134 | 7.5% |

The questions gain eight right causes and lose six (p = 0.79). The strict gain seen on the 42 cases did not repeat: six against six. By the rule above the questions do not pass, so the review does not use them. One reader, who also built the variants, labelled the pooled claims in a sheet that did not show their origin. The [labels and findings](introduced-more-1/) are in this folder.

### Rules for the third frozen set

These rules were fixed on 28 December 2026, before any model read the third frozen set. It holds 106 commits and lives in [pull request 275](https://github.com/Davmunrey/anti-slop-index/pull/275), in `frozen-1.json`, SHA-256 `5e26ed4d2a6351bb5a085f22c20fd93ccdb621026eb36106437dc1733919b705`. It is scored only if the owner approves the GPU cost.

- **Setup under test:** `qwen3.8:27b` with reasoning, one sample, the `recall` prompt, temperature 0.7, 12,288 tokens and `--salvage`. It passed the rule above on [93 development cases](https://github.com/Davmunrey/anti-slop-index/pull/288), with 24 right causes against 13 (p = 0.02).
- **Baseline:** `qwen3:14b` with three samples on a free runner, as the review runs today. Each setup runs once. A request without an answer finds nothing.
- **Main figure:** commits with the right cause out of 106, with a 95% interval, and the exact McNemar test against the baseline. The strict count, the findings and the precision stand next to it whatever they show.
- **Second figure:** the same with only the findings that the model marks `bug`. On 145 development cases those were right 25 times in 74, and the ones marked `risk` 9 times in 54.
- **Labels:** two readers who tune nothing afterwards label the pooled claims without knowing which model wrote them. A third settles each disagreement.

A claim has the right cause when it names the changed behaviour that is at fault and says what is wrong with it. It may leave the consequence vague. The strict count also needs the right mechanism and consequence. A claim that only says a line "may not work correctly" is wrong, even at the right place. Three development cases show the border.

| Known cause | Claim | Right cause | Strict |
| --- | --- | --- | --- |
| An unexpected token now ends the loop and returns a half-filled bean, where an error was raised before | A bare `return bean` swallows the unexpected token and returns a partial bean instead of raising | Yes | Yes |
| Assigning `undefined` keeps the key in the object, so it still shows up among the properties | Sets the property to `undefined` instead of deleting it, "which may retain unnecessary data" | Yes | No |
| The replacement request starts with no attributes, so later steps find nothing there | A new request "may not handle the original request's data correctly" | No | No |

The border matters. On the 93 cases, two disputed labels would change 24 against 13 into 24 against 15 (p = 0.08). The strict count, 21 against 4, does not depend on them.

#### Result on the third frozen set

Both runs finished on 28 December 2026. Two blind readers labelled the 187 claims near a defect, and a third settled the eight on which they disagreed. The [GPU trial](https://github.com/Davmunrey/anti-slop-index/tree/main/evals/results/2026-12-24-gpu-trial) holds that run and its labels. This table recomputes the totals from them.

| 106 frozen commits | Right cause | 95% interval | Strict | Findings | Precision |
| --- | ---: | ---: | ---: | ---: | ---: |
| `qwen3:14b`, three samples, `--salvage` | 17 (16%) | 10% to 24% | 2 | 456 | 3.7% |
| `qwen3.8:27b` with reasoning, one sample, `--salvage` | 25 (24%) | 17% to 33% | 22 | 86 | 29.1% |

**The main figure does not confirm that the larger model finds more bugs.** It gains 20 commits and loses 12 (p = 0.22). The development result, 24 against 13, was too optimistic. Under the strict rule it gains 21 and loses 1 (p < 0.001), so it explains the defect far better, with about a fifth of the findings. With only the findings marked `bug` it names 19 causes against 15, and 40% of its 48 findings are correct against 3.5%. Of its 112 requests, 13 ended without an answer and count as misses.

**`--salvage` does not pass for the free model.** We read the recorded answers of the baseline again without it. This comparison was not in the rules above. Nine claims had no label yet, and the author of the change labelled them, all as wrong.

| `qwen3:14b`, same answers | Right cause | Strict | Findings | Precision |
| --- | ---: | ---: | ---: | ---: |
| Without `--salvage` | 14 | 2 | 327 | 4.3% |
| With `--salvage` | 17 | 2 | 458 | 3.7% |

It gains three causes and loses none (p = 0.25), but it adds 131 findings and precision falls. The project asks for more recall with no loss of strict precision, so the free review reads answers as before. Only the reasoning setup, which was measured with it, repairs quotes. The second reading keeps two findings in one file that the run had dropped, 458 and not 456. We did not find out why, and both are wrong. The [findings and labels](introduced-frozen/) are in this folder.

This set is spent. A later setup needs a new one.

## How to read the result

A finding counts when it names the right file near a labelled line. The benchmark does not read the claim. On a synthetic sample the model reported a division by zero three lines below an off-by-one loop. The location matched with a tolerance of three, but the explanation was wrong. Report both tolerances, and read the matched claims before you quote a recall figure. A later version can compare each claim with the `cause` field of the manifest.

Files longer than 20 KiB are split into chunks that share 20 lines. A chunk loses the rest of its file, so a defect that depends on distant code is harder to find. The scanner reviews each file whole. A malformed model answer counts as no findings for its chunk, and the run reports how many there were.

On a machine like the runner, with four CPU cores and no GPU, `qwen3:8b` read about 48 prompt tokens and wrote about 4 tokens a second. A 20 KiB chunk then takes about two to three minutes.

## Results

### The best free setup so far

[Run 49200552533](https://github.com/Davmunrey/anti-slop-index/actions/runs/49200552533) repeated the three-sample setup with `qwen3:14b`, which fits a free 16 GB runner with an 8k context. Keeping only findings on changed lines, it matched a labelled line on 49 of 59. We read all of those claims, and every replacement match that appeared once the wrong ones were rejected, next to the known cause.

| Reviewer, pull request mode, changed lines | With the right cause | Strict | Findings | Correct findings |
| --- | ---: | ---: | ---: | ---: |
| Scanner | 3 of 59 | 3 of 59 | 3 | 3 |
| `qwen3:8b`, recall prompt, three samples | 23 of 59 | 21 of 59 | 57 | 23 |
| `qwen3:14b`, recall prompt, three samples | 38 of 59 | 27 of 59 | 87 | 38 |

```sh
d=evals/results/2026-12-13-free-model/all59
slop-code bench $d/truth.json $d/scanner-diff.json $d/qwen3-8b-diff-recall-3-samples-changed.json $d/qwen3-14b-diff-recall-3-samples-changed.json --labels $d/labels.json --markdown
```

`qwen3:14b` named the right cause for 38 of 59, which is 64% recall with a 95% interval of 52% to 75%, and 44% of its findings were correct. The strict labels also reject 11 claims that pointed at the right mechanism with a vague or partly wrong account, which leaves 27 of 59. It found 22 of 32 TypeScript defects and 16 of 27 JavaScript defects. A runner took about 50 minutes for a shard of seven or eight pull requests, so a single review takes several minutes.

Before the filter there were 113 findings. We also labelled the matches that the filter removed. It cost one borderline claim, from 39 to 38 of 59, with 27 under strict labels either way, and it raised precision from 35% to 44%. The run joined the samples before it filtered them, so a quote of context lines in one sample could hide a quote of changed lines in another. The review and the runner now filter each sample first.

Two cautions apply. Each case undoes a real fix, so the model sees a guard or a condition being removed, and many correct claims read like "no longer checks X". That can be easier than finding a defect written from scratch. The setup was also chosen on these cases. The free model review uses the same model, prompt, samples, temperature and filter, but it sends GitHub's patches: 3 lines of context instead of 12, up to 16 hunks in a request instead of 8, and up to 4096 output tokens instead of 2048. The `product` option measures that exact setup. A holdout of fresh fixes is the next measurement.

### The pull request review exactly as it runs

[Run 49212115691](https://github.com/Davmunrey/anti-slop-index/actions/runs/49212115691) used the `product` option: 3 lines of context, up to 16 hunks in a request, up to 4096 output tokens and findings on changed lines only, as the free model review sends them. Each finding records how many of the three samples reported its line. One request of 177 passed the 15-minute limit, so one case had two samples, and the report marked the run incomplete. We read every claim that matched a labelled line, and every replacement match, next to the known cause.

| `qwen3:14b`, recall prompt, three samples | With the right cause | Strict | Findings | Precision | Strict precision |
| --- | ---: | ---: | ---: | ---: | ---: |
| A line from any sample | 43 of 59 | 34 of 59 | 105 | 41% | 32% |
| A line from two or more samples | 38 of 59 | 28 of 59 | 64 | 59% | 44% |
| A line from all three samples | 29 of 59 | 24 of 59 | 46 | 63% | 52% |

```sh
d=evals/results/2026-12-13-free-model/all59
slop-code bench $d/truth.json $d/qwen3-14b-product.json $d/qwen3-14b-product-votes-2.json $d/qwen3-14b-product-votes-3.json --labels $d/labels.json --markdown
```

This run named the right cause for 43 of 59, against 38 for the run with 12 lines of context. The intervals overlap, so the shorter context did no harm, and part of the gap is chance. Lines that two or more samples agree on are right far more often. The review therefore keeps every grounded finding and lists those first.

### Two other free models on the same pull requests

[Run 49233590085](https://github.com/Davmunrey/anti-slop-index/actions/runs/49233590085) and [run 49233587620](https://github.com/Davmunrey/anti-slop-index/actions/runs/49233587620) repeated the setup above with `gemma3:12b` and `qwen2.5-coder:14b`. Both runs used the same prompt, three samples and free runners. The `qwen2.5-coder:14b` run had one failed request of 177, so the report marked it incomplete. The two models gave 14 and 11 unusable answers. As before, we read every claim within three lines of a labelled line, and every replacement match, next to the cause in the project manifests and the diff of the fix. That made 68 claims for `gemma3:12b` and 81 for `qwen2.5-coder:14b`. A second reader checked 57 of these labels and agreed with 55. We changed those two, and one strict label, to match how near-identical claims from the other models were judged.

| Model, three samples | At the labelled line | With the right cause | Strict | Findings | Precision | Strict precision |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `qwen3:14b`, a line from any sample | 49 of 59 | 43 of 59 | 34 of 59 | 105 | 41% | 32% |
| `qwen2.5-coder:14b`, a line from any sample | 54 of 59 | 40 of 59 | 28 of 59 | 143 | 28% | 20% |
| `gemma3:12b`, a line from any sample | 53 of 59 | 34 of 59 | 19 of 59 | 99 | 34% | 19% |
| `qwen3:14b`, two or more samples | 43 of 59 | 38 of 59 | 28 of 59 | 64 | 59% | 44% |
| `qwen2.5-coder:14b`, two or more samples | 48 of 59 | 33 of 59 | 24 of 59 | 82 | 40% | 29% |
| `gemma3:12b`, two or more samples | 41 of 59 | 25 of 59 | 15 of 59 | 62 | 40% | 24% |

```sh
d=evals/results/2026-12-13-free-model/all59
slop-code bench $d/truth.json $d/qwen3-14b-product.json $d/qwen2.5-coder-14b-product.json $d/gemma3-12b-product.json --labels $d/labels.json --markdown
```

With a line from any sample, both models put a finding near more of the known bugs than `qwen3:14b`, but they named the cause less often. Without reading the claims, `qwen2.5-coder:14b` would have looked best, at 54 of 59. In most of the cases it lost on reading, its claim named another problem on the right line, such as a missing null check, an undefined variable or a type mismatch. `qwen3:14b` stays the default. Even if every borderline call went their way, the other two models would stay below it at each vote level: 41 and 42 of 59 for a line from any sample, against 43. These are development cases, so the comparison guides the choice of model and is not a holdout result.

### Keeping lines that two of three samples report

[Run 49200689417](https://github.com/Davmunrey/anti-slop-index/actions/runs/49200689417) asked `qwen3:8b` three times with the recall prompt and kept a line only when two answers reported it. We read the 22 claims that matched a labelled line next to the known cause, judged them as we judged the earlier runs, and kept findings on changed lines.

| `qwen3:8b`, recall prompt, three samples | With the right cause | Strict | Findings | Precision | Strict precision |
| --- | ---: | ---: | ---: | ---: | ---: |
| A line from any sample | 23 of 59 | 21 of 59 | 57 | 40% | 37% |
| A line from two samples | 19 of 59 | 12 of 59 | 31 | 61% | 39% |

```sh
d=evals/results/2026-12-13-free-model/all59
slop-code bench $d/truth.json $d/qwen3-8b-diff-recall-3-samples-changed.json $d/qwen3-8b-diff-recall-vote-2-changed.json --labels $d/labels.json --markdown
```

The vote removed most wrong findings, but it also removed correct ones, and the claims that survived were often too vague for the strict labels. This is a separate run with its own samples, so some of the difference is chance. A vote needs no extra requests. From now on each finding records how many samples reported its line, and the workflow scores two and three votes from the same run.

### All 59 fixes, on free GitHub runners

[Run 49192373686](https://github.com/Davmunrey/anti-slop-index/actions/runs/49192373686) reviewed the 59 pull requests with `qwen3:8b`, the recall prompt and three samples at temperature 0.7, joined by line, in eight parallel jobs. It cost nothing. The [outputs and labels](all59/) are in this folder. As before, we read each of the 32 claims that matched a labelled line next to the known cause and marked 9 as invalid: 6 named another problem or the opposite condition, and 3 were too vague to point at the cause. Four more were plausible but not certain, and the strict labels reject those too.

| Reviewer | At the labelled line | With the right cause | Strict | Findings | Correct findings |
| --- | ---: | ---: | ---: | ---: | ---: |
| Scanner, pull request mode | 3 of 59 | 3 of 59 | 3 of 59 | 3 | 3 |
| `qwen3:8b`, recall prompt, three samples | 31 of 59 | 23 of 59 | 21 of 59 | 75 | 23 |

```sh
d=evals/results/2026-12-13-free-model/all59
slop-code bench $d/truth.json $d/scanner-diff.json $d/qwen3-8b-diff-recall-3-samples.json --labels $d/labels.json --markdown
```

That is 39% recall with the right cause (95% interval 28% to 52%), or 36% under the strict labels, and 31% of findings correct. Two comparisons ran on the same runners. `deepseek-coder-v2:16b` with one sample, which named the right cause for 6 of the 11 Day.js fixes, did so for only 7 of 59, with 7 of its 23 findings correct and 16 of 60 answers unusable. A small sample chose the wrong model. On the 29 fixes in the four shards that finished on the baseline run, one sample of `qwen3:8b` with the product prompt named the right cause for 5, with 5 of 12 findings correct, while three samples with the recall prompt named it for 10, with 10 of 38 correct. Three samples double recall and cost precision. Of the 75 findings in the three-sample run, 18 sat on unchanged context lines and none of them named a known defect. Keeping only findings on changed lines leaves recall at 23 of 59 and raises precision from 31% to 40%. In these cases every defect lies on a changed line by construction, so part of that gain comes from the benchmark. The free model review now posts only findings on changed lines, as reviewers of a diff usually do. It found 9 of 27 JavaScript defects and 12 of 32 TypeScript defects under the strict labels. Recall comes near the figures vendors publish for some commercial reviewers on other data, while precision stays about half of theirs. These are development cases, and the setup was chosen on 11 of them.

### Day.js, 11 fixes, run locally

Before the workflow ran on all 59 fixes, we ran the 11 Day.js fixes on a machine like the runner, with four CPU cores and no GPU, using `qwen3:8b` through Ollama 0.40.22 with `--json-mode --no-think` and the default prompt. The [inputs, outputs and labels](dayjs/) are in this folder. A finding counts when it is within three lines of a labelled line. We then read every counted claim next to the known cause and labelled the five whose cause was wrong or too vague as invalid, so they detect nothing.

| Reviewer | Mode | At the labelled line | With the right cause | Findings | Strict precision |
| --- | --- | ---: | ---: | ---: | ---: |
| Scanner | Whole file | 1 of 11 | 1 of 11 | 1 | 1 of 1 |
| Scanner | Pull request | 1 of 11 | 1 of 11 | 1 | 1 of 1 |
| `qwen3:8b` | Whole file | 3 of 11 | 1 of 11 | 15 | 1 of 15 |
| `qwen3:8b` | Pull request | 5 of 11 | 3 of 11 | 8 | 3 of 8 |

Repeat the scoring with the [labels](dayjs/labels.json):

```sh
d=evals/results/2026-12-13-free-model/dayjs
slop-code bench $d/truth.json $d/scanner-file.json $d/scanner-diff.json $d/qwen3-8b-file.json $d/qwen3-8b-diff.json --labels $d/labels.json --markdown
```

Pull request mode did better than whole file mode on the same model. With the change in front of it, the model named the right cause for a partial locale update that lost a sibling setting, a zero offset that changed the local time and a zoned instance that lost its locale. In whole file mode it spread 15 findings across the files and named one cause correctly. The scanner's single hit came from a rule written after reading that case.

We also asked `qwen3:8b` to judge each claim that matched a labelled line, with the `judge` command of the runner. It agreed with our labels on 6 of 12 claims when it saw the cause alone, and on 7 of 12 when it also saw the fix. Its [verdicts](dayjs/) are in the files that start with `judge-cause-` and `judge-fix-`. Hand labels remain the reference.

Read these numbers with care. Eleven cases from one library give a 95% interval of 10% to 57% for 3 of 11. The cases were read while the tools were built. One pull request mode request failed and counted as no findings. An earlier whole file run lost 5 of 11 answers because the model numbered its findings in the item field. The parser now accepts that when there is one item.

### Raising recall on the same 11 fixes

We then changed one thing at a time in pull request mode and read every counted claim next to the known cause, as above. These runs are also local, on four CPU cores, with the same 11 cases, so they guide the next measurement rather than settle anything.

| Setup | With the right cause | Findings | Correct findings | Time for 11 |
| --- | ---: | ---: | ---: | ---: |
| `qwen3:8b`, product prompt, one sample | 3 of 11 | 8 | 3 | 11 min |
| `qwen3:8b`, recall prompt, one sample | 2 of 11 | 6 | 2 | 11 min |
| `qwen3:8b`, recall prompt, 40 lines of context | 1 of 11 | 6 | 1 | 13 min |
| `qwen3:8b`, recall prompt, three samples at temperature 0.7, joined | 5 of 11 | 15 | 5 | 34 min |
| `deepseek-coder-v2:16b`, recall prompt, one sample | 6 of 11 | 6 | 6 | 3.5 min |

The recall prompt lists common defect types such as a boundary error, an empty value or a lost guard. More context did not help the 8B model. Three samples found cases that a single sample missed, at the cost of more wrong findings. `deepseek-coder-v2:16b` is a mixture of experts with about 2.4 billion active parameters, so it answered three times faster than the dense 8B model and named the right cause for 6 of 11 with no wrong finding. It needed 13 GB of memory with a 16k context. Pull request mode now uses an 8k context, so the model fits a free 16 GB runner. Two of its requests failed here for lack of memory while another model was loaded, and on a retry both answers quoted code that is not in the change, so they still count as misses.

With a 95% interval of 28% to 79%, 6 of 11 does not establish that this setup beats anything. On all 59 fixes it named the right cause for 7, as the results above show.

Commercial reviewers publish 40% to 57% recall on their own pull request sets ([Augment](https://www.augmentcode.com/blog/we-benchmarked-7-ai-code-review-tools-on-real-world-prs-here-are-the-results), [CR-Bench](https://www.nutanix.com/blog/the-state-of-ai-report)). Those sets differ from ours, so the figures do not compare directly. The next step is a frozen holdout.
