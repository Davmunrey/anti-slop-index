No. Force-pushing a rebased shared branch can lose work, and it leaves your teammates with diverged copies.

Lost work: if a teammate pushed after your last fetch, `git push --force` deletes their commits from the remote. `git push --force-with-lease` refuses in that case, but it only protects commits you have not fetched yet.

Diverged copies: your teammates' local branches still contain the old commits. A plain `git pull` merges the old and new versions, which duplicates commits and can bring back changes you removed during the rebase. Each teammate has to run `git pull --rebase`, or `git fetch` followed by `git reset --hard origin/<branch>`, which discards any local commits they have not pushed.

It works if everyone agrees first, pushes their work before you rebase, and knows how to update afterwards. Otherwise, merge the target branch into the shared branch instead of rebasing it.
