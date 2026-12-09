Not quite. Force-pushing after rebasing a shared branch can cause real trouble, and "just pull again" usually doesn't do what you'd expect.

**What goes wrong**

A rebase replaces the branch's commits with new copies that have different hashes. Your teammates still have the old ones.

- When a teammate runs `git pull`, git sees that their branch and the remote have diverged. Depending on their settings, the pull either stops with an error ("Need to specify how to reconcile divergent branches") or merges their old commits with your new copies. That merge puts duplicate commits in the history and often conflicts with your own changes.
- If they push that merge, the old commits are back on the shared branch.
- If someone pushed to the branch after your last fetch, a plain `git push --force` deletes their commits from the remote. Nobody may notice until much later.

**If you do it anyway**

- Use `git push --force-with-lease` instead of `--force`. It refuses to push if the remote has commits you haven't fetched. If your editor fetches in the background, add `--force-if-includes` (Git 2.30 or later) as well.
- Tell your teammates first, and have them push any pending work before you rebase.
- Afterwards, each teammate should:
  ```bash
  git fetch
  git pull --rebase                  # if they have local commits to keep
  # or
  git reset --hard origin/<branch>   # if they have no local work (this discards local changes)
  ```
  `git pull --rebase` usually recognizes and skips the old copies of your commits. They should check `git log` afterwards for duplicates.

**When it's fine**

- The branch is effectively yours, such as a pull request branch only you push to, even if others can read it.
- Everyone who works on the branch knows it's coming and agrees.

For a branch several people actively commit to, merge the base branch in (`git merge main`) instead of rebasing, or wait to rebase until the branch is no longer shared, just before it's merged.
