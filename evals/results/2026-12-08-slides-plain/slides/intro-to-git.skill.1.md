---
marp: true
paginate: false
---

# Branches let you change code without breaking the main line

Git branching for new developers

---

# A branch is a movable label on a commit

Git stores history as commits. A branch is only a name that points at one of them.

Creating a branch copies nothing. It is cheap, so use many.

---

# Start every piece of work on its own branch

```
git switch -c fix-login-bug
```

Your commits now move `fix-login-bug` forward. `main` stays where it was.

---

# Commits on a branch leave main untouched

```
main        A --- B --- C
                         \
fix-login-bug             D --- E
```

Anyone who uses `main` still gets the code at C.

---

# Merging brings the work back into main

```
git switch main
git merge fix-login-bug
```

If `main` has not moved, Git just slides the label forward. If it has, Git creates a merge commit that joins both lines.

---

# A conflict means two branches changed the same lines

Git stops and marks the file. You pick the final text, save, then run:

```
git add the-file
git commit
```

Read both sides before you choose. The marked file is not an error, it is a question for you.

---

# Delete a branch once it is merged

```
git branch -d fix-login-bug
```

The commits stay in history. Only the label goes away.

Next: branch, commit and merge a small change in a practice repository.
