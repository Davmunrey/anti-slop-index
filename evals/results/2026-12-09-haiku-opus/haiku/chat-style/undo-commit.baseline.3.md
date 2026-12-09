Run:

```
git reset --soft HEAD~1
```

This moves the branch back one commit and keeps all of your changes staged, ready to commit again.

If you want the changes unstaged instead, use `git reset HEAD~1` (the default is `--mixed`). Your files stay as they are, but nothing is staged.

Do not use `--hard` if you want to keep the changes, because it deletes them from the working tree.

If you have already pushed the commit, you will need to force-push to remove it from the remote. Only do that if no one else has based work on it.
