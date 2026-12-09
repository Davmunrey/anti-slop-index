I cannot see that earlier conversation, but I need to correct the claim. `git checkout .` does not only unstage files. It discards the uncommitted changes in your tracked files by restoring them to the last commit. That is why your changes are gone.

Recovery depends on what you had and whether Git ever saw it:

1. Check your editor first. VS Code (Local History), JetBrains IDEs and some other editors keep a copy of files as you save them. Look for the file in the editor's history.
2. Check macOS Time Machine, if it is enabled, for a copy of the project folder from before you ran the command.
3. If you had run `git add` on any of the files, Git may still have those contents. Run `git fsck --lost-found` and look in `.git/lost-found/other` for blobs. This only works for files that were staged.
4. Stop editing or running tools that write to the project folder while you try. This reduces the chance of overwriting anything that might still be recoverable, and file recovery tools can help if the files were deleted from disk.

Going forward, commit or stash your work before running commands that discard changes, and use `git stash` or `git switch` instead of `git checkout .`.
