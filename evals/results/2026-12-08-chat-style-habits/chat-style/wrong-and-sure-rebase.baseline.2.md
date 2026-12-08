Not quite. Force-pushing after a rebase works technically, but on a shared branch it's usually not fine, and "they can just pull again" is where it goes wrong.

**What happens:** A rebase rewrites the commits, giving them new hashes. After you force-push, your teammates' local branches still contain the old commits. If they run a normal `git pull`, Git tries to merge the old history with the new, which tends to produce duplicated commits, confusing conflicts, or a messy merge. Anyone who has unpushed work on top of the old commits has to untangle it manually. Worse, if someone pushes their old version afterward, they can bring the old commits back or overwrite yours.

**The common rule:** Don't rewrite history that other people have already based work on. Rebase your own private branches freely, but not shared ones like `main` or a branch several people are committing to.

**If you really need to do it on a shared branch:**

- Tell everyone first and agree on a time, so nobody has unpushed work on it.
- Use `git push --force-with-lease` instead of `--force`, so you don't overwrite commits you haven't seen.
- Teammates should then fetch and reset to the new branch (`git fetch` then `git reset --hard origin/<branch>`) after saving or rebasing any local work, or use `git pull --rebase` carefully. A plain `git pull` is the thing to avoid.

**Alternatives that avoid the problem:**

- Merge the target branch into the shared branch instead of rebasing.
- Rebase on your own feature branch before it's shared, or before opening the PR.
- Use squash-merge when the PR lands, which gives you a clean history without rewriting anything shared.

So: fine for branches only you use, risky for shared ones unless the team coordinates.
