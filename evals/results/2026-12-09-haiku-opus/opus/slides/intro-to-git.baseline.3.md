---
marp: true
theme: default
paginate: true
---

# Git Branching for New Developers

Working on features without breaking `main`

---

## What is a branch?

- A branch is a **movable pointer to a commit**
- `main` is just a branch, usually the one that gets deployed
- Creating a branch is cheap: Git writes one small file, it does not copy your code
- `HEAD` points to the branch you are on right now

```
A---B---C  main
         \
          D---E  feature/login   <- HEAD
```

---

## Creating and switching branches

```bash
# See your branches (* marks the current one)
git branch

# Create a branch and switch to it
git switch -c feature/login

# Switch back to main
git switch main
```

Older tutorials use `git checkout -b feature/login`. It does the same thing.

**Tip:** commit or stash your changes before switching branches.

---

## A typical feature workflow

1. Update main: `git switch main` then `git pull`
2. Create your branch: `git switch -c feature/search-bar`
3. Make changes and commit often:
   ```bash
   git add .
   git commit -m "Add search input to header"
   ```
4. Push the branch: `git push -u origin feature/search-bar`
5. Open a pull request and ask for a review

---

## Merging branches

Merging brings the commits from one branch into another.

```bash
git switch main
git merge feature/search-bar
```

- **Fast-forward:** if `main` has not moved, Git just moves the pointer
- **Merge commit:** if both branches have new commits, Git creates a commit that joins them

```
A---B---C-------M  main
         \     /
          D---E    feature/search-bar
```

---

## Handling merge conflicts

A conflict happens when two branches change the same lines.

```
<<<<<<< HEAD
const limit = 10;
=======
const limit = 25;
>>>>>>> feature/search-bar
```

1. Open the file and pick the right code
2. Delete the `<<<<<<<`, `=======` and `>>>>>>>` markers
3. `git add` the file
4. `git commit` to finish the merge

Not sure? `git merge --abort` takes you back to before the merge.

---

## Good habits

- **Keep branches short-lived:** merge within days, not weeks
- **One branch per task**, with a clear name like `fix/login-timeout`
- **Pull `main` often** to stay close to everyone else's work
- **Never commit directly to `main`** on a shared project
- **Delete merged branches:** `git branch -d feature/search-bar`

### Practice: create a branch, make a commit, open a pull request.
