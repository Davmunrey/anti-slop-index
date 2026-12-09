Run `git reset --soft HEAD~1`. This moves the branch back one commit and keeps all the changes staged. Use `git reset HEAD~1` instead if you want the changes unstaged.

If you already pushed the commit, this reset means a force-push, which rewrites history your team may share. Ask your team before you do that.