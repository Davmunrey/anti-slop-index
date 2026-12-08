---
marp: true
theme: default
paginate: false
style: |
  section {
    font-family: "Helvetica Neue", Arial, sans-serif;
    font-size: 32px;
    color: #1c1f23;
    background: #ffffff;
    padding: 60px 76px;
    justify-content: flex-start;
  }
  h1 {
    font-family: Georgia, "Times New Roman", serif;
    font-size: 48px;
    line-height: 1.2;
    margin: 0 0 32px 0;
  }
  strong { color: #b4290f; }
  code { font-family: Menlo, Consolas, monospace; }
  pre { font-size: 30px; line-height: 1.5; background: #f3f4f6; padding: 24px 32px; }
  table { font-size: 30px; width: 100%; }
  th { text-align: left; }
---

# Branches let you change code without breaking main

Git branching for new developers.

---

# A branch is a movable label on a commit

```
main        A --- B --- C
                        ^
                       main
```

Creating a branch copies nothing. It adds one more label.

---

# Create a branch and switch to it in one command

```
git switch -c fix-login-typo
```

Every commit you make now moves `fix-login-typo` forward.
`main` stays where it was.

---

# Your work and main drift apart until you merge

```
main        A --- B --- C
                   \
fix-login-typo      D --- E
```

Teammates can keep committing to `main` while you work.

---

# A merge either slides the label or adds a commit

| If main has not moved | If main has moved |
|---|---|
| Git slides `main` forward | Git creates a merge commit |
| History stays a straight line | History shows both lines |

---

# A conflict means two branches changed the same lines

```
<<<<<<< HEAD
timeout = 30
=======
timeout = 60
>>>>>>> fix-login-typo
```

Pick the right lines, delete the three marker lines, then commit.

---

# Habits that keep branches easy to merge

- One branch per task.
- Pull `main` into your branch often.
- Delete the branch once it is merged.
