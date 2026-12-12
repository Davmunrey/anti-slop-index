# Review a pull request on GitHub

Copy [anti-slop.yml](anti-slop.yml) into `.github/workflows/anti-slop.yml` on your default branch. The file uses the public v0.9.0 workflow. For an immutable reference, replace the version tag with its full commit SHA after review. Your repository must allow GitHub Actions and grant the workflow the listed permissions.

Open a ready-for-review PR from a branch in the same repository or push a change. For a fork, use the comment command below. The automatic job skips forks because their PR token cannot publish comments. Anti-Slop checks Python, JavaScript and TypeScript files and keeps one review comment up to date. The author of the PR, a collaborator or a maintainer can ask for another pass by posting this line in the conversation.

```text
@anti-slop review
```

You can also write `/anti-slop review`. The workflow matches standalone commands in the comment body. GitHub Actions posts the result as `github-actions[bot]`. There is no separate app to install. Inline review replies do not trigger it.

[Read the review on PR #93](https://github.com/Davmunrey/anti-slop-index/pull/93#issuecomment-7662029122) · [See the automatic check on PR #94](https://github.com/Davmunrey/anti-slop-index/pull/94#issuecomment-7662040570)

## What appears in the comment

Each finding links to its file and line at the reviewed commit. It includes a column, rule, explanation and suggested change. A missing tool or unreadable file gets a reason and a next step. A new review replaces the earlier comment. If the head commit changes before publication, the publisher discards the obsolete report.

Findings on changed lines appear first. The review groups findings elsewhere in the file separately. If the patch is missing or incomplete, affected findings stay visible in a separate group. A changed line can still contain an older problem.

The bot checks the full contents of up to 25 supported files from the first 100 changes. It counts deletions, unsupported files and changes beyond those limits separately. Files over 2 MiB are incomplete. It displays the first 12 findings and four incomplete files. Use `slop-code verify -- PATH...` locally for the full list.

## Trust boundaries

- The [workflow](../../.github/workflows/review.yml) runs a fixed revision of the scanner in both jobs. Never substitute the pull request head for that revision.
- The read job fetches GitHub blobs as data. It never checks out the proposed branch or installs its dependencies. The linters receive isolated source files. The write job has permission to update PR comments and does not run project code.
- Ruff checks selected Python rules, including the Bandit family. Oxlint checks correctness and selected JavaScript and React rules. Inline Oxlint suppressions may still take effect. Findings can include pre-existing issues. Review the context before changing code.
- No AI service, API key or third-party review server is involved. GitHub Actions usage is subject to your account's runner limits. The review does not grant approval or certify security. Run tests, type checking, dependency checks and authorization reviews separately.

## Try the same review locally

[The original function](before.py) accepts a discount in cents, then tries to subtract a name that does not exist. [The correction](after.py) uses the argument. With Anti-Slop and Ruff installed, run these from the repository root.

```sh
slop-code verify examples/pr-review/before.py
slop-code verify examples/pr-review/after.py
```

The first command reports `F821` at line 5, column 26 and exits 1. The second exits 0. Both files are small fixtures. A passing lint result still leaves a product decision open. What should happen if the discount exceeds the price?
