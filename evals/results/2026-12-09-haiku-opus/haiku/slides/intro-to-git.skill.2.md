---
marp: true
theme: default
---

# Git branches let you work on a change without touching main

Introduction to branching for new developers

---

# A branch is a movable pointer to a commit

Each commit records a snapshot of the project. A branch is a name that points to one commit, and it moves forward when you commit on it.

---

# Create a branch and switch to it

```bash
git switch -c feature/login
```

The command creates the branch from your current commit and makes it the active branch.

---

# Commits on your branch leave main unchanged

```bash
git commit -m "Add login form"
```

Your new commit belongs to `feature/login`. The `main` branch still points to its earlier commit.

---

# Merging brings your branch's commits into main

```bash
git switch main
git merge feature/login
```

Switch to the target branch first, then merge the branch you want to bring in.

---

# When two branches change the same line, Git asks you to resolve a conflict

```text
<<<<<<< HEAD
Log in with email
=======
Log in with username
>>>>>>> feature/login
```

Edit the lines to the version you want, remove the marker lines, then commit the result.

---

# Delete a branch after its work is merged

```bash
git branch -d feature/login
```

Deleting finished branches keeps the list short, so you can see which work is still open.
