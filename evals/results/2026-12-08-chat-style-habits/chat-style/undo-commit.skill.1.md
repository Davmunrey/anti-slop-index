`git reset --soft HEAD~1`

This removes the commit and leaves its changes staged. Use `git reset HEAD~1` instead if you want them unstaged. Both keep your files as they are.

Only do this if you have not pushed the commit. If you have, resetting will put your branch out of step with the remote, and `git revert HEAD` is the safer choice.
