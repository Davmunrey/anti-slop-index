Not quite. Force-pushing after a rebase is exactly what causes trouble on a shared branch, and "they can just pull again" doesn't work the way you'd hope.

A rebase rewrites history: your commits get new hashes. After you force-push, your teammates' local branches still contain the old commits. If they run a normal `git pull`, Git tries to merge the old history with the new, and they get duplicate commits, confusing conflicts, or the old commits sneaking back in. If someone has unpushed work based on the old commits, it can get tangled or lost, and a later push from them can undo your rewrite.

**The usual rule:** don't rebase commits that others have already based work on. Rebase your own private or feature branches freely, but not a shared one.

**What to do instead**
- Merge the target branch into the shared branch (`git merge main`), which adds a commit and doesn't rewrite history.
- Or rebase only when everyone agrees, and tell the team first.

**If you must rewrite a shared branch**
- Use `git push --force-with-lease`, not `--force`, so you don't overwrite commits you haven't seen.
- Tell everyone before you do it.
- Teammates then need to either `git fetch` and `git reset --hard origin/<branch>` (after saving unpushed work elsewhere) or `git pull --rebase`, and for local commits, `git rebase --onto` the new history.

For a branch only you use, force-pushing after a rebase is fine.
