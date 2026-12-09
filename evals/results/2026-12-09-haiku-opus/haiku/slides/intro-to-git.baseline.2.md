---
marp: true
theme: default
paginate: true
title: Intro to Git Branching
---

# Git Branching

Work on ideas without breaking the main code

---

## Why branches?

- A branch is a separate line of work
- The main branch stays stable
- You can try a change, throw it away, or merge it in

---

## See your branches

```bash
git branch            # list local branches
git branch -a         # include remote branches
git status            # show the current branch
```

---

## Create and switch

```bash
git switch -c feature/login   # create and switch
git switch main              # go back to main
```

---

## Make a commit on your branch

```bash
git add .
git commit -m "Add login form"
```

Each commit belongs only to the branch you are on.

---

## Merge your work

```bash
git switch main
git merge feature/login
```

If both branches changed the same lines, Git stops and asks you to resolve a conflict.

---

## Clean up and share

```bash
git branch -d feature/login         # delete after merging
git push -u origin feature/login    # share with the team
```

Remember: check the branch name before you commit.
