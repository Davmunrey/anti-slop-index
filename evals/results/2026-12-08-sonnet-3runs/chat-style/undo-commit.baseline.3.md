Use a soft reset:

```
git reset --soft HEAD~1
```

This removes the last commit but leaves all its changes staged. If you would rather have them unstaged (still in your working directory), use a mixed reset, which is the default:

```
git reset HEAD~1
```

Notes:
- `--hard` would discard the changes, so avoid it here.
- If you already pushed the commit, resetting rewrites history. On a shared branch, use `git revert HEAD` instead, which adds a new commit that undoes the old one.
- If you only want to change the commit message or add forgotten files, use `git commit --amend`.
- If you reset by mistake, `git reflog` shows the old commit so you can get it back with `git reset --hard <hash>`.
