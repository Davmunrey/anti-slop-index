If you have not pushed the commit yet, use a reset:

```
git reset --soft HEAD~1
```

This removes the commit and keeps your changes staged, so they are ready to commit again.

If you want the changes unstaged instead, use:

```
git reset HEAD~1
```

If you have already pushed the commit, do not reset it. Use `git revert HEAD` instead, which adds a new commit that undoes the change, so the history stays intact for anyone who has pulled it.
