No. A force push of a rebased shared branch is not fine by default, and teammates cannot fix it just by pulling again.

After a force push, their local branch still holds the old commits. A normal pull then usually creates merge conflicts or duplicate commits.

Before you rebase a shared branch:
1. Tell your teammates, and ask them to push any work they have on it.
2. Use `git push --force-with-lease` instead of `git push --force`. It refuses to overwrite commits you have not seen.
3. Tell each teammate to save their unpushed work, then run `git fetch` and `git reset --hard origin/<branch>`. The reset deletes their unpushed local commits.

Or avoid the rewrite: merge the main branch into the shared branch instead of rebasing it.
