---
marp: true
theme: default
paginate: false
style: |
  section {
    font-family: "Helvetica Neue", Arial, sans-serif;
    background: #ffffff;
    color: #24292e;
    font-size: 30px;
    justify-content: flex-start;
    padding: 56px 72px;
  }
  h1 { font-size: 44px; line-height: 1.15; margin: 0 0 32px 0; max-width: 1050px; }
  strong { color: #c2410c; }
  code, pre { font-family: "Menlo", "Courier New", monospace; }
  pre { font-size: 30px; background: #f4f4f2; padding: 24px 32px; line-height: 1.5; }
  section.cover { justify-content: center; }
  section.cover h1 { font-size: 60px; }
---

<!-- _class: cover -->

# A branch is a movable label on a commit

Git branching for new developers

---

# Commits form a chain, and branches are labels on it

```
main
  |
  v
A <- B <- C
```

A commit points to the one before it. `main` is only a name attached to `C`. Nothing is copied.

---

# One command makes a branch and switches to it

```
git switch -c fix-login
```

Now `fix-login` and `main` both point to `C`. The label `HEAD` shows which branch you are on.

---

# Commits move your branch and leave main where it was

```
main
  |
  v
A <- B <- C <- D <- E
                    ^
                    |
                fix-login
```

Work on `fix-login` cannot break `main` while the branches are apart.

---

# Merging joins the two lines of work

```
git switch main
git merge fix-login
```

```
A <- B <- C <- D <- E
      \              \
       F <------------ M   <- main
```

`M` is a merge commit with two parents. When `main` has not moved, Git just advances the label.

---

# A conflict means both branches changed the same lines

```
<<<<<<< HEAD
timeout = 30
=======
timeout = 60
>>>>>>> fix-login
```

Git cannot choose for you. Edit the file to keep the right line, remove the markers, then run `git add` and `git commit`.

---

# Three habits keep branching painless

- **One purpose per branch.** A fix and a refactor go on separate branches.
- **Short life.** Merge within days, not weeks.
- **Pull `main` often.** Small differences produce small conflicts.
