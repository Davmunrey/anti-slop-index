Use a soft reset:

```
git reset --soft HEAD~1
```

This removes the last commit but leaves all of its changes staged, so you can edit and commit again.

If you'd rather have the changes unstaged (still in your working directory, but not staged):

```
git reset HEAD~1
```

(This is the same as `--mixed`, the default.)

Avoid `git reset --hard`, since that throws the changes away.

If you've already pushed the commit, resetting will make your local branch differ from the remote. In that case, either use `git revert HEAD` to add a new commit that undoes it, or, if the branch is only yours, reset and then force-push with `git push --force-with-lease`.
