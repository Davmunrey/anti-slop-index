`git reset --soft HEAD~1`

This removes the last commit and leaves its changes staged. To leave them unstaged instead, use `git reset HEAD~1`.

Warning: if you already pushed that commit, do not rewrite it on a shared branch. Use `git revert HEAD` instead, which adds a new commit that undoes it.
