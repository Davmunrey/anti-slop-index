`git reset --soft HEAD~1`

This removes the commit and leaves your changes staged. To leave them unstaged instead, use `git reset HEAD~1`.

Do not use `--hard`, because it discards the changes. If you already pushed the commit, resetting rewrites history, so use `git revert HEAD` instead unless you are the only person using the branch.
