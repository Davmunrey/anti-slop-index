No, that is not safe. Rebasing a shared branch and force-pushing rewrites its history. Your teammates' local copies still point to the old commits, so when they pull, Git will see a diverged branch and may merge the old and new commits together, duplicating work or causing conflicts. Their unpushed commits can also be lost.

Safer options:

- Use `git push --force-with-lease`, which refuses to overwrite commits you have not seen.
- Tell your team before you force-push, and have them push or merge their work first.
- If the branch is shared, merge the base branch into it instead of rebasing.
- Keep rebasing for branches that only you use.
