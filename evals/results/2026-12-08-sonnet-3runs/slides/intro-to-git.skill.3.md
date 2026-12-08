---
marp: true
theme: default
paginate: false
style: |
  section {
    font-family: "Helvetica Neue", Arial, sans-serif;
    background: #fafafa;
    color: #1c1c1c;
    font-size: 30px;
    padding: 60px 70px;
  }
  h1 { font-size: 56px; }
  h2 { font-size: 40px; margin-bottom: 0.6em; }
  code { font-family: Menlo, Consolas, monospace; background: #ececec; padding: 2px 8px; }
  pre { font-size: 28px; background: #1c1c1c; color: #f5f5f5; padding: 24px; }
  pre code { background: none; color: inherit; }
  strong { color: #0f766e; }
  .two { display: grid; grid-template-columns: 1fr 1fr; gap: 50px; }
  section.cover { background: #1c1c1c; color: #ffffff; justify-content: center; }
  section.cover h1 { color: #ffffff; }
  section.cover p { color: #d4d4d4; }
---

<!-- _class: cover -->

# Branch so your mistakes stay small

Git branching for new developers. By the end you can make a branch, commit on it, and merge it back.

---

## A branch is a movable label on a commit

A commit is a saved snapshot. A branch is a name that points at one commit, and moves forward each time you commit.

Creating a branch copies nothing. It adds a new label.

That is why branches are cheap, and why you should use one for every piece of work.

---

## Work on a branch, and main stays safe

<div class="two">
<div>

**On main**

Your teammates pull from it. A broken commit here breaks their day.

</div>
<div>

**On your branch**

Commit half-finished work as often as you like. No one else is affected.

</div>
</div>

---

## Create a branch and switch to it in one step

```
git switch -c fix-login-error
```

Your next commits go on `fix-login-error`. Check where you are at any time:

```
git branch
```

The current branch is marked with an asterisk.

---

## Commit as usual, then push the branch

```
git add login.py
git commit -m "Show an error when the password is empty"
git push -u origin fix-login-error
```

The `-u` flag links your local branch to the remote one. After that, a plain `git push` is enough.

---

## Merge brings your commits back into main

```
git switch main
git pull
git merge fix-login-error
```

If both branches changed the same lines, Git stops and marks a conflict. It cannot choose for you.

---

## Resolve a conflict by choosing what the file should say

1. Open the file. Find the lines between `<<<<<<<` and `>>>>>>>`.
2. Edit them into the version you want. Delete the markers.
3. Run `git add` on the file, then `git commit`.

Conflicts are normal. Pull often, keep branches short, and they stay small.
