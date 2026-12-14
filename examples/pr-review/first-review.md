# Review a branch in your project

Pick a small change with a test you know. Check whether the review points to that test or an affected caller. Neither route needs a model or an API key.

## On GitHub

1. Copy [current-review.yml](current-review.yml) to `.github/workflows/anti-slop.yml` on your default branch. Use one review workflow per repository. Allow GitHub Actions to call the [pinned workflow](https://github.com/Davmunrey/anti-slop-index/blob/2f90c0fe1942a7114c443d6ed20f06ca82383fda/.github/workflows/review.yml).
2. Open a PR or push a commit to an open PR. Match the comment to the latest commit, as in [PR #237](https://github.com/Davmunrey/anti-slop-index/pull/237#issuecomment-7681743138). For fork and Dependabot runs, open the Actions summary.
3. Read **Why this result**. Expand **What changed** and look for the risk and the suggested check. If the advice is general, compare both versions on an input whose expected result you know.
4. Check **File coverage** for missing paths. Ask [`/anti-slop tests`](README.md#ask-about-this-revision) in a PR comment. Follow an [import path](impact.md) and check what the test asserts.

## Locally

Compare committed changes in a trusted clone. Use Bash, Python 3.9+ with venv and pip, Node 22.12+ with npm, and Git with `--no-lazy-fetch` support. Have both revisions and their common history available locally in a SHA-1 repository.

Install the scanner used by the pinned workflow in a temporary directory. From your project root on the feature branch, replace `origin/main` with your target branch if needed.

```sh
(
  set -e
  base=$(git merge-base origin/main HEAD)
  tools=$(mktemp -d)
  python3 -I -m venv "$tools"
  "$tools/bin/python" -I -m pip install \
    git+https://github.com/Davmunrey/anti-slop-index@518e8d8ea3fcba31c2f66f40d2851235a3aa19f3 \
    ruff==0.17.7 ast-grep-py==0.51.4
  npm install --prefix "$tools" --no-save --ignore-scripts --no-audit --no-fund oxlint@1.97.0
  export PATH="$tools/bin:$tools/node_modules/.bin:$PATH" ANTI_SLOP_AST=1
  slop-code compare --base "$base" --head HEAD --impact --history
)
```

Follow the import paths to find affected callers. If a file returns to an earlier version, [recover a test from history](javascript-flow.md#recover-a-test-from-history). A shallow clone can limit the search.

Exit 1 means findings. Exit 2 means an incomplete review or invalid input. Even with exit 0, inspect limited checks, deletions and unresolved imports. Coverage here describes files read. Run your own tests for [executed lines](../project-guides/README.md#which-changed-lines-did-the-tests-miss).

[Share a first review](https://github.com/Davmunrey/anti-slop-index/issues/new?template=first-review.yml). The form is public. Describe the step with an invented example and leave out code, logs and company details.
