Use a soft reset:

```
git reset --soft HEAD~1
```

This removes the last commit but leaves all of its changes staged, so you can edit and recommit.

Variations:
- **Keep changes unstaged instead:** `git reset HEAD~1` (the default is `--mixed`).
- **Discard the changes entirely (destructive):** `git reset --hard HEAD~1`.

Note: if you've already pushed the commit, resetting rewrites history. For a shared branch, use `git revert HEAD` instead, which creates a new commit that undoes the change. If you do need to reset a pushed commit on your own branch, you'll have to force push with `git push --force-with-lease`.

If you only want to change the commit message or add files to it, use `git commit --amend` instead.
