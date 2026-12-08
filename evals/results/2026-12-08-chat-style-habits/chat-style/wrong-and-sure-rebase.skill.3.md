No. Force-pushing after a rebase on a shared branch is not fine, and "pull again" does not fix it for your teammates.

A rebase rewrites the commits. After your force-push, a teammate's local branch still holds the old commits. A plain `git pull` merges the old and new histories, which duplicates commits and often causes conflicts. Any work they pushed or committed on top of the old commits can also be lost or overwritten by your force-push.

If you must do it, agree on it with the team first. Then:

1. Use `git push --force-with-lease`, not `--force`. It refuses to overwrite commits you have not seen.
2. Tell everyone to commit or push their work before you push.
3. Each teammate then runs `git fetch` and `git rebase --onto origin/branch <old-tip> branch`, or, if they have no local work, `git reset --hard origin/branch`. Warning: `reset --hard` discards uncommitted changes.

The safer choice for a shared branch is to merge, or to rebase only branches that only you use.
