No. Force-pushing a rebased shared branch rewrites history, and "pull again" does not repair that for your teammates.

Their local branch still holds the old commits. A normal `git pull` merges the old and rewritten commits together, which produces conflicts and duplicate commits. Any work they committed on top of the old history can be lost or pushed back by accident, and the next person to push can undo your rebase.

If you must do it:

1. Tell everyone on the branch first, and ask them to push their work.
2. Push with `git push --force-with-lease`, which refuses if someone pushed since you last fetched. Do not use plain `--force`.
3. Each teammate then runs `git fetch` followed by `git reset --hard origin/<branch>` (after saving any unpushed work elsewhere), or `git pull --rebase` if they have local commits.

Safer: merge instead of rebasing a branch other people use, and keep rebasing for your own branches that nobody else has pulled.
