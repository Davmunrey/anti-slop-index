Run this to undo the last commit and keep your changes staged:

```
git reset --soft HEAD~1
```

If you want the changes in your working tree but not staged, use `git reset HEAD~1` instead. Your files are not touched in either case. This only works cleanly if you have not pushed the commit. If you have pushed it, talk to your team before rewriting history.
