---
marp: true
theme: default
paginate: false
---

# A Git branch is a movable label on a commit

For new developers: how to work on a change without touching the main line

---

# A branch lets you work apart from `main`

```text
A --- B --- C        main
             \
              D --- E    feature
```

`main` stays as it is while `feature` collects your commits.

---

# Create a branch and switch to it in one step

```bash
git switch -c feature/login-form
```

Your next commit goes on `feature/login-form`, not on `main`.

---

# Commits move only the branch you are on

```text
A --- B --- C --- F        main
             \
              D --- E      feature
```

A teammate commits `F` to `main`. Your `D` and `E` are untouched.

---

# Merging brings the finished work back

| | Fast-forward | Merge commit |
|---|---|---|
| When | `main` has not moved | `main` has moved |
| Result | Label slides forward | New commit joins both lines |
| History | One straight line | Shows both lines |

---

# A conflict means two branches changed the same lines

```text
<<<<<<< HEAD
timeout = 30
=======
timeout = 60
>>>>>>> feature/login-form
```

You choose the final lines, remove the markers, then commit.

---

# Try it now

1. Create a branch named for one small change
2. Make two commits on it
3. Switch to `main` and merge your branch
