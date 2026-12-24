# Product

What this project is for, and what it leaves out. Use it to decide whether a change belongs here. The [README](README.md) explains how to use each part, and [HANDOFF.md](HANDOFF.md) holds the current targets and tasks.

Statements marked **(inferred)** come from reading the repository. The owner has not confirmed them.

## The job

Someone has a pull request, often written with an AI agent, and has to decide whether to merge it. Anti-Slop points at the line that breaks a behavior and suggests a check to run. It costs nothing on a public repository and needs no model key.

The project aims to be the best open-source code reviewer. Everything else supports that or came before it.

## Who it is for

| Who | What they need | What they use |
| --- | --- | --- |
| A maintainer of a public repository **(inferred: the main user)** | A second reader on each pull request without paying or handing code to another service | The two review workflows |
| A small team that reviews agent-written changes | A shared record of findings and decisions on its own server | The console and the business examples |
| A person working with a coding agent | Short guidance before the agent writes, and a check on the draft | The skills, the briefs and the scorer |
| Someone choosing an anti-slop project | An honest verdict based on the files | The index |

## What a good change does

1. It finds a real defect or removes a false alarm. Precision comes first: people stop reading a reviewer that is often wrong.
2. It shows its evidence. A finding names its line, and one from the model also quotes code that exists in the change. A score links to its cases, outputs and labels, misses included.
3. It says what it did not check. A changed file that was skipped or cut short never counts as passed in the static review, and other gaps are listed.
4. It stays quick enough to wait for. A slow review is a reason not to install it.
5. It stays free to run by default. Open-weight models come first. A paid provider is an option the user turns on.

When two of these conflict, the lower number wins **(inferred)**.

## What it will not do

- Merge, approve or block a pull request on a model's opinion. The model review is advice, and its findings never fail a check. The static review fails on a finding the pull request introduces, or when it could not finish.
- Run the code of a pull request it reviews, or give a model tools or secrets.
- Say who or what wrote a text. Scores count surface patterns.
- Help anyone get past an AI detector, a plagiarism checker or a watermark.
- Publish performance figures of other reviewers. We publish our own.
- Copy listed projects into one large prompt. The index links to them with a verdict.
- Grow the rule set to win a benchmark. A new detection rule has to raise recall on unseen cases without lowering precision.

## How we know it works

The measure is the share of real defects found with the right cause, and the share of findings that are correct, on frozen cases that nobody read while tuning. See [where we stand](README.md#where-we-stand). Stars, rule counts and scores on development cases do not count.
