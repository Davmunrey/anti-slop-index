Possibly, but not from Git for changes you never staged: Git never had a copy of them. Look in these places, most likely first:

1. Your editor. If the files are still open, try undo in each one before you close it. VS Code keeps a local history per file in the Timeline view of the Explorer, and JetBrains IDEs have Local History on the right-click menu of a file or folder.
2. Older staged versions. If you ran `git add` on a file and then changed it again, the earlier version may survive as a dangling object. `git fsck --lost-found` writes such objects to `.git/lost-found/other/`, where you can open them as plain files.
3. Backups and sync: Time Machine, Windows File History, or the version history in Dropbox, OneDrive or iCloud if the project folder is synced.
4. `git stash list`, in case any of the work was stashed.

Two things were not lost. Anything you had staged survived, because `git checkout .` copies the staged version over your files and leaves the staging area alone. New files that were never added to Git were not touched.

What I told you earlier was wrong. `git checkout .` discards unstaged changes in the working tree; it does not unstage anything. The command that only unstages is `git restore --staged .`.
