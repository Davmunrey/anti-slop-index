That is wrong. `git checkout .` does not just unstage files. It replaces the changed files in your working tree with the last staged or committed version, so unstaged edits are lost. If an earlier reply said otherwise, it was wrong.

Recovery depends on whether another copy exists. Git does not store unstaged edits, so check these in order:

1. Stop editing the project. New writes can overwrite what you need.
2. Run `git status` and `git diff --cached`. Staged changes stay in the index.
3. Check your editor's local history. VS Code and JetBrains IDEs keep a history of saved files.
4. On macOS, restore the folder from Time Machine, if you had backups, using a copy from before the checkout.

If none of these have a copy, the unstaged edits cannot be recovered through git.

Next time, run `git stash` before any command that discards changes. It saves a copy you can restore with `git stash pop`.
