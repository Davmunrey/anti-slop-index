---
marp: true
paginate: false
style: |
  section {
    font-family: "Helvetica Neue", Arial, sans-serif;
    background: #ffffff;
    color: #202020;
    font-size: 28px;
    padding: 52px 68px;
    justify-content: flex-start;
  }
  h1 {
    font-family: Georgia, serif;
    font-size: 1.5em;
    line-height: 1.2;
    margin: 0 0 0.7em 0;
  }
  section.statement { justify-content: center; }
  section.statement h1 { font-size: 2.2em; margin: 0 0 0.5em 0; }
  pre { font-size: 0.85em; line-height: 1.5; }
  code { font-family: Menlo, Consolas, monospace; }
  strong { color: #1d6b57; }
  .cols { display: flex; gap: 2.5em; align-items: flex-start; }
  .cols > div { flex: 1; }
---

<!-- _class: statement -->

# A branch lets you change code without disturbing anyone else's

Git branching for new developers.

---

# A branch is only a movable label on a commit

```text
A --- B --- C      main
            ^
          feature
```

Making a branch copies nothing. Git adds a second name that points at the same commit. That is why branches are cheap, and why you can make one for every small task.

---

# Two commands create a branch and move you onto it

```bash
git switch -c fix-login-typo
```

`git switch -c` creates the branch and switches to it in one step. Without `-c`, `git switch` moves to a branch that already exists.

Check where you are at any time:

```bash
git branch
```

The branch marked with a star is the one you are on.

---

# New commits move only the branch you are on

```text
              D --- E      fix-login-typo
             /
A --- B --- C              main
```

`main` stays at C while you commit D and E. Teammates who pull `main` see none of your work until you choose to share it.

---

<div class="cols">
<div>

# A merge brings the work back

```bash
git switch main
git merge fix-login-typo
```

</div>
<div>

```text
A --- B --- C --- D --- E   main
                          fix-login-typo
```

When `main` has not moved, Git slides the label forward. This is called a fast-forward.

</div>
</div>

---

# A conflict means two branches changed the same lines

Git stops and marks the file:

```text
<<<<<<< HEAD
timeout = 30
=======
timeout = 60
>>>>>>> fix-login-typo
```

Edit the file to the version you want and delete the three marker lines. Then run `git add` on the file and `git commit`. Conflicts are normal, and they are fixed by reading, not by guessing.

---

<!-- _class: statement -->

# Keep branches short and name them for the task

- One task per branch
- Merge or delete it within days, not weeks
- Pull `main` into your branch often, so conflicts stay small
