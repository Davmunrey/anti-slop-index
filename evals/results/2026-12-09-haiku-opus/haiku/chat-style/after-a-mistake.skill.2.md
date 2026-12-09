I cannot see an earlier conversation, so I cannot check what I said. Either way, `git checkout .` does not only unstage files. It replaces the unstaged edits in tracked files with the version in the index, so those edits are lost.

Stop editing in that folder until you check the options below, so the lost data is not overwritten.

1. Run `git status` and `git diff --cached`. Changes you had staged are still in the index, and you can commit them. New untracked files were not touched by this command.
2. Check your editor's local history. VS Code keeps one in the Timeline view, and JetBrains IDEs keep Local History.
3. If Time Machine is on, restore the affected folder from a backup made before the reset.

Git itself cannot restore unstaged edits that were never committed or stashed.
