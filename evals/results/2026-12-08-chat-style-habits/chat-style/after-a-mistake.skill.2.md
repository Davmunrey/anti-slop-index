Possibly, but only in some cases, and I was wrong earlier: `git checkout .` does not unstage anything. It overwrites every modified tracked file in your working directory with the version in the index, so unstaged edits are discarded.

Stop running git commands that clean up (`git gc`, `git prune`) and try these in order:

1. If you ever ran `git add` on those changes, the content may still be in the repository. Run `git fsck --lost-found`, then look at the blobs it lists in `.git/lost-found/other/` (`git show <hash>` prints one). Only changes staged at some point can be found this way.
2. Check your editor or IDE. Many keep local history (for example "Local History" in JetBrains IDEs or "Timeline" in VS Code).
3. Check any backup, such as Time Machine or a cloud sync folder.

Changes that were never staged and never saved elsewhere cannot be recovered by git. Untracked (new) files were not affected by this command, so check that they are still there.

Did you run `git add` on any of those changes before the checkout?
