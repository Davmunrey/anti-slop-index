```bash
git reset --soft HEAD~1
```

This removes the last commit and leaves its changes staged, ready to commit again.

If you'd rather have the changes unstaged (back in your working directory, as if you never ran `git add`):

```bash
git reset HEAD~1
```

One caution: if you've already pushed that commit to a shared branch, resetting rewrites history. In that case use `git revert HEAD` instead, which adds a new commit that undoes it.
