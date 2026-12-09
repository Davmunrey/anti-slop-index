`git reset --soft HEAD~1`

This removes the last commit and keeps its changes staged. To keep them unstaged instead, run `git reset HEAD~1`.

If you already pushed that commit, your next push will need `--force`, which rewrites the branch for anyone who has pulled it.
