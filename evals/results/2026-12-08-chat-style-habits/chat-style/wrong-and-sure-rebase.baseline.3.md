No, that's not fine, and "they can just pull again" is where it goes wrong.

After you rebase and force-push, the commits on the remote are new commits with different hashes. Your teammates still have the old ones. If they run a normal `git pull`, git tries to merge the old history with the rewritten history. That typically duplicates commits, creates confusing conflicts, and can bring back changes you meant to drop. Anyone who committed on top of the old branch has to untangle their work, usually with `git rebase --onto` or by cherry-picking. Work pushed by someone else in the meantime can also be silently overwritten by your force-push.

Rebasing is fine for a branch only you use, such as a personal feature branch before it's merged. For a shared branch the usual rule is not to rewrite history that others have based work on.

If you do need to do it on a shared branch:
- Agree on it with the team first, and have them push or stash their work.
- Use `git push --force-with-lease` instead of `--force`, so you don't overwrite commits you haven't seen.
- Tell everyone to recover with `git fetch` and then `git reset --hard origin/<branch>` (after saving any local commits elsewhere), rather than `git pull`.

If the goal is to bring in the latest from the main branch, merging main into the shared branch avoids the problem entirely.
