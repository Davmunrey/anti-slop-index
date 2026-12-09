```
git reset --soft HEAD~1
```

This removes the last commit and leaves its changes staged. To keep the changes but unstaged, use `git reset HEAD~1` instead.

If you already pushed the commit to a branch other people use, resetting rewrites shared history and you would have to force-push. In that case `git revert HEAD` is safer, but it adds a new commit that undoes the changes instead of keeping them in your working tree.
