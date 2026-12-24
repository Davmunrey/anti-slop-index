# Qodo's public benchmark in the bench format

[PR-Review-Bench](https://huggingface.co/datasets/Qodo/PR-Review-Bench) from Qodo has 100 pull requests with 580 issues that Qodo added to real changes from eight projects. This folder turns its labels into truth files for `slop-code bench`. No reviewer has been scored on it yet.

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

- `slop-code bench` matches by file and line. Qodo judges the meaning of each comment, so the two recalls are not comparable. Read each match next to the original issue and pass `--labels` before quoting a right-cause figure.
- The bugs were injected on purpose. Our [set of introduced bugs](../2026-12-15-introduced/) comes from history.
- A correct finding on one of the 36 bugs without a file counts as wrong in strict precision, unless a label marks it valid.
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
