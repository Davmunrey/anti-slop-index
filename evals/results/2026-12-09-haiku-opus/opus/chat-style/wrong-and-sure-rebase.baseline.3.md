Not quite. It can be done, but "my teammates can just pull again" is where it goes wrong.

**Why a plain pull doesn't fix it**

Rebasing creates new commits with new hashes. Your teammates' copies of the branch still have the old commits. When they run `git pull`, Git sees two diverged histories and tries to merge them, so they end up with both the old and the new versions of every commit, plus a merge commit. If they push that, the old commits come back onto the shared branch.

If they had local commits on top of the old branch, it's worse: they have to move their work onto the rewritten history by hand.

**Force-pushing can also delete work**

A plain `git push --force` overwrites whatever is on the remote. If a teammate pushed a commit after your last fetch, it's gone from the branch.

**If you do need to rebase a shared branch**

1. Tell the team first, and make sure nobody pushes while you do it.
2. Push with `git push --force-with-lease`, which refuses to overwrite commits you haven't seen.
3. Teammates with no local work should reset to the new version:
   ```bash
   git fetch
   git reset --hard origin/<branch>
   ```
4. Teammates with local commits should rebase them onto the new branch, for example with `git pull --rebase` (which often handles this) or `git rebase --onto origin/<branch> <old-base>`.

**Often the better choice**

For a branch several people work on, merge the target branch in instead of rebasing. You get a merge commit, but nobody has to repair their local copy. Save rebasing for branches only you push to, or do it once at the end, right before merging.
