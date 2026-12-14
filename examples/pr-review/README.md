# Review a pull request on GitHub

[**Review your own branch**](first-review.md) locally or on GitHub. The [current template](current-review.yml) calls a fixed revision of the workflow. See [the import trace on PR #213](https://github.com/Davmunrey/anti-slop-index/pull/213#issuecomment-7677581753). Choose one setup.

To maintain a copy of the workflow yourself, copy [review.yml](../../.github/workflows/review.yml) into `.github/workflows/review.yml` on your default branch. The file pins both jobs to the same reviewed scanner. Your repository must allow GitHub Actions and grant the listed permissions. To compare two open proposals, [install the separate manual workflow](#compare-by-pr-number-in-github-actions).

For the last published release, use the [anti-slop.yml](anti-slop.yml) template. It calls the v0.16.0 workflow. That workflow blocks only on findings a pull request introduces and states the verdict first. It draws the import graph and answers the three [review questions](#ask-about-this-revision). The [current template](current-review.yml) calls the same review at a fixed commit, for teams that pin commits instead of tags. To add the free model review as well, use [model-review.yml](model-review.yml) and read [its guide](model-review.md#add-it-to-your-repository).

Open a PR or push a change. Drafts get a review too. On a branch in the same repository, the bot updates one comment. For a fork or a Dependabot push, the automatic check runs with read access and reports in the Actions summary. GitHub may ask a maintainer to approve the run. The PR author, a collaborator or a maintainer can ask for a fresh comment on either kind of PR by posting this line in the conversation.

```text
@anti-slop review
```

You can also write `/anti-slop review`. The workflow matches standalone commands in the comment body. GitHub Actions posts the result as `github-actions[bot]`. There is no separate app to install. Inline review replies do not trigger it.

[Read the review on PR #93](https://github.com/Davmunrey/anti-slop-index/pull/93#issuecomment-7662029122) · [See the automatic check on PR #94](https://github.com/Davmunrey/anti-slop-index/pull/94#issuecomment-7662040570)

For a second opinion, [preview a patch and choose a model](models.md) or [compare commits inside OpenCode](../opencode/). Both options are separate from the GitHub workflow.

## Ask about this revision

Use one command per conversation comment on an open PR. The same author and collaborator checks apply. Each command scans the current commit again and updates the review comment. It works with the pinned workflow on this branch.

| Command | What the response covers |
| --- | --- |
| `/anti-slop explain` | Where to start with the first finding or missing evidence |
| `/anti-slop tests` | Business examples to replay and suggested checks for changed files |
| `/anti-slop coverage` | Paths that still need manual inspection, including deletions |

These are three fixed questions. They use the static report and never send your code to a model. The coverage answer describes what the reviewer could read. Use a test coverage report for executed lines.

## What appears in the comment

The comment opens with what blocks the check. **Why this result** comes first, then incomplete files, blocking findings and the manual review list. Four sections stay collapsed until you select them: older findings, **Import impact**, **What changed** and **File coverage**. Each label carries a count, for example `Import impact · 3 changed modules · 116 potential dependents`.

**Why this result** explains the outcome on every automatic review. It separates findings from suggestions and flags missing evidence. The Actions summary carries the same explanation. No command is needed. If your workflow calls an older revision, update its `uses` line from [current-review.yml](current-review.yml). Keep the full commit hash.

**Why it matters** connects an edit to a check. If a comparison excludes equality, an order exactly at the threshold can move to a different branch. Test just below, at and above the threshold. When a patch is truncated or the reviewer cannot identify a specific operation, the advice stays general. A reviewer still needs to confirm the intended behavior.

Each finding links to its file and line at the reviewed commit. It includes a column, rule, explanation and suggested change. A missing tool or unreadable file gets a reason and a next step. A new review replaces the earlier comment. If the head commit changes before publication, the publisher discards the obsolete report.

Findings on changed lines appear first. The review groups findings elsewhere in the file separately. If the patch is missing or incomplete, affected findings stay visible in a separate group. A changed line can still contain an older problem, and it still blocks the check.

A finding on an unchanged line of a modified or renamed file blocks unless the reviewer proves it is older. The reviewer reads the base version of the file and runs the same checks on it. It looks for the same rule on a line with the same text, ignoring spaces at either end. Each finding in the base can account for one finding in the pull request. Proven findings move to a collapsed group, **Found before this pull request · does not block**, and **Why this result** counts them. If the base file is missing, large or binary, or its check is incomplete, the finding keeps blocking. **Why this result** then says how many files could not be compared and why: the time ran out, the base could not be read, the comparison limit was reached or the base check did not finish. Findings from checks across files, such as calls and examples, also keep blocking.

An edit can make an older line riskier without changing it. For example, a new argument can reach an existing subprocess call. That older finding stays in the comment but no longer blocks, so read the group before you merge.

Expand **File coverage** to see the first 40 paths. The comment shows up to 12 findings and highlights up to four incomplete files. The Actions summary lists the returned paths, followed by linked locations, rules and fixes beyond the preview. It warns if details reach the summary size limit. Use `slop-code verify -- PATH...` locally for the per-file reports.

Some archived chart answers in this repository contain a single Python block inside Markdown fences. The comment counts these separately when it reads unchanged files. The checker parses the code inside each block and keeps it out of the project's call graph. Invalid blocks still appear in the list of files it could not parse.

## Which tests depend on this change?

The current workflow links [unchanged importers](impact.md#read-the-graph-in-a-pull-request) for Python, JavaScript and TypeScript. For example, edit only the shipping rule in [shipping.ts](checkout/shipping.ts). The report points back to the import in [cart.ts](checkout/cart.ts#L3). Check the three totals there. A path through an importer alone cannot tell you whether the result changed.

Expand **Import impact** to see a diagram of these paths. Changed modules come first, and each arrow points from a file to one that imports it. Changed modules have square corners, importers round corners and test candidates are pill-shaped, so the three kinds differ without color. The comment draws up to 15 files and 20 arrows. A line under the diagram counts the paths it left out. The Actions summary draws up to 60 files and 80 arrows, then lists every path. In the comment, the linked list sits under the diagram in a collapsed section of its own, for screen readers and clients that show only text.

File names come from the pull request, so the diagram never copies them as they are. Each file gets a generated ID such as `n0`. Its label keeps ASCII letters, digits, underscores, dots, slashes and hyphens, and replaces any other character with an underscore. A long path keeps its parent folder and file name. The diagram contains no links or click actions. When the comment runs short of space, it drops the diagram before any import path and says so. Findings and the manual review list always stay.

Use `/anti-slop tests` for [links to assertions](assertion-evidence.md#find-the-test-in-a-large-pull-request) when the reviewer predicts that a test will fail. These predictions have stronger evidence than a filename that looks like a test. Keep an eye on skipped files and unresolved imports in large changes.

## What the bot checks

| Files | Check | What to check yourself |
| --- | --- | --- |
| Python | Ruff, [resolved calls](#check-a-call-across-files), [selected assertions](assertion-evidence.md) and [boundary test suggestions](python-boundaries.md) | Other behavior, types and dynamic imports |
| JavaScript, TypeScript | Oxlint, [local flow suggestions](javascript-flow.md) and [explicit fee examples](conditional-pricing.md) for supported expressions | Other behavior, types and project conventions |
| Java, C#, Go, Rust, PHP | [Selected integer guards](integer-guards.md) with the optional parser | Other conditions, types and runtime behavior |
| JSON, JSONL, TOML | Parsing, including duplicate JSON keys. TOML gets basic checks on Python 3.9 and 3.10 | Required fields and schema |
| YAML and CFF | Basic layout | Parse with your application and validate the schema |
| HTML, XML, SVG | Selected HTML checks, XML parsing, SVG root and script tags | Rendering and interactions |
| PNG, JPEG, GIF, WebP, PDF | File signature and selected structural checks | Open the file and verify its contents |
| Markdown, CSS, other text and files without an extension | Merge markers, control characters, empty Markdown links or unmatched CSS braces as applicable | Language syntax, links and meaning |
| Other binary data | Size and SHA-256 when fully read | Use the native viewer or validator |
| Deleted paths | Record the deletion | Inspect callers and references |

The reader follows [GitHub's file pages](https://docs.github.com/en/rest/pulls/pulls#list-pull-requests-files) up to 3,000 paths. It can fetch text in batches of 20, verify each Git object ID and retry missing blobs separately. It requests smaller pages when a response is too large. A failed read can fall back to raw bytes. Reviews stop early when the time or API budget runs low.

The full checks run on files up to 2 MiB. Larger files stream up to 100 MiB. A complete stream gets a digest and UTF-8 text gets a merge marker check. A stream, an unknown binary or a Git LFS pointer still needs a separate review. The bot never downloads an LFS target.

## Check free shipping

A pull request changes `totalCents >= thresholdCents` to `totalCents > thresholdCents` in [shipping.ts](checkout/shipping.ts#L5). An order of €50 now incurs a shipping fee. Orders of €49.99 and €50.01 behave as before. [Try the three totals](https://davmunrey.github.io/anti-slop-index/) or reproduce the check in this repository.

Use the current review workflow above. Put your expected results in [anti-slop.contracts.json](../../anti-slop.contracts.json) on the base branch. Review changes to those expectations separately.

To try the same check locally, start at the root of this repository in a clean virtual environment with npm available.

```sh
python3 -m pip install git+https://github.com/Davmunrey/anti-slop-index@be58d2d6fdbcf390052eba702005bf8dc0f9ecc0 ruff==0.17.7 ast-grep-py==0.51.4
npm install --prefix "$VIRTUAL_ENV" --ignore-scripts --no-save oxlint@1.97.0
export PATH="$VIRTUAL_ENV/node_modules/.bin:$PATH"
export ANTI_SLOP_AST=1
slop-code verify --contracts anti-slop.contracts.json \
  examples/pr-review/checkout/pricing.py \
  examples/pr-review/checkout/shipping.ts \
  examples/pr-review/checkout/cart.ts
```

All four examples should pass, including the Python discount. In a disposable copy, remove the equals sign and repeat the last command. Expect `LOGIC001` at line 5 for the exact threshold. The checker evaluates a limited set of expressions without running the proposed code. Run your own tests for database, network and other runtime behavior. To include existing analyzer results, pass `--sarif report.sarif` to `verify`.

Try two more business rules with the current workflow. [Trace an invoice through a Python helper](../maintenance/#trace-a-shipping-fee-into-a-python-invoice) or [check a suspended Pro account in TypeScript](conditional-pricing.md#what-happens-when-a-pro-account-is-suspended). Each example includes a failing version and a fix. To use one in your own pull request, put its `example` object in the `cases` array of the base manifest and use the matching file name.

## From a finding to a test

- [Trace a Python invoice across files](python-invoices.md). Check how changing an imported helper affects the caller.
- Use [`slop-code graph`](repository-graph.md) to find importers in local Python, JavaScript and TypeScript repositories. Name each checkout and link packages explicitly.
- Run [`slop-code generate-tests`](generate-tests.md) with the file path in the manifest. Inspect the tests before running them on trusted code.
- Preview a [boundary fix](repair/) with `slop-code repair`. Only `--apply HASH` writes an edit. Check the diff and run your tests.
- [Query earlier team decisions](team-feedback.md) from a local console export. A past decision leaves today's checks in place.

## Compare two revisions

Run from the root of a trusted clone with both commits available locally. Use Git with support for `--no-lazy-fetch`. The two trees are compared directly. To see the changes introduced on a branch since it split from main, use the merge base.

```sh
slop-code compare --base main --head HEAD
slop-code compare --base "$(git merge-base main HEAD)" --head HEAD --json
```

Use a previous review SHA as the base to see what the author changed since your last pass. Use the two head SHAs to compare competing PRs. Local edits outside the commits stay out of the report. Exit 1 means findings and 2 means incomplete. Exit 0 includes limited checks. Look for basic file coverage, missing context, deletions and removed examples before approving.

## Compare by PR number in GitHub Actions

Copy [compare-prs.yml](../../.github/workflows/compare-prs.yml) into `.github/workflows/compare-prs.yml` on the default branch of the repository you want to review. It can run independently of the automatic PR reviewer. In this repository, open [Compare two pull requests](https://github.com/Davmunrey/anti-slop-index/actions/workflows/compare-prs.yml).

1. Go to **Actions → Compare two pull requests → Run workflow** on your trusted default branch.
2. Enter the numbers of two different open PRs targeting the same branch. Start the run and open its summary.
3. Check both commit links. Read the shared paths with different results, then the findings and suggested checks for each PR. If either PR changed during the scan, run it again.

The workflow finds where each proposal split from its target branch. Both reviews use a common ancestor of those starting points. When they differ, the report warns that changes from the target branch may also appear. The comparison reads Git objects into a temporary bare repository without checking out either proposal. It requires read access to repository contents and PRs. It posts no comments and sends nothing to a model.

The job reports failure if either review finds a problem or the comparison cannot finish. A limited review may still pass. Inspect the summary for omitted context, removed business examples and files that need manual checks. For a different baseline or closed PRs, use the local command with explicit commits.

## Compare two pull requests

Use the pinned installation, linters and parser from the [free shipping example](#check-free-shipping).

For example, fetch the two GitHub heads into local tracking refs. Replace 12 and 17 with your PR numbers. Select the same starting commit for both proposals. The following example assumes both started from the local `main` commit.

```sh
git fetch origin pull/12/head:refs/remotes/origin/pr-12 pull/17/head:refs/remotes/origin/pr-17
slop-code compare --base main --head origin/pr-12 --against origin/pr-17
```

Check **Changed by both with different results** first. These paths differ in content or file mode between the two proposals. Inspect the two reports to see whether either proposal breaks a caller or contradicts a business example. A shared path alone does not establish a merge conflict. If branches started at different points, unrelated changes since the selected base can also appear.

Use `--json` for both full reports and the path groups. A partial inventory leaves uncertain paths in `unknown`. Findings on either side give exit 1. An incomplete comparison takes priority and gives exit 2. A smaller finding count cannot establish which proposal meets the requirements.

### Compare the same business example

For two revisions of the same PR, use the same base with the previous head as the left proposal and the current head as the right. Look for an example that changed from a mismatch to a match. Check the original requirement before accepting the change.

The local comparison and the Actions summary align static predictions by the one-based case number in the base commit's `anti-slop.contracts.json`. The two sides can have different sets of checks.

| Result | Meaning |
| --- | --- |
| match | The predicted value agrees with this base example. |
| mismatch | The predicted value disagrees. Find the corresponding `LOGIC001` location. |
| unknown | The checker could not read or evaluate this target. |
| not checked | The report has no explicit result for that case, for example when its target was unchanged. |

Each side's JSON stores these results in `context.base_examples` when present. New expectations from a proposed manifest stay out of this table. The report omits argument values, expected values and actual values. Check the original manifest locally and run the project's own tests.

### What changed and how to check it

The local comparator explains each path. The current GitHub scanner previews up to three changes in the PR comment. Open the Actions summary for the remaining paths and individual blocks of edits. Each explanation suggests a check. Only the findings and recorded check counts tell you what the verifier actually found or checked.

For example, a comparison can now exclude equality. Test the value at the threshold and its two neighbors. When the patch changes a function signature, check calls outside the diff. An added HTTP request suggests checking the outgoing data and simulating a timeout. An access condition calls for allowed, denied and signed-out tests. These clues come from individual lines. An alias or a multiline expression may fall back to a check based on file type.

A multi-block patch shows up to 32 blocks per file, with omitted counts. Local explanations require a text diff up to 32 KiB and source versions up to 128 KiB and 1,024 lines each. Large or missing patches can still receive file checks. GitHub also limits the size of comments and summaries.

## Check a call across files

[The price function](checkout/pricing.py) requires a named discount. [Its caller](checkout/__main__.py) passes `discount=150`. Both files pass Ruff even if someone drops the keyword. Python then rejects the call before it can calculate the total.

From the repository root, run the verifier with both paths. Install Ruff first.

```sh
slop-code verify examples/pr-review/checkout/__main__.py examples/pr-review/checkout/pricing.py
```

The report should show one checked call and zero findings. In a local copy of the caller, replace `total(1000, discount=150)` with `total(1000, 150)` and repeat the command. Expect `PY-CALL001` at the call and a second location at the definition. Restore the keyword to clear the finding. Run `python3 -m checkout` from `examples/pr-review` to check the expected total of 850 cents.

| Rule | What to check |
| --- | --- |
| PY-CALL001 | Extra positional values, including values that require a keyword |
| PY-CALL002 | Missing required arguments |
| PY-CALL003 | A positional-only parameter passed by name |
| PY-CALL004 | More than one value bound to the same parameter |
| PY-CALL005 | A keyword the function does not accept |

The extra check reads Python syntax without importing modules or evaluating defaults. It matches explicit calls to top-level functions in the same file or another supplied file. The current review workflow also reads a bounded selection of unchanged Python and TypeScript files. Check its context counts for gaps. With local `verify`, include both the caller and the definition. Absolute imports use the project root and its `src` directory. The CLI defaults to the working directory. Set `--python-root DIR` to change it.

The analysis skips ambiguous names, decorated functions, argument unpacking, methods and syntax the running Python version cannot parse. It considers `.py` files up to 128 KiB each with an 8 MiB total budget. A call count tells you how many calls were matched. The JSON report uses `calls_checked` on those files and `definition` on mismatches. Keep behavior tests for the value returned.

## Before merging

Check that the comment matches the latest commit. Read the file table, verify basic checks and deletions manually, and reproduce each finding. A finding, incomplete result, missing path or empty inventory fails the automated review. The comment is posted first when the workflow has write access. A clean static check can still require manual work. To enforce the result on your branch, require the **Review result** check in your repository rules. A comment request runs separately from the PR event.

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
