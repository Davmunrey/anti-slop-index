`git reset --soft HEAD~1`

This removes the last commit and leaves its changes staged. Use `git reset HEAD~1` instead if you want the changes unstaged.

If you already pushed the commit, the remote still has it, and getting rid of it there needs a force-push. Only do that on a branch nobody else has pulled.
