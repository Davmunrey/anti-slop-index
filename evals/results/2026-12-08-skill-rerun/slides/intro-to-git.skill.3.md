---
marp: true
theme: default
paginate: false
style: |
  section {
    font-family: 'Inter', 'Helvetica Neue', Arial, sans-serif;
    font-size: 32px;
    color: #1f2328;
    background: #ffffff;
    padding: 70px 90px;
    justify-content: flex-start;
  }
  h1, h2 { font-weight: 700; color: #1f2328; }
  h2 { font-size: 50px; line-height: 1.15; margin: 0 0 40px; }
  strong { color: #c23a1e; }
  code, pre { font-family: 'JetBrains Mono', Menlo, Consolas, monospace; }
  pre { background: #f3f4f6; border-radius: 6px; padding: 26px 34px; font-size: 30px; line-height: 1.5; margin: 0 0 36px; }
  pre code { color: #1f2328; }
  p { margin: 0 0 20px; }
  section.dark { background: #1f2328; color: #f4f4f4; justify-content: center; }
  section.dark h1 { font-size: 80px; line-height: 1.1; color: #ffffff; margin: 0 0 24px; }
  section.dark p { font-size: 36px; }
  section.dark strong { color: #ff7a59; }
  section.habits ul { list-style: none; padding: 0; margin: 20px 0 0; font-size: 42px; line-height: 1.3; }
  section.habits li { margin-bottom: 44px; }
---

<!-- _class: dark -->

# Branches let you work without breaking main

Git branching for new developers

---

## A branch is a label that points at a commit

```text
A --- B --- C
            ↑
          main
```

Creating a branch adds a second label. It copies no files.

---

## Two commands create a branch and move you onto it

```text
git switch -c login-form
git branch
```

**-c** creates the branch. **switch** moves you onto it. The second command lists your branches and marks the one you are on.

---

## Commits on your branch leave main where it was

```text
A --- B --- C                main
             \
              D --- E        login-form
```

Teammates on main see nothing of D and E until you merge.

---

## A merge brings the branch back into main

```text
git switch main
git merge login-form
```

```text
A --- B --- C ------- F      main
             \       /
              D --- E        login-form
```

---

## A conflict means both branches changed the same lines

```text
<<<<<<< HEAD
timeout = 30
=======
timeout = 60
>>>>>>> login-form
```

Git stops and marks both versions. You choose the result, save the file and commit.

---

<!-- _class: habits -->

## Short branches are easier to merge

- **Start from an up-to-date main.**
- **Keep each branch to one change.**
- **Merge within days, not weeks.**
