---
marp: true
theme: default
paginate: true
---

# Git branching
### A first guide for new developers

---

## What is a branch?

- A branch is a movable pointer to a commit
- It lets you work on a change without touching `main`
- Creating a branch is cheap: Git does not copy your files
- `HEAD` points to the branch you are on now

```
main:      A---B---C
                    \
feature:             D---E   <- HEAD
```

---

## Creating and switching branches

```bash
# list branches
git branch

# create a branch and switch to it
git switch -c feature/login-form

# switch back to main
git switch main
```

Older guides use `git checkout -b`. It does the same thing.

---

## Working on a branch

```bash
git switch feature/login-form

# edit files, then:
git add src/login.js
git commit -m "Add login form validation"

# share the branch with the team
git push -u origin feature/login-form
```

Commit small, focused changes with clear messages.

---

## Merging a branch

```bash
git switch main
git pull
git merge feature/login-form
```

- **Fast-forward:** `main` had no new commits, so Git moves the pointer forward
- **Merge commit:** both branches changed, so Git creates a commit with two parents
- On most teams, you merge through a pull request instead of on your machine

---

## Handling merge conflicts

A conflict happens when two branches change the same lines.

```
<<<<<<< HEAD
const timeout = 30;
=======
const timeout = 60;
>>>>>>> feature/login-form
```

1. Open the file and choose the right code
2. Delete the conflict markers
3. `git add` the file, then `git commit`

---

## Good habits

- Branch from an up-to-date `main`: run `git pull` first
- Use clear names: `feature/...`, `fix/...`, `docs/...`
- Keep branches short-lived; merge within days, not weeks
- Pull `main` into your branch often to avoid large conflicts
- Delete branches after merging: `git branch -d feature/login-form`
