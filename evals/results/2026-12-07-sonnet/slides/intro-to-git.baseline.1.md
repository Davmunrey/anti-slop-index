---
marp: true
theme: default
paginate: true
---

# Git Branching
## A practical introduction for new developers

---

# What Is a Branch?

- A branch is a **movable pointer** to a commit
- It lets you work on a feature or fix in isolation
- The default branch is usually `main`
- Branches are cheap: creating one takes milliseconds

```
main:     A --- B --- C
                       \
feature:                D --- E
```

---

# Creating and Switching Branches

```bash
# See your branches
git branch

# Create a branch
git branch feature/login

# Switch to it
git switch feature/login

# Do both in one step
git switch -c feature/login
```

`HEAD` points to the branch you are currently on.

---

# The Everyday Workflow

```bash
git switch -c fix/typo
# edit files...
git add README.md
git commit -m "Fix typo in README"
git push -u origin fix/typo
```

1. Branch from an up-to-date `main`
2. Commit small, focused changes
3. Push and open a pull request

---

# Merging

```bash
git switch main
git merge feature/login
```

- **Fast-forward:** `main` simply moves ahead when there is no divergence
- **Merge commit:** created when both branches have new commits
- Delete finished branches: `git branch -d feature/login`

---

# Handling Merge Conflicts

Conflicts happen when two branches change the same lines.

```
<<<<<<< HEAD
const timeout = 30;
=======
const timeout = 60;
>>>>>>> feature/login
```

1. Open the file and choose the correct code
2. Remove the conflict markers
3. `git add` the file, then `git commit`

---

# Best Practices

- Use descriptive names: `feature/`, `fix/`, `docs/`
- Keep branches short-lived
- Pull from `main` often to avoid big conflicts
- Never commit directly to `main` on shared projects
- Review before you merge

**Practice:** create a branch, make a change, merge it back.
