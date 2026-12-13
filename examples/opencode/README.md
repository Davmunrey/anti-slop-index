# Review local commits in OpenCode

Run `/anti-slop` in OpenCode to compare your local `main` and `HEAD` commits. The command ignores staged and unstaged edits. It reads local Git objects without checking out the proposed revision or running its code.

## Install the command

1. Use a trusted checkout. Install Anti-Slop from a reviewed revision that includes `slop-code compare`. Check with `slop-code compare --help`. Use Git with `--no-lazy-fetch` and local SHA-1 history. Put trusted copies of Ruff for Python and Oxlint for JavaScript or TypeScript on your PATH.
2. Read [anti-slop.md](anti-slop.md). Copy it to `.opencode/commands/anti-slop.md` in your project. Keep the file and your OpenCode configuration under your control. [OpenCode runs shell blocks before the agent asks for tool permissions](https://opencode.ai/docs/commands/).
3. From the project root, check that the local branches point to the revisions you intend to review. Start OpenCode and enter `/anti-slop` without arguments. The template selects the plan agent. If your base has another name, edit the fixed reference in your trusted copy. Never insert user input into the shell block.

## What leaves your machine

The comparison itself is free, offline and needs no model key. OpenCode inserts the JSON report into your session. Your configured model provider may receive commit IDs, file paths and diagnostics, and may charge for the request. This command uses your existing OpenCode session. It does not configure OpenCode as an inference provider for Anti-Slop.

To keep the report out of the model session, run the comparator directly in a terminal.

```sh
slop-code compare --base main --head HEAD --json
```

Exit 1 means findings. Exit 2 means the comparison could not finish or the arguments were invalid. On exit 0, inspect `status` for `passed`, `limited` or `unchanged`. Check the original report if OpenCode cuts off a long result.
