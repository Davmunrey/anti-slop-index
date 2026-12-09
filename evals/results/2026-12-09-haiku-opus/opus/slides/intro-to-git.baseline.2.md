---
marp: true
theme: default
paginate: true
---

# Git Branching for New Developers

Work on features safely without breaking `main`

---

# What is a branch?

- A branch is a movable pointer to a commit
- `main` is just the default branch; Git treats it like any other
- Branches are cheap: Git stores each one as a small file holding a commit hash
- `HEAD` tells Git which branch you are on

```
A---B---C          main
         \
          D---E    feature/login
```

---

# Creating and switching branches

```bash
# List your branches
git branch

# Create a branch and switch to it
git switch -c feature/login

# Go back to main
git switch main
```

Older guides use `git checkout -b feature/login`. It does the same thing.

---

# Working on a branch

```bash
git switch feature/login
# edit files...
git add login.js
git commit -m "Add login form"
git push -u origin feature/login
```

- New commits go only to the branch you are on
- `main` stays untouched until you merge
- `-u` sets the upstream, so next time `git push` is enough

---

# Merging

```bash
git switch main
git pull
git merge feature/login
```

- **Fast-forward**: `main` has not moved, so Git just moves the pointer forward
- **Merge commit**: both branches have new commits, so Git makes a commit with two parents
- On most teams you merge through a pull request rather than on your machine

---

# Merge conflicts

If two branches change the same lines, Git stops and asks you to decide:

```
<<<<<<< HEAD
const timeout = 30;
=======
const timeout = 60;
>>>>>>> feature/login
```

1. Edit the file so it holds the version you want
2. Delete the conflict markers
3. Run `git add` on the file, then `git commit`

---

# Good habits

- One branch per feature or fix
- Use clear names: `feature/search`, `fix/empty-email`
- Pull `main` often and keep branches short-lived
- Delete branches after merging: `git branch -d feature/login`
- Never force-push to a branch other people use
