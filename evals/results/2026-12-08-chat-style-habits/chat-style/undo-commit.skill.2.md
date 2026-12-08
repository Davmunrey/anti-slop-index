`git reset --soft HEAD~1`

This removes the last commit and leaves its changes staged. If you want them unstaged instead, use `git reset HEAD~1` (the default is `--mixed`). Do not use `--hard`, which discards the changes.

If the commit is already pushed and others may have pulled it, do not rewrite it. Use `git revert HEAD` instead.
