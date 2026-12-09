No. Force-pushing a rebased shared branch breaks your teammates' copies, and a plain `git pull` will not fix it. Their local branch still holds the old commits, so pulling usually creates a merge or conflicts. Do this only after everyone agrees:

1. Ask each teammate to push any work they have on the branch, and wait for them to confirm.
2. Rebase, then run `git push --force-with-lease`. It refuses to overwrite commits you have not seen.
3. Tell each teammate to run `git fetch`, then `git reset --hard origin/<branch>`. This discards local commits and changes that were never pushed, so they must save that work first.