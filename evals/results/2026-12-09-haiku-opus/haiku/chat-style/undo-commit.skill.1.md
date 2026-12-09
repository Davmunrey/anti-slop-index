Run `git reset --soft HEAD~1`. The commit is removed, and its changes stay staged, ready to commit again.

To keep the changes unstaged, use `git reset HEAD~1` instead.

Do this only if you have not pushed the commit. If it is pushed, undoing it needs a force push, which changes history for anyone who pulled it.
