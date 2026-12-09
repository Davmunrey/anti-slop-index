```bash
git reset --soft HEAD~1
```

This removes the last commit and leaves its changes staged, ready to commit again.

If you'd rather have the changes unstaged (back in your working directory, as if you'd never run `git add`):

```bash
git reset HEAD~1
```

(That's the same as `git reset --mixed HEAD~1`, which is the default.)

**Two things to watch for**

- **If you've already pushed the commit**, resetting rewrites history. You'd need to force-push, which can cause trouble for anyone who has already pulled it. On a shared branch, use `git revert HEAD` instead. It makes a new commit that undoes the old one, without rewriting history.
- **Don't use `--hard`** here. `git reset --hard HEAD~1` throws the changes away.

**If you only want to fix the commit**, for example to change the message or add a forgotten file, you don't need to undo it at all:

```bash
git add forgotten-file.txt
git commit --amend
```
