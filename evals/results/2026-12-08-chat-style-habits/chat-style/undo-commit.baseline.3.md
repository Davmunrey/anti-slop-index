```
git reset --soft HEAD~1
```

This removes the last commit and leaves its changes staged. If you'd rather have them unstaged (still in your working directory), use:

```
git reset HEAD~1
```

Don't use `--hard`, since that discards the changes.

If you've already pushed the commit, resetting rewrites history, so you'd need a force push, which is a problem on a shared branch. In that case use `git revert HEAD` instead, which adds a new commit that undoes the old one.
