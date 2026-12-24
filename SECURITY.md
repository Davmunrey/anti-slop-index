# Security

## Why a list of writing tips needs a security policy

A skill is a set of instructions that an agent follows on someone's machine. A harmful line in a skill is closer to harmful code than to a typo. We review skills the way we review code.

The [threat model](THREAT_MODEL.md) says who might attack each part and which defenses a change must keep.

## What we enforce

Here a skill means one we publish in `skills/`. The internal ones in `.claude/skills/` hold commands for agents working on this repository.

- Skills contain no shell commands, no install steps and no links outside this repository. CI rejects them.
- Skills never tell an agent to fetch remote content, read files outside the task, or override its other instructions.
- Every change under `skills/` and `.github/` needs a maintainer's review.
- The Python tools have no third-party runtime dependencies. The release process and optional checks use external tools. Review the revision of each Action and skill before installing it.
- The index links to other projects. A listing records what the reviewer read. It does not certify third-party code.

## Pull requests and dependency updates

[CodeQL](https://github.com/Davmunrey/anti-slop-index/actions/workflows/codeql.yml) runs extended security queries for Python, JavaScript and TypeScript, and Actions workflows. It runs on pull requests to main, pushes to main, weekly and on request. Check the [code scanning results](https://github.com/Davmunrey/anti-slop-index/security/code-scanning) separately. A completed analysis can still produce alerts.

[Dependency review](.github/workflows/dependency-review.yml) checks new dependencies reported by the GitHub dependency graph, including development and unknown scopes. A known vulnerability of low severity or higher fails the job. The [branch rules template](.github/main-rules.json) requires these jobs when activated.

[Dependabot](.github/dependabot.yml) checks Actions, Docker, Python and npm versions weekly. Routine minor and patch proposals for the same ecosystem may share a PR. Review release notes, update matching tool pins and wait for CI. A maintainer must approve bot changes. Repository settings control Dependabot alerts and automated security fixes separately.

## Daily checks

The [maintenance job](https://github.com/Davmunrey/anti-slop-index/actions/workflows/maintenance.yml) checks published advisories for the public Python and npm tool versions we test. It also collects recent issue links. Read the run date and any gaps in coverage. See the [scope, exit codes and response steps](examples/maintenance/). Report concerns about this project privately.

## Console and model review, December 13, 2026

We tested the CLI, an isolated SQLite file and a loopback server. We used invented credentials and replies. The checks cover local behavior. We did not test a cloud account or an external provider.

| Boundary | Regression check | What the operator controls |
| --- | --- | --- |
| Team access | The server checks the key and its role before processing a report. A revoked key loses access on the next request. | Use a separate key per person or job. Teams share one database. Run separate instances for physical isolation. |
| Local storage | Serving and recovery require an existing team. A running server refuses to switch database files. On POSIX it rejects shared permissions and links. | Keep the directory private. Protect backups. Restart after a restore. |
| Upload | The CLI checks paths, counts and labels and removes extra fields before sending. The server checks again. | Browser imports send the selected file to your server. Limit access and use HTTPS for teams. File names and commit IDs remain visible. |
| Model advice | Bad arguments stay out of diagnostics. Console keys in source or replies fail local checks. HTTP clients disable wire tracing for uploads and model calls. | Inspect the preview. Credential checks can miss values. A model or proxy may keep anything you send it. |

See the [console setup](examples/console/) and [model guide](examples/pr-review/models.md) for the two data flows.

## Security review, December 12, 2026

This was a source review and a set of offline regression checks. We inspected the generated pages, workflow permissions, metadata requests, skill validation and report formats in the repository. We did not test a live service, audit the hosting account, verify branch protection or run a penetration test. The scope excludes third-party repositories and browser extensions.

| Surface | Checks and changes | What still matters |
| --- | --- | --- |
| Repository metadata | The entry and refresh scripts use the GitHub API. Redirects must stay on the same HTTPS API origin. The offline client tests cover repository renames and rejected destinations. | The client can read a token from the environment or the GitHub CLI. Use only the permissions needed to read metadata. |
| Drafts | The standalone editor reads text locally and scores it in a worker. Its policy blocks network connections from page scripts. Reports omit the draft and file name. | The score card still discloses counts, language and score. Anyone with access to the tab can see the draft. Close the tab on a shared device. |
| Directory and comparisons | Bookmarks and comparison answers use browser storage. Archived web examples run in sandboxed frames. | Some examples request external libraries. Viewing a comparison can contact those hosts. A submitted issue is public. Read the export and remove private details before sending it. |
| Checks on pull requests | The sample workflow uses read access and pins both actions. The pinned scorer leaves matched text out of summaries and logs. Existing tests cover output formatting and redaction. | File paths and rule identifiers remain visible. Earlier releases, including v0.6.0, may print excerpts. The CLI can show excerpts locally. |
| Evaluation | The offline analysis reads saved data. The live runner invokes the Claude CLI with supplied prompts and writes replies to disk. Browser checks serve test pages on loopback with a temporary profile. | Review prompts and skills before a live run. Keep confidential data out of prompts and published fixtures. Model calls use the configured account. |
| Skill publishing | Each skill has a word budget, a credit line, sources and automated checks on wording, commands and links. | A text pattern cannot establish that an instruction is safe. Review the meaning of every change and the sources behind it. |

### Repeat the checks

Run the following from the project root. The browser command needs an installed browser on your path.

```sh
python3 scripts/validate.py
python3 -m unittest discover -s tests
python3 scripts/build_site.py --check
python3 scripts/check_site_browser.py firefox
```

See [GitHub's guidance on workflow security](https://docs.github.com/en/actions/reference/security/secure-use), [Python's redirect handling](https://docs.python.org/3/library/urllib.request.html#urllib.request.HTTPRedirectHandler) and [the browser connection policy](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/connect-src).

## Report a problem

Report privately through [GitHub's vulnerability reporting form](https://github.com/Davmunrey/anti-slop-index/security/advisories/new) if you find:

- a skill or rule in this repository that makes an agent act against its user,
- a listed repository that has turned malicious,
- a flaw in the scripts or workflows.

Please do not open a public issue for these. Include the file, the line and what an agent does when it reads it. We fix the `main` branch only.
