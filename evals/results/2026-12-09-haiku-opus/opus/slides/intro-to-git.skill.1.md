---
marp: true
theme: default
style: |
  section { justify-content: flex-start; }
  pre, code { font-size: 1em; }
---

<style scoped>
section { justify-content: center; }
</style>

# Git branching: change the code without touching main

For developers in their first weeks with Git

---

# A branch is a label on a commit, not a copy of the code

```text
A ── B ── C
          ↑
  main, fix-timeout
```

Creating a branch adds one label. Git copies no files, so a branch costs nothing to make or delete.

---

<style scoped>
pre { font-size: 1.4em; }
</style>

# One command creates a branch and moves you onto it

```bash
git switch -c fix-timeout
```

`-c` creates the branch, and `switch` moves you onto it. Older guides write `git checkout -b fix-timeout`, which does the same.

Name the branch after the change, so teammates can tell what it holds.

---

# New commits move only the branch you are on

```text
A ── B ── C              ← main
           \
            D ── E       ← fix-timeout (HEAD)
```

HEAD marks where you are. `git switch main` puts your files back as they were at C, and D and E wait on the branch.

Commit before you switch: uncommitted edits travel with you.

---

# Catch up with main often, so others' changes arrive in small pieces

1. `git fetch origin` downloads your teammates' new commits.
2. `git merge origin/main` adds them to your branch.
3. Run the tests on your branch before you share it.

Some teams use `git rebase` for this step. Follow your team's rule.

---

# A conflict means both branches changed the same lines; you pick the result

```text
<<<<<<< HEAD
timeout_seconds = 30
=======
timeout_seconds = 60
>>>>>>> origin/main
```

The top half is your branch, the bottom half is main. Keep the version you want, delete the three marker lines, then `git add` the file and `git commit`.

---

# Every change follows the same five steps, from new branch to deleted branch

| Step | Commands |
|---|---|
| Start | `git switch -c fix-timeout` |
| Save work | `git add`, then `git commit` |
| Catch up | `git fetch origin`, then `git merge origin/main` |
| Share | `git push -u origin fix-timeout`, then open a pull request for review |
| Clean up | After the merge: `git switch main`, `git pull`, `git branch -d fix-timeout` |
