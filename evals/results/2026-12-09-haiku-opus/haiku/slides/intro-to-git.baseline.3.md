---
marp: true
theme: default
paginate: true
---

# Git Branching for New Developers

A short guide to working on separate lines of work

---

## Why branches exist

- A branch is a movable pointer to a commit
- It lets you work on a feature without touching the main line
- Creating one costs almost nothing, so use them freely

---

## See your branches

```bash
git branch          # list local branches
git branch -a       # include remote branches
git status          # show the current branch
```

---

## Create and switch

```bash
git switch -c feature/login-form   # create and move to the branch
git switch main                    # go back to main
```

Older guides use `git checkout -b`. Both work.

---

## Save your work

```bash
git add login.js
git commit -m "Add login form validation"
```

Each commit adds to the branch you are on.

---

## Combine work with merge

```bash
git switch main
git merge feature/login-form
```

- Git joins the two lines of history
- If both branches edited the same lines, Git stops and asks you to resolve a conflict

---

## Share and clean up

```bash
git push -u origin feature/login-form   # publish the branch
git branch -d feature/login-form        # delete it after merging
```

Pull or merge `main` into your branch often to keep conflicts small.
