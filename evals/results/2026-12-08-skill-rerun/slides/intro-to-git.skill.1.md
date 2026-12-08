---
marp: true
theme: default
paginate: false
style: |
  section {
    font-family: "Helvetica Neue", Arial, sans-serif;
    font-size: 30px;
    color: #24292f;
    background: #ffffff;
    padding: 64px 76px;
    justify-content: flex-start;
  }
  h1 {
    font-size: 46px;
    line-height: 1.15;
    margin: 0 0 32px 0;
  }
  code, pre { font-family: "SF Mono", Menlo, Consolas, monospace; }
  pre { font-size: 30px; background: #f6f8fa; padding: 28px 32px; border-radius: 6px; }
  strong { color: #c2410c; }
  section.cover { background: #24292f; color: #ffffff; justify-content: center; }
  section.cover h1 { font-size: 64px; color: #ffffff; }
  section.cover p { font-size: 30px; color: #c9d1d9; }
  .cols { display: flex; gap: 48px; }
  .cols > div { flex: 1; }
  .cols pre { font-size: 26px; }
---

<!-- _class: cover -->

# Branches let you change code without breaking main

Git branching for new developers

---

# A branch is a movable label on a commit

```text
A --- B --- C      main
```

Commits are snapshots. `main` is a name that points at the latest one. Nothing is copied when you make a branch.

---

# Create a branch and switch to it in one command

```bash
git switch -c fix-login-error
```

The new label starts at the commit you are on. You are now working on it.

---

# Commits on your branch leave main where it was

```text
            D --- E    fix-login-error
           /
A --- B --- C          main
```

Your teammates keep working from `main`. Your half-finished change reaches nobody.

---

# Merging brings the finished work back into main

<div class="cols">
<div>

**Fast-forward.** `main` had no new commits, so its label moves up.

```text
A -- B -- C -- D -- E
               main, fix
```

</div>
<div>

**Merge commit.** Both sides moved, so Git joins them.

```text
A -- B -- C -- F -- G
      \       /
       D --- E
```

</div>
</div>

---

# A conflict means two branches changed the same lines

```text
<<<<<<< HEAD
timeout = 30
=======
timeout = 60
>>>>>>> fix-login-error
```

Choose the correct line, delete the three marker lines, then `git add` the file and `git commit`.

---

# Short-lived branches keep merges easy

- One branch for one change.
- Merge within days, not weeks.
- Pull `main` into your branch often, so differences stay small.
- Delete the branch after the merge: `git branch -d fix-login-error`.
