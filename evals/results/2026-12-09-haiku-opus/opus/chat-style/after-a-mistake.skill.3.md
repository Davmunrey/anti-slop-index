Possibly, but not from Git for edits that were never staged or committed. Check your editor's history first, before you close any open files.

The earlier advice was wrong: `git checkout .` overwrites unstaged changes in tracked files with the staged version, or with the last commit if nothing was staged. It does not unstage anything.

Where your changes may still be:

1. Staged changes survived. `git diff --cached` shows them.
2. New untracked files were not touched. `git status` lists them.
3. Your editor:
   - VS Code keeps a local history of saved files. Open a file and look at the Timeline view in the Explorer sidebar, or run "Local History: Find Entry to Restore" from the Command Palette. Undo in a file that is still open may also work.
   - JetBrains IDEs: right-click the file or folder, then Local History > Show History.
4. Backups: Time Machine on macOS, File History on Windows, or the version history of a synced folder such as Dropbox or OneDrive.
5. A long shot in Git: a version of a file that you staged with `git add` and later replaced by staging again stays in the repository as a dangling object. `git fsck --lost-found` copies those objects into `.git/lost-found/other/`. Open the files there to look for your code.
