# Score a free model and the scanner on the same 59 fixes

This study asks whether an open-weight model running on a free GitHub runner finds more of the 59 known regressions than the scanner, and at what precision. Each reviewer works in two modes.

In pull request mode, the reviewer sees the change that undoes each fix, with 12 lines of context. That change brings the defect back, so the reviewer sees what a reviewer of the original change saw near the defect. Commercial reviewers are measured on pull requests in the same way. The scanner reports only on the lines this change adds.

In whole file mode, each reviewer reads the original file of each fix. The scanner reads it whole. The model reads a file longer than 20 KiB in chunks, which applies to 23 of the 59 files. Neither sees the labelled lines, the cause or the test.

The 59 fixes are the [48 project pairs and the 11 Day.js pairs](../2026-12-13-projects/). Earlier work read these cases while tuning rules, so they are development data. A score here guides the work. It is not a claim about unseen code.

## Run it

Start the [Free model benchmark](../../../.github/workflows/free-model-bench.yml) workflow from the Actions tab and choose an Ollama model tag. The default is `qwen3:8b`. The workflow:

1. Downloads the original and the fixed version of each file from `raw.githubusercontent.com` and keeps each only if its Git blob ID matches the frozen manifest.
2. Runs the scanner with the pinned linters in both modes.
3. Installs the pinned Ollama release after checking its SHA-256, pulls the model and reviews in both modes in eight parallel jobs with `--json-mode --no-think`. Pull request mode runs first, because it is short.
4. Scores both reviewers with `slop-code bench`, once with exact lines and once with a tolerance of three lines, and writes the tables to the job summary. Each model finding counts at the first line of its quote, as each scanner finding counts at one line.
5. Fails the report if a shard is missing, a file was skipped or a request to the model failed. The tables stay in the summary for diagnosis.

A public repository pays nothing for these minutes. No job needs a secret.

To run it locally, start Ollama, then run each step of the [runner](run.py) from the repository root.

```sh
python3 -I evals/results/2026-12-13-free-model/run.py fetch bench
python3 -I evals/results/2026-12-13-free-model/run.py scanner bench bench/scanner-diff.json --mode diff
python3 -I evals/results/2026-12-13-free-model/run.py model bench bench/model-diff.json --model qwen3:8b --mode diff --json-mode --no-think
slop-code bench bench/truth.json bench/scanner-diff.json bench/model-diff.json --markdown
```

## How to read the result

A finding counts when it names the right file near a labelled line. The benchmark does not read the claim. On a synthetic sample the model reported a division by zero three lines below an off-by-one loop. The location matched with a tolerance of three, but the explanation was wrong. Report both tolerances, and read the matched claims before you quote a recall figure. A later version can compare each claim with the `cause` field of the manifest.

Files longer than 20 KiB are split into chunks that share 20 lines. A chunk loses the rest of its file, so a defect that depends on distant code is harder to find. The scanner reviews each file whole. A malformed model answer counts as no findings for its chunk, and the run reports how many there were.

On a machine like the runner, with four CPU cores and no GPU, `qwen3:8b` read about 48 prompt tokens and wrote about 4 tokens a second. A 20 KiB chunk then takes about two to three minutes.

## Results

No run yet. The first run starts once this workflow reaches the default branch.
