Use a soft reset:

```
git reset --soft HEAD~1
```

This removes the last commit but leaves all its changes staged. If you'd rather have them unstaged (still in your working directory), use a mixed reset, which is the default:

```
git reset HEAD~1
```

Both keep your changes. Don't use `--hard`, because that discards them.

If you've already pushed the commit, resetting rewrites history, so you'd need a force push, which is risky on shared branches. In that case `git revert HEAD` is safer, because it adds a new commit that undoes the change.
