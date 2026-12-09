---
marp: true
paginate: true
---

# A branch lets you change code without touching the main line

Introduction to Git branching for new developers

---

# A branch is a movable pointer to a commit

Each branch name points to one commit. When you commit on a branch, the pointer moves forward. Other branches stay where they were.

---

# Create a branch and switch to it in one step

```bash
git switch -c feature/login
```

Your working files now belong to `feature/login`. Switch back with `git switch main`.

---

# Commits on your branch leave main unchanged

```bash
git add login.js
git commit -m "Add login form"
```

Main still points to its old commit until you merge.

---

# Merging brings the branch's commits into main

```bash
git switch main
git merge feature/login
```

Git adds the branch's commits to main. The branch name can then be retired.

---

# When two branches change the same lines, Git asks you to choose

Git marks the clash in the file:

```text
<<<<<<< HEAD
const title = "Sign in";
=======
const title = "Log in";
>>>>>>> feature/login
```

Edit the file to keep the right text, remove the markers, then commit.

---

# Delete a branch once its work is merged

```bash
git branch -d feature/login
```

Git refuses the delete if the commits are not yet in another branch. That check protects your work.
