No. Force-pushing a rebased shared branch rewrites history, and a plain `git pull` will not cleanly fix it for your teammates.

After your force-push, their local branch still holds the old commits. A normal pull merges the old and new histories together, which brings back duplicate commits and conflicts. Any commits they made on top of the old history and have not pushed can be lost or need manual repair if they reset to match your branch.

If you must do it, tell the team first, and push with `git push --force-with-lease`, which refuses to overwrite commits you have not seen. Each teammate then has to move their own unpushed work onto the new history, for example with `git rebase --onto`, before they continue.

On a shared branch, merging instead of rebasing avoids all of this. Rebasing is safe on a branch that only you use.
