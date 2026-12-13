## Choose how the review reaches GitHub

| Need | Use | What runs |
| --- | --- | --- |
| A required merge check, automatic review or on-demand review | [GitHub Actions workflow](https://github.com/Davmunrey/anti-slop-index/blob/main/.github/workflows/review.yml) | GitHub Actions scans the changed files and publishes the result. |
| A bot with its own identity for one repository | [Self-hosted GitHub App](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/pr-review/github-app.md) | Your Linux service receives signed events and reads files through the GitHub API. |

Pick one to avoid duplicate comments. The [Action at the repository root](https://github.com/Davmunrey/anti-slop-index/blob/main/action.yml) scores text. Use the review workflow for code.

## Check the first Actions review

1. Review and copy [review.yml](https://github.com/Davmunrey/anti-slop-index/blob/main/.github/workflows/review.yml) to `.github/workflows/review.yml` on your default branch. Check that the repository allows Actions and the permissions in the workflow.
2. Open a test PR with a new `fees.json` containing `{"fee": 100, "fee": 200}`. Look for `json-duplicate-key` on line 1. Remove the duplicate and push. On a branch in the same repository, one comment should update.
3. Match the displayed revision to the latest commit. Expand **File coverage**. Inspect deleted files, skipped checks and basic file checks separately. [PR #93](https://github.com/Davmunrey/anti-slop-index/pull/93#issuecomment-7662029122) shows an actual review.

On a fork or a Dependabot push, check the Actions summary. A maintainer may need to approve the run. The PR author or a collaborator can post `/anti-slop review` as a standalone conversation comment. An inline reply will not trigger it.

## Try the private App offline

From a [source checkout](https://github.com/Davmunrey/anti-slop-index/wiki/Getting-started), run the signed sample event.

```sh
python3 -I integrations/github-app/app.py demo
```

Expect one finding at `fees.json:1:14` for `json-duplicate-key`. This uses simulated GitHub responses. For deployment, follow the [registration and service guide](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/pr-review/github-app.md#prepare-a-server). An HTTP 202 confirms the job entered the queue. Verify the comment and commit ID on a test PR before relying on delivery.
