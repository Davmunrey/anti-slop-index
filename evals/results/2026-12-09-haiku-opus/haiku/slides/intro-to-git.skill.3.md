---
marp: true
paginate: true
---

# Branches let you try changes before they reach main

Git branching for new developers

---

# A branch is a movable pointer to one commit

Creating a branch adds a name that points to the current commit. It copies no files.

---

# Create a branch and switch to it in one step

```bash
git switch -c add-login
```

---

# Commits on the branch leave main unchanged

```bash
git add login.html
git commit -m "Add login form"
```

Main still points to its old commit until you merge.

---

# Merging brings the branch commits into main

```bash
git switch main
git merge add-login
```

---

# A conflict means both branches changed the same lines

Git stops the merge and marks the lines. Edit the text to the right result, then commit.

```text
<<<<<<< HEAD
color: navy;
=======
color: teal;
>>>>>>> add-login
```

---

# Delete a branch once its work is merged

```bash
git branch -d add-login
```

Use `git branch -D` only to discard work that is not merged.
