---
marp: true
theme: default
paginate: true
---

# Git Branching

A short introduction for new developers

---

## Why branches?

- A branch is a separate line of work in the same repository
- You can build a feature without touching the main code
- Mistakes stay on your branch until you choose to share them

---

## Core commands

```bash
git branch                 # list branches
git switch -c feature/login  # create and switch to a new branch
git switch main            # go back to main
git branch -d feature/login  # delete a merged branch
```

---

## The basic workflow

1. Update main: `git switch main` then `git pull`
2. Create a branch for one task: `git switch -c fix/typo`
3. Make commits: `git add` then `git commit -m "Fix typo"`
4. Push and open a pull request: `git push -u origin fix/typo`
5. After review, merge and delete the branch

---

## Merging

```bash
git switch main
git merge fix/typo
```

- A fast-forward merge happens when main has not moved
- Otherwise Git creates a merge commit that joins both histories
- Conflicts happen when both branches change the same lines; edit the file, then commit

---

## Keeping up to date

- `git merge main` brings new main commits into your branch
- `git rebase main` replays your commits on top of main, for a straight history
- Rebase only commits you have not shared with others

---

## Common mistakes

- Working on main by accident: create a branch first, then commit
- Forgetting to pull before branching, which starts you on old code
- Deleting a branch before pushing its commits

---

## Practice

Try this on a test repository:

1. Create a branch called `practice`
2. Add a file and commit it
3. Switch to main and confirm the file is gone
4. Merge `practice` into main and delete it

Questions?
