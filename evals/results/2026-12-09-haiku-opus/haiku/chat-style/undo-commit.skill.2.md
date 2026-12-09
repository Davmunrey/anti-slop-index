Run `git reset --soft HEAD~1`. The commit is removed, and its changes stay staged.

If you want the changes unstaged, run `git reset HEAD~1` instead.

Do not do this if you already pushed the commit. Others may have it. Use `git revert HEAD` to add a new commit that undoes it.
