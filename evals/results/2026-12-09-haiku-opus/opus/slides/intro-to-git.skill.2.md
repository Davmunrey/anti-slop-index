---
marp: true
theme: default
style: |
  section { place-content: start; }
  section h1, section h2 { border-bottom: none; }
  section.lead { place-content: center; text-align: center; }
  section code { font-size: 1em; }
  section pre { font-size: 28px; }
  section.split { display: grid; grid-template-columns: 1fr 1fr; column-gap: 48px; }
  section.split h2 { grid-column: 1 / -1; }
  section.split h3 { grid-row: 2; }
  section.split h3 + * { grid-row: 3; }
---

<!-- _class: lead -->

<!--
Slide 7 assumes your team reviews changes through pull requests and merges them. If you use GitLab merge requests, squash merges or rebasing, tell me and I will adjust it.
Not rendered yet, so check slide 3 for fit.
-->

# Branches let you change code without disturbing anyone else's work

Git branching for new developers

---

## A branch is a name pointing at a commit, so creating one copies nothing

```text
$ git branch login-form

A---B---C   <- main, login-form
```

Each letter is a commit. Both names now point at C, and no files have changed.

---

## Everyday branching needs `git switch`, `git merge` and `git branch`

| Command | What it does |
|---|---|
| `git switch -c login-form` | Create a branch and move onto it |
| `git switch main` | Move onto an existing branch |
| `git branch` | List branches; `*` marks yours |
| `git merge login-form` | Merge login-form into your branch |
| `git branch -d login-form` | Delete a merged branch |
| `git checkout -b login-form` | Older way to write `switch -c` |

---

## Each commit moves only the branch you are on

```text
          D---E   <- login-form (HEAD)
         /
A---B---C         <- main
```

You switched to login-form and made commits D and E; main still points at C. HEAD is Git's name for the branch you are on.

---

<!-- _class: split -->

## What a merge does depends on whether main moved while you worked

### If main has not moved, Git slides it forward to E

```text
A---B---C---D---E
                main
                login-form
```

### If a teammate added F to main, a merge commit M joins both

```text
          D---E
         /     \
A---B---C---F---M
                main
```

---

## If both branches change the same lines, Git stops and asks you to choose

```text
<<<<<<< HEAD
const label = "Sign in";
=======
const label = "Log in";
>>>>>>> login-form
```

Keep the version you want, delete the three marker lines, then run `git add` and `git commit` to finish the merge.

---

## Start each change from an up-to-date main and bring it back through review

1. `git switch main`, then `git pull`
2. `git switch -c login-form`
3. Commit in small steps, each with a message that says why
4. `git push -u origin login-form`, then open a pull request
5. Once it is merged: `git switch main`, `git pull`, `git branch -d login-form`
