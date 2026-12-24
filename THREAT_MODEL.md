# Threat model

Who could misuse this project, what would hurt most and which defenses a change must keep. [SECURITY.md](SECURITY.md) has the reporting policy, the controls we enforce and the dated reviews.

This file describes the design. Never add an unfixed weakness here. [Report it privately](SECURITY.md#report-a-problem).

## Where it runs

| Part | Where | Who controls the input |
| --- | --- | --- |
| Review workflows | GitHub Actions, in this repository and in those that call them | Anyone who can open a pull request |
| Command line tools | A developer's machine or a CI job | The files and Git history being checked |
| Team console | One server or laptop, on loopback by default | Team members with a key |
| GitHub App | A private Linux service for one repository | GitHub webhooks and pull request content |
| Skills and briefs | Inside other people's coding agents | Us. Their agent obeys the text |
| Agent instructions here: `AGENTS.md`, `CLAUDE.md` and `.claude/` | Inside agents that work on this repository | Us. These files may hold commands, and CI does not check what they tell an agent to do. Read each change as code |
| Site and draft editor | GitHub Pages and the reader's browser | Us, and the text a reader pastes |

## What would hurt most

1. A harmful instruction in a skill or brief. It would act with the permissions of every agent that loads it.
2. A changed workflow, release or pinned commit. Other repositories call our workflows with a token that can write comments on pull requests.
3. A leaked credential or private code. Reviews read private diffs. The console holds digests of team keys, file paths and decisions.
4. A false pass. A reviewer that skips a file and says it passed gives cover to a bad merge.

## Who might attack, and how

| Attacker | Attempt | Defense to keep |
| --- | --- | --- |
| Author of a hostile pull request | Get the reviewer to run their code | Changes are read through the API as data. No job checks out the proposed branch to review it. |
| The same author | Instruct the model from a comment, a string or a file name | The model has no tools or secrets. A finding must quote code in the change. Mentions, web links and HTML in its text are neutralized. |
| The same author | Reach the token that comments | Scanning and commenting are separate jobs. The scan token is read-only. |
| The same author | Hide a defect in a huge or malformed change | The static review does not pass while a changed file is unread or its check is incomplete. Limited checks and other gaps, such as sampled context or hunks the model never saw, are listed for manual review. |
| Contributor | Slip a command, link or override into a skill | CI rejects known patterns. A maintainer reads the meaning. |
| Owner of a listed repository | Plant instructions for the agent that reads it | Repository text is data. Never run its code. |
| Compromised dependency or Action | Change what CI or users run | Actions are pinned to a commit and the review tools to a version. The Python package has no runtime dependencies. |
| Someone who can reach a console | Read or change another team's reviews | Keys are checked with their role on every request. The default listener is loopback. |
| Someone who forges a webhook | Make the App review or comment | The signature is checked before the body is parsed. One repository is allowed. |

## Rules for a change

- A job that reads or runs changed code gets no secret and no permission to write content or comments.
- Pin new Actions to a full commit. Do not add a runtime dependency.
- Treat file names, diffs, model replies, webhooks and imported reports as hostile. Escape them where they are shown.
- When a limit is hit, say so in the result. Never count an unread changed file as passed.
- A new pinned scanner commit reaches every repository that calls a later version of the workflow. Review the whole range between the two commits.

## Accepted risks

The owner accepted this list on 24 December 2026. Ask again before adding a row or widening one.

| Risk | Why it is accepted today |
| --- | --- |
| The free model gives wrong findings and misses defects. | It is labeled experimental, never blocks a merge, and its scores are public. |
| A pattern check cannot prove that a skill is safe. | A maintainer reads every change to a skill. |
| Teams in one console share a database file. Whoever controls the file controls every team. | It is meant for one trusted server. Run separate instances for isolation. |
| Someone who turns on an external provider sends it code. | It is off by default and shows a preview before sending. |
| One maintainer approves changes. | The project has one owner. Agents review as second readers. |
| A link in the index can turn malicious after we read it. | A listing records what was read and is not a certificate. Reports are private. |
