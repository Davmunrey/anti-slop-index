# Security

## Why a list of writing tips needs a security policy

A skill is a set of instructions that an agent follows on someone's machine. A harmful line in a skill is closer to harmful code than to a typo. We review skills the way we review code.

## What we enforce

- Skills contain no shell commands, no install steps and no links outside this repository. CI rejects them.
- Skills never tell an agent to fetch remote content, read files outside the task, or override its other instructions.
- Every change under `skills/` and `.github/` needs a maintainer's review.
- Scripts use the Python standard library only. Three make network calls. `scripts/refresh_stats.py` and `scripts/new_entry.py` only read from `api.github.com`, with the token from `gh auth token` when there is one. `evals/run_evals.py` runs the `claude` command, which calls a model API with your account.
- The index links to third-party repositories and does not copy or run them. A listing is not an audit. Read a skill before you install it, including ours.

## Report a problem

Report privately through [GitHub's vulnerability reporting form](https://github.com/Davmunrey/anti-slop-index/security/advisories/new) if you find:

- a skill or rule in this repository that makes an agent act against its user,
- a listed repository that has turned malicious,
- a flaw in the scripts or workflows.

Please do not open a public issue for these. Include the file, the line and what an agent does when it reads it. We fix the `main` branch only.
