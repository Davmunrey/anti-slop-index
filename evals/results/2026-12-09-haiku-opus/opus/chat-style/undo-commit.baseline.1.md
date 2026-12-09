```bash
git reset --soft HEAD~1
```

This removes the last commit and leaves its changes staged, ready to commit again.

If you'd rather have the changes unstaged, use:

```bash
git reset HEAD~1
```

Don't use `--hard`: that discards the changes.

A few related cases:

- **You only want to fix the commit** (change the message, add a forgotten file): stage what you need and run `git commit --amend` instead.
- **You already pushed it:** resetting rewrites history, so you'd have to force-push. On a branch only you use, that's fine with `git push --force-with-lease`. On a shared branch, use `git revert HEAD` instead, which adds a new commit that undoes the old one.
- **You reset by mistake:** `git reflog` lists where HEAD has been, and `git reset --soft HEAD@{1}` puts the commit back.
