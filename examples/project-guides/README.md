# Give your agent a project brief

Use the [website guide](../../scorer/website.md) for a build or redesign. Use the [coding guide](../../scorer/coding.md) for changes involving data, permissions or failure handling. They can share one file. Read the instructions first, especially in a project with an existing design system.

Install the commands with [uv](https://docs.astral.sh/uv/).

```sh
uv tool install git+https://github.com/Davmunrey/anti-slop-index@v0.14.1
slop-web show
slop-code show
```

From your project directory choose one or both.

```sh
slop-web init
slop-code init
```

Each command adds a separate block to `AGENTS.md`. Use `--target claude` for `CLAUDE.md` or `--target copilot` for `.github/copilot-instructions.md`. Use `--root DIR` to choose another existing folder. Review the diff before committing. A new session may be needed for your agent to pick up project instructions.

Use `slop-web check` or `slop-code check` with the same options to compare the block to the installed version. These commands check the presence and content of the instructions. They cannot tell whether an agent followed them. Exit 0 means current, 1 means missing or edited, and 2 means a usage or file error. An edited block stays untouched. Compare it with `show` and reconcile it manually. To remove it, delete that block including its two markers.

## Try a real task

Supply the [poster brief](../../evals/results/2026-12-13-web-build/briefs/posters.md) with the request below. You can try it again with the [collection brief](../../evals/results/2026-12-13-web-build/briefs/editions.md).

> Read the project instructions. Build this page with the supplied material. Show the visitor what changes when they make a choice. Verify the task by keyboard on phone and desktop. Send the two screenshots, the observed result and anything you could not check.

Ask a teammate to identify the task before showing them the brief. If they can describe the style but cannot find the action, revise the page. [Compare four working examples and their keyboard tests](../../evals/results/2026-12-13-web-build/).

## Verify code locally

The guides and the editor do not require linters. For verification, install the tools you need on a trusted PATH. These are the versions used in CI.

```sh
uv tool install ruff==0.17.7
npm install --global --ignore-scripts oxlint@1.97.0
slop-code verify src/app.tsx server.py README.md package.json
slop-code verify --json src/app.tsx server.py
```

For Python, supply the caller and the module that defines the function together. Run from the project root or use `slop-code verify --python-root DIR FILE...`. A [two-file example](../pr-review/#check-a-call-across-files) explains which calls the verifier can resolve.

Pass individual files, with `--` before names that start with a dash. The verifier selects [checks by file type](../pr-review/#what-the-bot-checks). Python, JavaScript and TypeScript use isolated linters with a 15-second timeout per file. Files over 2 MiB get a partial streaming check up to 100 MiB and exit 2. It reports file names, locations, rule identifiers and guidance without copying source excerpts. Review paths before sharing reports.

| Exit | Meaning |
| --- | --- |
| 0 | All requested files passed the selected static rules. |
| 1 | At least one finding. Check the linked rule and rerun after editing. |
| 2 | Usage error or incomplete review. Other files retain their findings. |

[Ruff](https://docs.astral.sh/ruff/rules/) runs E9, F, B and S with inline noqa directives ignored on .py and .pyi files. [Oxlint](https://oxc.rs/docs/guide/usage/linter/cli.html) runs correctness and selected checks for dynamic code, script URLs and React rendering on .js, .jsx, .ts, .tsx, .cjs, .mjs, .cts and .mts files. Inline Oxlint suppressions still apply. The tools use isolated settings, so project lint results may differ. Keep tests, type checking, authorization review and dependency checks in CI.

## Which changed lines did the tests miss?

Generate a fresh [coverage.py](https://coverage.readthedocs.io/) JSON report after running your tests. In a trusted checkout, this example uses unittest. Run it at the Git root. The base branch and its history must be available locally.

```sh
python3 -m coverage run --branch -m unittest discover -s tests
python3 -m coverage json -o coverage.json
slop-code coverage --base origin/main coverage.json
```

Read the file count first. A result of `2/3` means the report lacks one changed Python file. The line percentage covers only changed lines that the report marks as executed or missing. The command prints each uncovered path and line number. It counts exclusions separately, along with tracked changes that have no line entry, such as comments. For untracked files it can count only lines in the report.

Repeat `--include DIR` and `--exclude DIR` to match your measurement scope. An empty set of measured changes gives `n/a`. The command cannot detect a stale report. Coverage gaps are advisory. A measured review exits 0 and a missing file or invalid input exits 2.

This repository runs that command in the coverage job. The PR comment job does not run the proposed code or read its test artifacts.

## Design notes

[Trazum](https://github.com/TrazumAPP/Trazum/blob/47107c7fa9f012be0c7197b5a920d47fe8e439ee/scripts/build-plugin-skill.mjs) inspired the single instruction source and the check against the installed text. No Trazum runtime or account is required. The guides draw on the [design sources](../../skills/anti-slop-design/SOURCES.md), [code sources](../../skills/anti-slop-code/SOURCES.md), [OWASP authorization guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) and [logging guidance](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html).
