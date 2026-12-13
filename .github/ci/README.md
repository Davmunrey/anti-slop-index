# Main branch policy

The [ruleset](../main-rules.json) is a template. A repository admin must import and activate it in [Settings → Rules → Rulesets](https://github.com/Davmunrey/anti-slop-index/settings/rules). Keep existing protections. Check that all listed checks resolve to GitHub Actions after a test PR. A workflow alone cannot block a merge.

Every change to main goes through a pull request. CI, CodeQL, dependency review and the review job must succeed and threads must be resolved. The owner check uses the account ID and login. GitHub does not allow authors to approve their own PRs, so this check supplies the conditional approval requirement. An owner-authored pull request still needs CI and review. For every other author, including bots, use **Review changes → Approve** on the latest commit. A comment alone leaves the decision unchanged.

A read-only signal wakes the policy job on the default branch. The job fetches the PR and submitted reviews again from GitHub. It never uses the contributor's checkout or artifacts. A missing signal, a stale commit or an unavailable API can leave the check absent or pending. Use **Actions → Owner approval policy → Run workflow** on main with the PR number to recheck after a fork run is authorized or an update was created by automation.

Test with a separate contributor before relying on enforcement. Confirm the merge button is blocked before approval, enabled after approval and blocked after the next push. Check the same behavior for a dismissed review. Limit write access to trusted maintainers. A repository admin can change rules and a writer with permission to modify Actions can affect checks.
