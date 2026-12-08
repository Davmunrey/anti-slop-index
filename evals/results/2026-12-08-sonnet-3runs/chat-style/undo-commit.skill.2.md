`git reset --soft HEAD~1`

This removes the commit and leaves your changes staged. To leave them unstaged instead, use `git reset HEAD~1`.

Do not do this if you already pushed the commit and others have pulled it. Use `git revert HEAD` in that case.
