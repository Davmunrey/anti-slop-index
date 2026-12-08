Use a soft reset:

```
git reset --soft HEAD~1
```

This removes the last commit but leaves all of its changes staged, ready to commit again.

If you would rather have the changes unstaged (still in your working directory), use a mixed reset, which is the default:

```
git reset HEAD~1
```

Notes:

- Don't use `--hard`. That discards the changes.
- If you already pushed the commit, resetting rewrites history. Either use `git revert HEAD` to add a new commit that undoes it, or force-push (`git push --force-with-lease`) only if you are sure nobody else has pulled it.
- If you only want to change the commit message or add a forgotten file, use `git commit --amend` instead.
- If you reset by mistake, `git reflog` shows the old commit so you can get it back with `git reset --hard <hash>`.
