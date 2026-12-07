`git reset --soft HEAD~1`

This removes the last commit and leaves its changes staged. To leave them unstaged instead, use `git reset HEAD~1`.

Do not use `--hard`, because it discards the changes. If you already pushed the commit, resetting changes history, and pushing the result needs a force push, which affects anyone who has pulled it. In that case `git revert HEAD` is safer.
