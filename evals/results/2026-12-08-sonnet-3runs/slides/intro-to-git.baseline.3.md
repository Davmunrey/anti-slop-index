---
marp: true
theme: default
paginate: true
---

# Git Branching for New Developers

Work on features safely, without breaking the main code

---

# What is a branch?

- A branch is a movable pointer to a commit
- It lets you work on a change in isolation
- Creating one is cheap and instant
- The default branch is usually called `main`

---

# Create and switch branches

```bash
git branch feature/login
git switch feature/login

# or do both at once
git switch -c feature/login
```

Check where you are with `git branch`.

---

# Commit on your branch

```bash
git add .
git commit -m "Add login form"
```

- Commits land only on your current branch
- `main` stays untouched
- Switch back any time with `git switch main`

---

# Merge your work

```bash
git switch main
git merge feature/login
```

- Fast-forward: `main` simply moves ahead
- Merge commit: joins two diverged histories
- Delete the branch after: `git branch -d feature/login`

---

# Resolving conflicts

A conflict happens when two branches change the same lines.

1. Git marks the file with `<<<<<<<`, `=======`, `>>>>>>>`
2. Edit the file to keep the right result
3. `git add` the file
4. `git commit` to finish the merge

---

# Good habits

- Use short-lived branches with clear names
- Pull from `main` often to avoid big conflicts
- Keep each branch focused on one change
- Open a pull request for review before merging
