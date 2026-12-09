I cannot see that earlier message, so I cannot check what it said. Whatever it said, `git checkout .` does not only unstage files. It overwrites unsaved edits in tracked files with the last staged or committed version. Changes you staged with `git add` are still in the index.

I cannot tell from here whether your changes can be recovered. Check these, in order:

1. Run `git status` and `git diff --cached`. If your changes appear there, they were staged, and you can commit or copy them from there.
2. Check your editor's local history. VS Code keeps one for saved files, in its Timeline view.
3. If you use Time Machine on macOS, restore the folder from a backup made before the checkout.
4. Run `git fsck --lost-found`. It lists unreachable objects, which can include content you staged earlier and then changed.

If none of these show your changes, git cannot recover unstaged edits. Stop editing in that folder until you have checked, so the old data is not overwritten.