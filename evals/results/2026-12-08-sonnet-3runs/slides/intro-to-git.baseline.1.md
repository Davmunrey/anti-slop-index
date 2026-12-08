---
marp: true
theme: default
paginate: true
---

# Git Branching
## A practical introduction for new developers

---

# Why Branches?

- Work on a feature without breaking the main code
- Several people can work at the same time
- Easy to review, test, and discard changes
- A branch is just a lightweight pointer to a commit

---

# Seeing Your Branches

```bash
git branch          # list local branches
git status          # show the current branch
git log --oneline --graph --all
```

The default branch is usually called `main`.

---

# Creating and Switching

```bash
git branch feature/login      # create
git switch feature/login      # move to it

# or do both at once
git switch -c feature/login
```

Commits now go onto `feature/login`, not `main`.

---

# Merging

```bash
git switch main
git merge feature/login
```

- **Fast-forward:** main simply moves ahead
- **Merge commit:** used when both branches have new work

---

# Handling Conflicts

When two branches change the same lines, Git stops and asks you to decide.

1. Open the files marked as conflicted
2. Choose what to keep and remove the markers
3. `git add` the files
4. `git commit` to finish the merge

---

# Good Habits

- Keep branches small and short-lived
- Use clear names such as `fix/null-check`
- Pull from `main` often to stay current
- Delete merged branches: `git branch -d feature/login`
- Open a pull request before merging

**Next step:** create a branch and make your first change.
