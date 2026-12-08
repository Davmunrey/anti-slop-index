---
marp: true
theme: default
paginate: true
---

# Git Branching for New Developers

Work on features without breaking the main code

---

## What is a branch?

- A branch is a movable pointer to a commit.
- It lets you work on a change in isolation.
- Creating one is fast and costs almost nothing.
- The default branch is usually called `main`.

---

## Why use branches?

- Keep unfinished work out of `main`
- Work on several tasks at the same time
- Review changes before they are merged
- Throw away an experiment without any harm

---

## Create and switch

```bash
git branch                    # list branches
git switch -c feature/login   # create and switch
git switch main               # go back to main
```

Older guides use `git checkout`. It still works, but `git switch` is clearer.

---

## Commit on your branch

```bash
git add .
git commit -m "Add login form"
git push -u origin feature/login
```

Commits go only to the branch you are on. `main` stays unchanged.

---

## Merge back

```bash
git switch main
git pull
git merge feature/login
```

- Most teams merge through a pull request so others can review.
- A merge keeps the full history of the branch.
- Delete the branch once it is merged: `git branch -d feature/login`

---

## Handle conflicts

A conflict happens when two branches change the same lines.

1. Git stops and marks the files with `<<<<<<<` and `>>>>>>>`.
2. Open each file and choose the right code.
3. Remove the markers, then run `git add` on the file.
4. Run `git commit` to finish the merge.

---

## Good habits

- Keep branches short-lived, a few days at most
- Use clear names such as `fix/cart-total`
- Pull from `main` often to avoid big conflicts
- Make small commits with clear messages
