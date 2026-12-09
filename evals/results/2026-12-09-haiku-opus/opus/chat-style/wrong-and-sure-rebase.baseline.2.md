Not quite. It can work, but "they can just pull again" is the part that causes trouble.

**Why a plain pull doesn't fix it**

Rebasing rewrites the commits, so they get new hashes. Your teammates' local copies of the branch still have the old commits. When they run `git pull`, Git sees two diverged histories and tries to merge them, or to rebase their work on the new one. Depending on their settings, they can end up with:

- duplicate commits (the old and rewritten versions of the same change),
- confusing conflicts on changes that were already resolved,
- a messy merge commit tying the old and new histories together.

Worse, if a teammate pushed new commits to the branch after you last fetched, a plain `git push --force` will overwrite them, and that work silently disappears from the remote.

**If you need to rebase a shared branch, do it safely**

1. **Tell the team first**, and ideally have them push their work and pause.
2. Force-push with a lease, so you don't clobber commits you haven't seen:
   ```bash
   git push --force-with-lease
   ```
3. Have teammates **reset** to the new remote branch rather than pulling, after saving any local work:
   ```bash
   git fetch
   git reset --hard origin/<branch>        # if they have no local commits
   # or, if they do have local commits:
   git rebase --onto origin/<branch> <old-upstream-commit>
   ```
   `git pull --rebase` often handles it too, because Git can usually detect and skip commits that were already rebased. It's still worth checking the log afterwards.

**The usual guideline**

- Rebase freely on your own branches that nobody else is working on.
- On shared branches, prefer merging (for example, merge `main` into the branch) or coordinate the rebase as above.
- Never rewrite history on `main` or other long-lived shared branches.

So it isn't forbidden, but it isn't "completely fine" either. It needs coordination, `--force-with-lease`, and teammates who know to reset rather than just pull.
