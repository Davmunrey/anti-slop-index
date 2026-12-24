# One paid trial on a rented GPU

The [free model review](../../../examples/pr-review/model-review.md) runs on a CPU and stays free. This trial asks two questions that a CPU cannot answer in reasonable time:

1. How many seconds and how much money does one review take on a GPU, with the cold start included?
2. Does a larger open model name the right cause more often, with the same prompt, samples and guardrails?

**The trial is still running.** Its accuracy results go here when it ends. The first timing comes from [one run](https://github.com/Davmunrey/anti-slop-index/actions/runs/51605160733) that reviewed the same change of five hunks three times with `qwen3:14b` on an A10, each time in a new container. A review took 134 to 136 seconds: 37 to 42 to start the server and load the model, and 91 to 93 to answer with three samples. The upper bound of its cost was about 0.07 dollars. One case says nothing about accuracy.

The first full run stopped at the fifth of eight shards. Its answer was longer than Modal returns directly from a spawned call, and the container has no network to send it another way. That run is not scored.

## What it runs

The [workflow](../../../.github/workflows/gpu-trial.yml) checks out the benchmark at one pinned commit of [pull request 271](https://github.com/Davmunrey/anti-slop-index/pull/271) and uses its runner unchanged. The settings are those of the free review: the recall prompt, three samples (or one, to save money) at temperature 0.7, three lines of context and up to 16 hunks in a request. One setting is newer: a badly copied quote is repaired instead of losing the finding, for every model. Without it, a model that copies better would look like one that reviews better. The server is the same Ollama release. All the code under review is public, and only the development cases are used: the [42 introducing commits](https://github.com/Davmunrey/anti-slop-index/pull/269) first, as a filter, and then the [164 newer ones](https://github.com/Davmunrey/anti-slop-index/pull/275) for the current model and the best candidate. Nobody has read 144 of those 164 a second time, and about one in four of these may blame the wrong commit, so whoever labels them checks that first. The frozen sets never leave the repository.

| Model | Size | License | GPU |
| --- | ---: | --- | --- |
| [`qwen3:14b`](https://ollama.com/library/qwen3), the model in use | 9 GB | Apache 2.0 | A10, 24 GB |
| [`qwen3.8:27b`](https://ollama.com/library/qwen3.8:27b) | 19 GB | Apache 2.0 | L40S, 48 GB |
| [`qwen4:35b-a3b`](https://ollama.com/library/qwen4:35b-a3b) | 37 GB | Apache 2.0 | L40S, 48 GB |
| [`qwen3-coder-next`](https://ollama.com/library/qwen3-coder-next) | 52 GB | Apache 2.0 | A100, 80 GB |

The order is fixed before the first run. `smoke` reviews one case three times, each in a new container, and gives the cold start. `full` reviews the whole set. `sample` spends most of what is left on one answer for each of some cases of a set. [budget.py](budget.py) shuffles the cases by a hash that was fixed before the first sample ran, and takes the languages in turn. Rare languages therefore weigh more than in the set, so compare models on the same sampled cases only. A second sample would start with the same cases. Then someone labels the claims without knowing which model wrote them, as in the [earlier study](../2026-12-13-free-model/). A score by location alone does not count, because a model often points at the right line for the wrong reason.

## How it stays under 20 dollars

- [budget.py](budget.py) stops at 18 dollars over all runs. It books the most a call can cost before the call starts and refuses a call that could pass the limit. Prices come from the [Modal price list](https://modal.com/pricing) on 24 December 2026.
- Each call has a time limit, there are no retries, and one container runs at a time. An idle container stops after 20 seconds.
- A call that hangs stops the whole run and its container, and its full amount stays booked.
- The weights live in the container image. The trial creates no storage volume, which would be billed outside the account's spend limit.
- The trial closes on 30 December 2026. Modal drops an idle ledger after seven days, and an empty one would allow the money again.
- The account has its own limits as a second barrier.

The ledger counts waiting time and the highest CPU and memory use, so it overstates the bill. The `report` action prints it next to what Modal billed.

## How the secrets stay safe

`MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` reach one step of one job. The workflow only starts by hand and only runs on the default branch, so a fork or its pull requests cannot read them. They are repository secrets, so someone with write access could still reach them. The owner deletes them and revokes the token when the trial ends. The Modal client is installed from pinned digests. The GPU container has no secret, no network and no public address: the model server listens on the loopback interface, next to the runner.
