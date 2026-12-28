# Ask a free model to review a pull request

This review is experimental. An open-weight model runs on the GitHub runner, so it costs nothing on a public repository and needs no key. Each finding it posts quotes code that exists in the change at the linked line. A quote shows the code is there. It does not show the defect is real.

Read [what the model scores on known defects](https://davmunrey.github.io/anti-slop-index/bench/) before you rely on it. On a [frozen holdout](../../evals/results/2026-12-14-holdout/#results) of 58 fixes it never saw, the default setup, `qwen3:14b` asked three times with a prompt that lists common defect types, named the right cause for 31 (53%, 95% interval 41% to 66%), and 31 of its 70 findings were correct. Lines that all three samples reported were right more often. Each case undoes a real fix, which the second set below suggests is easier to spot than a new defect. On a [second frozen set](../../evals/results/2026-12-15-introduced/#results) of 50 commits that brought a bug in, the same setup named the right cause for 8 (16%, 95% interval 8% to 29%), and 8 of its 128 findings were correct. It often pointed at the right lines but named another problem. Treat each finding as a lead to check, not a verdict.

## Run it on a pull request

The [Free model review](../../.github/workflows/model-review.yml) workflow runs in this repository in three ways.

- It starts by itself when a pull request from this repository is opened or marked ready for review, and again on each push. Drafts do not start it, and a new push stops the review of the previous commit.
- Post `/anti-slop model` as a standalone comment on an open pull request. The author of the pull request or a collaborator can do this, also for a pull request from a fork.
- Start the workflow from the Actions tab on the default branch with the pull request number. The model field is optional: empty uses `ANTI_SLOP_MODEL`, then `qwen3:14b`.

The scan job reads the pull request through the API with a read-only token and never checks out its code. It installs a pinned Ollama release after a SHA-256 check and sends at most 16 hunks, or 32 KiB, to the model on the loopback interface. A small change goes in one request, asked three times. A larger change goes in batches of up to 12 KiB, so each answer usually fits within the 19-minute limit for a local model. A single hunk larger than that still goes alone, whole. When a request runs into the limit, the other samples of its batch are skipped, and the job starts no request after 70 minutes from its start. The comment counts the hunks that were not sent and those that got no usable answer. Each answer keeps only findings on changed lines, and a line reported in any of the three answers is kept once. A review takes several minutes on a free runner. It skips removed files, binary files and any patch that looks like it holds a credential. A separate job, with permission to comment and no model, writes or updates one comment.

## Add it to your repository

Copy [model-review.yml](model-review.yml) into `.github/workflows/model-review.yml` on your default branch.

```yaml
name: Free model review

on:
  pull_request:
    types: [opened, reopened, ready_for_review, synchronize]
  issue_comment:
    types: [created]

permissions: {}

jobs:
  review:
    permissions:
      contents: read
      pull-requests: write
    uses: Davmunrey/anti-slop-index/.github/workflows/model-review.yml@v0.16.0
```

It calls this workflow at v0.16.0. That workflow runs the scorer from a pinned commit of this project and never checks out the code of your pull requests. It starts on the same events as here: a pull request from your repository that is opened, reopened, marked ready or pushed, and a standalone `/anti-slop model` comment from the author or a collaborator. Drafts, forks and Dependabot do not start it by themselves. To choose another model, add `with:` and `model: qwen3:8b` under `uses:`, or set the `ANTI_SLOP_MODEL` variable.

On a public repository the runner is free. On a private one each review uses Actions minutes, and GitHub's standard runner there has 2 cores and 8 GB of memory, too little for `qwen3:14b`: add `model: qwen3:8b` under `with:`. Automatic reviews stay on GitHub's standard runner whatever you set, as the next section explains. The job downloads Ollama and the model, about 9 GB for `qwen3:14b`, and may run for up to 90 minutes on a CPU. The variables in the next section are read from your repository too, and `ANTI_SLOP_MODEL_RUNNER` can name a larger GitHub-hosted runner for `/anti-slop model` comments. GitHub gives a called workflow the caller's self-hosted runners only when both belong to the same owner, so to review on your own runner, copy [the workflow](../../.github/workflows/model-review.yml) instead of calling it.

## Use your own runner and a larger model

On a public repository the free runner has four CPU cores and 16 GB of memory, so a review takes several minutes and the model is limited to about 14 billion parameters. A team with its own machine can do more at no cost to this project. Set these repository variables under Settings, Secrets and variables, Actions, Variables:

| Variable | Example | Effect |
| --- | --- | --- |
| `ANTI_SLOP_MODEL_RUNNER` | `gpu-review` | The runner label for the scan job. The job that writes the comment stays on a GitHub runner. |
| `ANTI_SLOP_MODEL_GPU` | `true` | Keeps the GPU libraries of the pinned Ollama release. |
| `ANTI_SLOP_MODEL_REASON` | `true` | Lets the model reason first, with one sample and not three. Use it only with a GPU. |
| `ANTI_SLOP_MODEL` | `qwen3.8:27b` | The default model tag for every run. A tag typed when you start the workflow by hand wins. |

Automatic reviews of pull requests always run on a GitHub runner, because a `pull_request` event runs the workflow file from the pull request itself. Your runner takes the `/anti-slop model` comments, which use the workflow file from the default branch, and the manual runs, which use the file from the branch you start them on. Start them on the default branch. In an organization, put the runner in a group restricted to `.github/workflows/model-review.yml` at the default branch. GitHub advises against self-hosted runners on public repositories, so prefer a private repository or an ephemeral runner. Only `qwen3:8b`, `qwen3:14b`, `gemma3:12b`, `qwen2.5-coder:14b` and `deepseek-coder-v2:16b` have [scores](../../evals/results/2026-12-13-free-model/), and `qwen3:14b` named the right cause most often. Run the [benchmark](../../.github/workflows/free-model-bench.yml) before you trust another model.

With a GPU of 48 GB, set `ANTI_SLOP_MODEL` to `qwen3.8:27b` and `ANTI_SLOP_MODEL_REASON` to `true`. On a [frozen set](../../evals/results/2026-12-13-free-model/#result-on-the-third-frozen-set) of 106 commits that brought a bug in, scored once, that setup named the right cause for 25 (24%, 95% interval 17% to 33%). `qwen3:14b` named 17, a difference that chance could explain (p = 0.22). The larger model explained the defect exactly for 22 against 2, and 29% of its 86 findings named the known bug, against 4% of 456. Expect fewer and better findings, not many more bugs found. It took about a minute per file. Automatic runs stay on the free runner with `qwen3:14b` and do not reason. It still missed three of four bugs. The [GPU trial](https://github.com/Davmunrey/anti-slop-index/tree/main/evals/results/2026-12-24-gpu-trial) has the details and the limits.

## Read the comment

Each finding gives the file and line, a severity, the claim, the quoted code and one check to try. The comment keeps open at most five findings: lines that two or more samples reported, with a concrete check, outside test files. The rest are folded below as less certain, one click away.

| Findings | 59 development fixes | 58-fix holdout, read after it was scored | 50 introduced bugs, rule fixed before the run |
| --- | --- | --- | --- |
| All | 43 bugs found, 41% of 105 findings correct | 31 found, 44% of 70 correct | 8 found, 6% of 128 correct |
| Open in the comment | 38 found, 60% of 63 correct | 28 found, 55% of 51 correct | 5 found, 7% of 67 correct |

A line that one of three samples reported named a known bug 6 times in 41 on the development fixes, and none of the 10 findings across three models whose check was generic, such as "Verify that ...", did. On five pull requests to this repository, the comments listed 36 findings, none of them a defect that needed a fix. The rule would have kept 5 of them open. A finding that more than one sample reported says how many. The comment shows only findings on lines the pull request changes. It counts the findings dropped because their quote does not occur in the change or they exceed a limit, the findings on unchanged lines, the hunks the model never saw or never answered, and the requests that gave no usable answer. Text from the model cannot mention people, link issues, add web links or use HTML in the comment. Its quotes appear as code.

The review does not block a merge. The [static review](README.md) still decides the check result.

## Run a shorter review locally

```sh
slop-code advise --provider ollama --model qwen3:14b --findings --base main --head HEAD --json
```

Repeat the command with `--send` and the preview ID it prints. This asks once, with the shorter prompt, so it is not the review measured above. The pull request review asks three times with the prompt that lists defect types. See [the models guide](models.md#ask-for-defects-with-quoted-code) for other providers and limits.
