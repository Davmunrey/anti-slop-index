---
marp: true
theme: default
style: |
  section { justify-content: flex-start; }
  section.title { justify-content: center; }
---

<!-- _class: title -->

# Branches let you change code without getting in anyone's way

Git branching for developers new to the team

---

## A branch keeps unfinished work off the shared main line

|  | Commit straight to main | Commit on a branch |
|---|---|---|
| Half-finished work | Lands in everyone's next pull | Stays on your branch |
| A commit that breaks the build | Breaks it for the whole team | Breaks only your branch |
| Code review | After the code is already in | Before it is merged |

---

## A branch is only a name that points at a commit

```text
              main
                |
  A ---- B ---- C
                |
            fix-login
```

Creating `fix-login` copies no files. When you commit, Git moves the branch you are on to the new commit and leaves every other branch where it was.

---

## Start each change on a new branch from the latest main

1. `git switch main`, then `git pull`: begin from what the team has merged
2. `git switch -c fix-login`: create the branch and move onto it
3. Edit, `git add`, `git commit`: as many commits as the change needs
4. `git push -u origin fix-login`: share it and open a pull request

---

## Merging joins your branch's commits back into main

```text
  A --- B --- C --- F --- M      main
               \         /
                D ----- E        fix-login
```

On `main`, run `git merge fix-login`. Git adds a merge commit, M, with two parents: F from main and E from your branch.

---

## A conflict means both branches changed the same lines, and you pick the result

```text
<<<<<<< HEAD
const LOGIN_TIMEOUT_MS = 30000;
=======
const LOGIN_TIMEOUT_MS = 60000;
>>>>>>> fix-login
```

Edit the file to the version you want and delete the three marker lines. Then `git add` the file and `git commit` to finish the merge.

---

## Keep branches small and short-lived, because main keeps moving

- One change per branch, named for what it does, like `fix-login`
- While on your branch, `git pull origin main` brings in the team's latest work before it drifts far
- Once merged, delete it with `git branch -d fix-login`

<!--
Assumed: the shared branch is called main, changes reach it through pull requests, and the team merges rather than rebases. If your team works differently, tell me and I will change slides 4, 5 and 7.
-->
