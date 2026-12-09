No, that is not safe. Rebasing rewrites the commits on the shared branch. Your teammates' local copies still point to the old commits, so when they pull, Git will usually create a merge of the two histories. That can duplicate commits, or in some cases make them lose their own work.

Safer options:

- Do not rebase a branch that others are working on. Merge instead, or ask the team before you rewrite history.
- If you must force-push, use `git push --force-with-lease`. It refuses to overwrite commits you have not seen, which protects against overwriting a teammate's new work.
- Tell your teammates before you do it. They should not just run `git pull`. Each person needs to either reset their local branch to the new remote branch, or rebase their own unpushed commits onto it.
