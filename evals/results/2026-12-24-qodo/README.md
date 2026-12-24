# Qodo's public benchmark in the bench format

[PR-Review-Bench](https://huggingface.co/datasets/Qodo/PR-Review-Bench) from Qodo has 100 pull requests with 580 issues that Qodo added to real changes from eight projects. This folder turns its labels into truth files for `slop-code bench`. No reviewer has been scored on it yet. The [plan for the first score](#score-the-free-review-once) is fixed below.

## Licenses

| Source | License, read on 24 December 2026 | Decision |
| --- | --- | --- |
| [Qodo labels](https://huggingface.co/datasets/Qodo/PR-Review-Bench/blob/main/README.md) | MIT, stated on the dataset card | Use the locations |
| [Augment's golden comments](https://github.com/ai-code-review-evaluations/golden_comments/tree/3f2c8ab794b4ed71c099cbf0a7670555e90906dc) | None in the repository | Do not copy |
| Projects in Qodo's set | Ghost and ASP.NET Core: MIT. Tauri: MIT or Apache 2.0. Prefect: Apache 2.0. Firefox for iOS: MPL 2.0. Cal.com: AGPL 3.0, with commercial folders. Dify: Apache 2.0 with extra conditions. Redis 8: RSALv2, SSPLv1 or AGPL 3.0 | Copy no code |

Augment's 50 pull requests also give no file or line. Each entry has a comment and a severity, so using them would take written permission and hand labelling.

The truth files hold a pull request, a file and a line range for each issue. Qodo's titles, descriptions and code snippets stay out, because the snippets quote the projects above.

## What was converted

| File | Issues | Labels |
| --- | --- | ---: |
| [truth-bugs.json](truth-bugs.json) | Those with no `rule_name` in the dataset | 273 |
| [truth.json](truth.json) | Those, plus 235 that break a named rule of the project | 508 |

Both cover all 100 pull requests. Use the first one to judge a bug finder. A reviewer that has not been given the project's rules cannot know most of the others.

The other 72 of the 580 issues are out, and [pins.json](pins.json) names the 35 that have a location but do not fit the code:

- 37 have no file. 36 of them also have no lines.
- 29 quote code that is not within three lines of the label.
- Five name a file that is not in the pull request.
- One ends past the last line of its file.

These 35 are all rule issues. Of the 37 without a file, 36 have no `rule_name`, so `truth-bugs.json` holds 273 of 309 such issues. We did not move any label to where it seemed to belong. `pins.json` also records the commit of each pull request, so a later push to Qodo's copies cannot shift the lines unnoticed.

## Limits

- `slop-code bench` matches by file and line. Qodo judges the meaning of each comment, so the two recalls are not comparable. For a right-cause figure, follow the rules for the score below. `--labels` alone can count two findings about one defect as two defects.
- The bugs were injected on purpose. Our [set of introduced bugs](../2026-12-15-introduced/) comes from history.
- With `truth-bugs.json`, a correct finding on a rule issue or on an issue we left out counts as wrong in strict precision, unless a label marks it valid. Findings placed on all 508 labels get 53.7% there.
- The dataset is public, so a model may have seen it. It is a second score, never a replacement for a frozen holdout.
- Seven pairs of issues in `truth.json` share their exact lines, and four issues span more than 50 lines. Each finding can match only one issue.
- A few issues were read while writing the converter. Do not tune a reviewer on this set.

## Repeat the conversion

Download `git_code_review_bench_100_w_open_prs.jsonl` from the dataset. The converter refuses a file whose SHA-256 digest is not `2f0448ed1f9a55bea14039961d8d9e610ee8885b37559b80f5821f3f70cfe64d`.

```sh
d=evals/results/2026-12-24-qodo
python3 $d/convert.py DATASET.jsonl $d/truth-bugs.json --kind bugs
python3 $d/convert.py DATASET.jsonl $d/truth.json
slop-code bench $d/truth-bugs.json FINDINGS.json --markdown
```

In the findings file, `case` is the pull request, such as `agentic-review-benchmarks/Ghost#1`. To compare the labels with the code again, run `python3 $d/check.py DATASET.jsonl`. It downloads the labelled files at the commits in `pins.json` and reads them as data. It never runs them.

## Score the free review once

The [workflow](../../../.github/workflows/qodo-bench.yml) runs [review.py](review.py) on each pull request. It calls `scorer/pr_model.py` with the settings of the [free model review](../../../examples/pr-review/model-review.md): `qwen3:14b`, the recall prompt, three samples, temperature 0.7 and the same size limits. The model never sees the labels, and the run stops before any model work if a pull request moved from its commit in `pins.json`.

These rules were fixed before the run:

- Score each setup once, on `truth-bugs.json`, with the default tolerance of three lines. Each finding scores its first line only.
- Report two figures: every finding, and the findings the comment shows open.
- Give two rates: a finding within three lines of the defect, and a finding there that names the right cause. Quote the second as the score.
- For the second rate, someone reads every finding within three lines of a defect next to Qodo's description, not only the one the bench matched. They write down which defect each finding names. A defect counts only when a finding names that defect, so two findings about one defect never count as two. One finding counts for one defect at most. Publish the list of findings and defects.
- The model answers once for each pull request. A request that fails, or a pull request with no usable answer, counts as no findings, and the report names those pull requests.
- "Re-run failed jobs" is only for a review that stored no result, such as a lost runner or a failed download, or for a report job that failed before it printed a score. That job reads the same stored results. The report shows no score until all 100 results exist. The first complete report is the score, and any later one is void. The report lists each result from a later attempt. Never rerun a review that has a result: the workflow does not prevent it. "Re-run all jobs" is refused.
- If more than 10 pull requests have no usable answer, the setup failed. The report refuses to score it, and a new run needs a fix first.
- For the same setup, start a new run only when the old one can no longer produce a report. Do not read the findings of an unfinished run. Next to the score, publish the link of every run that was started and why each one without a score ended.
- Report how many of the 273 defects are on a changed line that the model was sent, and how many are within three lines of one. The review reads at most 16 hunks and 32 KiB, so it can hardly find the others.
- Store the findings without the code they quote. The model's own explanation stays, and it can name parts of that code.
