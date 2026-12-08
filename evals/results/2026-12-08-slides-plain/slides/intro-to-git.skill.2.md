---
marp: true
theme: default
size: 16:9
---

# Branches let you change code without risking the main line

Git branching for new developers

---

# A branch is a movable label on a commit

Commits form a history. A branch is a name that points to the latest commit on one line of work.

Creating a branch copies nothing. It adds a new label.

```
A --- B --- C   main
             \
              D --- E   feature/login
```

---

# The main branch should always work

Everyone shares `main`. If it is broken, nobody can start new work from it.

So you do not commit to `main` directly. You make changes on your own branch and bring them back when they are ready.

---

# A normal day has four moves

1. Start from an up-to-date `main`
2. Create a branch named for the task
3. Commit small steps while you work
4. Open a pull request so a teammate can review it

---

# Merging joins two lines of work

```
A --- B --- C --------- M   main
             \         /
              D --- E       feature/login
```

`M` is a merge commit. It has two parents, so the history keeps both lines.

---

# Conflicts happen when two branches change the same lines

Git cannot choose between them, so it stops and marks the file. You open the file, decide what the final text should be, remove the markers, and commit.

Conflicts are normal. Short branches that you update often produce fewer of them.

---

# Habits that keep branches easy

- Keep each branch to one task
- Pull changes from `main` into your branch regularly
- Delete the branch after it is merged
- Name branches so a teammate knows what they hold
