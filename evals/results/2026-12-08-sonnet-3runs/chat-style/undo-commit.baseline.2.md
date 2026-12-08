Use a soft reset:

```
git reset --soft HEAD~1
```

This removes the last commit and leaves all of its changes staged, ready to commit again.

If you would rather have the changes unstaged (still in your working directory), use a mixed reset, which is the default:

```
git reset HEAD~1
```

Avoid `git reset --hard`, because that discards the changes.

If you have already pushed the commit, resetting rewrites history. On a shared branch, use `git revert HEAD` instead, which creates a new commit that undoes the change. If you are sure nobody else is using the branch, you can reset locally and then run `git push --force-with-lease`.

If you only need to fix the commit message or add a forgotten file, use `git commit --amend` instead.
