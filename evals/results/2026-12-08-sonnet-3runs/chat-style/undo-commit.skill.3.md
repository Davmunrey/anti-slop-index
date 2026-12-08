`git reset --soft HEAD~1`

This removes the last commit and leaves your changes staged. Use `git reset HEAD~1` (the default mixed mode) if you want them unstaged but still in your files. Do not use `--hard`, because it discards the changes.

If you already pushed the commit, resetting rewrites history and you would need a force push, which affects anyone who pulled it. In that case `git revert HEAD` is safer, though it creates a new commit instead of keeping the changes uncommitted.
