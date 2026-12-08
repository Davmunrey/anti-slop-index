Git cannot restore edits that were never staged or committed, but check these in order. I was wrong: `git checkout .` does not unstage anything. It overwrites your working files with the staged version, which discards every unstaged change.

1. If you ran `git add` on any of the files before the checkout, those changes may still exist in git's object store. Run `git fsck --lost-found`. It lists dangling blobs, and it writes them to `.git/lost-found/other`, where you can open them and look for your content.
2. If you ran `git stash` at some point, check `git stash list`.
3. Look outside git: your editor's local history (VS Code has Timeline, JetBrains has Local History), your editor's undo buffer if the file is still open, and Time Machine or other backups.

Do not run `git gc` or `git prune` until you have checked step 1, because they can delete the objects you are trying to recover.
