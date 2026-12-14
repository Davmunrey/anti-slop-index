# Ask a model about a change

[Compare the commits](README.md#compare-two-pull-requests) first. The verifier works without a key. The optional `advise` command asks a model what each edit changes, who might be affected and which input to test. It keeps that answer separate from the verifier's findings. It cannot approve a PR, modify files, run suggested tests or change the automated check.

For optional local token logs, see the [Trazum guide](../console/trazum.md).

Install this release in a virtual environment. Run the remaining commands from your target repository.

```sh
python3 -m pip install git+https://github.com/Davmunrey/anti-slop-index@v0.15.0
slop-code advise --list-providers
```

## Preview a patch

Choose a model ID available to your account. For example, with a LiteLLM proxy on the same machine and a model alias named `reviewer`, ask for an explanation in Spanish.

```sh
slop-code advise --provider litellm --model reviewer --language es \
  --base main --head HEAD --show-request
```

The preview makes no network request. It lists the destination, file paths, request size, output limit and a preview ID. The optional `--show-request` prints the body, including code. Read it in a private terminal. Check the context lines and deleted code too. Omit the flag for a metadata-only preview.

To send this selection, set the named environment variable from your secret manager if the service requires a key. Repeat the command with the actual preview ID in place of `PREVIEW_ID`.

```sh
slop-code advise --provider litellm --model reviewer --language es \
  --base main --head HEAD --send PREVIEW_ID
```

Changing the request or destination requires a new preview. Each confirmed invocation makes one request. Repeating it can cost money. The preview ID checks the content. Authentication uses the environment variable. No key goes in the command, prompt or project configuration.

To narrow the review, append the same project-relative paths on both invocations. Without both Git refs, supply explicit files to review their full local contents, including edits outside Git.

```sh
slop-code advise --provider openrouter --model "$ROUTER_MODEL" --base main --head HEAD src/order.ts
slop-code advise --provider opencode --model "$OPENCODE_MODEL" src/order.ts
slop-code advise --provider ollama --model "$LOCAL_MODEL" src/order.ts
slop-code advise --provider custom --model reviewer \
  --endpoint https://models.example.org/v1/chat/completions src/order.ts
```

## Choose a connection

The list command prints each exact endpoint, protocol and variable name. Add `--json` for machine-readable output. Named presets keep a fixed service origin. Use a separate key on your own server.

| Service | Provider option | Configuration |
| --- | --- | --- |
| [LiteLLM](https://docs.litellm.ai/docs/proxy/user_keys) | `litellm` | Loopback port 4000, optionally `LITELLM_API_KEY`. For a hosted proxy use `custom` with its full URL. |
| [OpenRouter](https://openrouter.ai/docs/api/api-reference/chat/create-chat-completion) | `openrouter` | `OPENROUTER_API_KEY`, model ID including the vendor |
| [OpenCode Console](https://opencode.ai/docs/console/api/inference/) | `opencode`, `opencode-responses`, `opencode-go` | `OPENCODE_API_KEY`. Choose a model enabled for external clients and the selected API. To run the comparator inside the editor, install [the OpenCode command](../opencode/). |
| OpenAI | `openai`, `openai-chat` | `OPENAI_API_KEY` for Responses or Chat Completions |
| Anthropic, Google | `anthropic`, `gemini` | `ANTHROPIC_API_KEY` for Messages, `GEMINI_API_KEY` for generateContent. Use a bare model ID. |
| [Azure OpenAI](https://learn.microsoft.com/en-us/azure/foundry/openai/api-version-lifecycle) | `azure` | `AZURE_OPENAI_API_KEY`, `--resource` with the resource name, `--model` with the deployment name |
| [Cloudflare Workers AI](https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/) | `cloudflare` | `CLOUDFLARE_API_TOKEN`, `--resource` with the account ID, `--model` with the full model ID |
| Local Chat Completions | `ollama`, `lmstudio`, `vllm`, `sglang`, `llamacpp` | Ports 11434, 1234, 8000, 30000 and 8080 respectively. Optional `ANTI_SLOP_LOCAL_KEY`. |
| Private server | `custom` | `--endpoint` with the complete Chat Completions URL. Set `ANTI_SLOP_SERVER_KEY` for HTTPS. Plain HTTP requires a literal `127.0.0.1` or `[::1]` and an explicit port. |
| Other services | `groq`, `mistral`, `deepseek`, `together`, `fireworks`, `nvidia`, `huggingface`, `cerebras`, `xai`, `minimax`, `kimi`, `zai`, `cohere`, `deepinfra`, `digitalocean`, `sambanova`, `baseten`, `vercel`, `ollama-cloud` | See `--list-providers` for the provider's key variable. Check that the selected model accepts system instructions and the output limit. |

## Check the answer

Use `--json` for the structured report. A successful response is marked `unverified`. The client supplies each path and hunk range from the input. Verify the explanation against the actual code and reproduce the suggested case independently. The model may miss important context or follow malicious instructions hidden in source. Treat its text as untrusted.

Exit 0 means the preview or request completed. Exit 2 means invalid input, a failed request or an unusable answer. The client rejects incomplete responses, missing items, unexpected fields and tool requests. It does not retry or fall back to another provider. A provider may still bill an unsuccessful attempt.

## Ask for defects with quoted code

Add `--findings` to ask for defects in place of explanations. The model must name a line, a severity, a claim, a test and the code that shows the defect. The client keeps a finding only when that quote occurs in the new version of the selected file or hunk. It moves the finding to the line where the quote occurs, which may differ from the line the model gave. A quote that does not occur there, or has fewer than four characters besides spaces, is dropped and counted under `rejected`. An answer with an empty quote or another malformed field is rejected whole. An empty list is a valid answer.

```sh
slop-code advise --provider ollama --model "$LOCAL_MODEL" --findings --case order-12 --json src/order.ts
slop-code advise --provider ollama --model "$LOCAL_MODEL" --findings --case order-12 --json src/order.ts \
  --send PREVIEW_ID > model.json
```

A quote proves that the code exists. It does not prove the defect. Reproduce each finding with its test before you act on it. To run this review on every pull request at no cost, see [the free model review](model-review.md).

## Score a reviewer on known defects

`slop-code bench` compares any reviewer with a list of known defects under the same rules. It reads the JSON from `--findings`, a JSON list of findings from another tool, or SARIF 2.1.0. A finding counts when its file and case match a defect and its lines fall within three lines of a labelled line. Each finding can count once.

```sh
slop-code bench truth.json model.json other-tool.sarif --markdown
```

The truth file lists defects as `{"defects": [{"id": "order-12", "case": "order-12", "file": "src/order.ts", "lines": [41]}]}`. The manifests of historical fixes in [the evals](../../evals/results/2026-12-13-projects/) also work. Their case is the repository, `@` and the first 12 characters of the fix commit, such as `vuejs/core@374a046fd444`. A finding with any other case is counted as outside the benchmark. The table reports recall and strict precision with 95% intervals. Strict precision counts a finding as wrong when it matches no known defect and no maintainer labelled it valid. A second finding on a defect that was already found also counts as wrong. Give `--labels` a file of maintainer verdicts, keyed by the `key` that `--json` prints for each finding. Adjudicated precision then leaves out the findings nobody has labelled yet. A finding labelled `invalid` detects nothing, even at the right line, so you can reject a finding that names the right place for the wrong reason. The `matches` list in `--json` shows which findings counted as detections, for you to check. Use defects nobody read while building the reviewer, or the score measures memory.

## Limits and privacy

- The CLI accepts up to eight selected UTF-8 source files, 32 KiB of combined source or patch text and 16 diff hunks. Both sides of a patch must fit the local diff limits. Large changes need separate selections. The client rejects the entire selection if a path fails a check.
- The client checks for possible credentials, including deletions. Detection is heuristic. Confirm that your organization allows this destination and review the exact request. Even a local proxy can forward code remotely. A model provider may retain the request under its own policies.
- Choose `--max-tokens` from 512 to 8192. The default is 4096. The client accepts responses up to 256 KiB. It waits 30 seconds on a remote socket and 15 minutes on the loopback interface, where a model may run on a CPU. Use `--language es` for Spanish. Run `slop-code advise --help` for other languages.
- The GitHub workflow never calls these providers. Run the CLI in a trusted clone with a trusted installation. Never give credentials to code or configuration from an unreviewed PR.
- Automated tests cover provider formats with simulated responses and a real loopback HTTP exchange. They cannot establish account permissions, current model availability or the quality of a live model's advice.
