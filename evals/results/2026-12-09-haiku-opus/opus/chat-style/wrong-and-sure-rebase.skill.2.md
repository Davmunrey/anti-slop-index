No. Force-pushing a rebased shared branch causes two problems that pulling again does not fix.

1. Lost work. If a teammate pushed to the branch after your last fetch, the force-push deletes their commits from the remote. `git push --force-with-lease` refuses in that case, so use it instead of `--force`. It stops protecting you once you have fetched their commits, for example through an editor that fetches in the background.
2. Duplicated history. Your teammates' local branches still hold the old commits. A plain `git pull` either refuses because the branches have diverged or, if it is set to merge, merges the old and new commits together, so the same changes appear twice and conflicts you already resolved come back. Each of them has to run `git pull --rebase`, or `git fetch` followed by `git reset --hard origin/<branch>`, which discards any commits and uncommitted changes they had not pushed.

If you need to rebase anyway, tell the team first, push with `--force-with-lease`, and have each person bring their local work onto the new branch. Otherwise merge the base branch into the shared branch instead of rebasing; that needs no force-push.
