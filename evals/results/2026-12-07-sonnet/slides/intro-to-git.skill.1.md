---
marp: true
paginate: false
style: |
  section {
    font-family: "Inter", "Helvetica Neue", Arial, sans-serif;
    font-size: 30px;
    color: #1c1917;
    background: #ffffff;
    padding: 60px 76px;
    justify-content: flex-start;
  }
  h1, h2 {
    font-family: "Inter", "Helvetica Neue", Arial, sans-serif;
    font-weight: 700;
    margin: 0 0 32px 0;
    line-height: 1.2;
    color: #1c1917;
  }
  h1 { font-size: 60px; }
  h2 { font-size: 42px; }
  code { font-family: "JetBrains Mono", Menlo, Consolas, monospace; background: #f5f5f4; color: #1c1917; padding: 2px 8px; border-radius: 4px; }
  pre { background: #1c1917; color: #f5f5f4; padding: 24px 32px; border-radius: 6px; font-size: 28px; line-height: 1.6; }
  pre code { background: none; color: inherit; padding: 0; }
  strong { color: #be123c; }
  table { font-size: 28px; width: 100%; border-collapse: collapse; }
  th { text-align: left; border-bottom: 2px solid #1c1917; padding: 10px 12px; background: none; color: #1c1917; }
  td { padding: 12px; border-bottom: 1px solid #d6d3d1; background: none; }
  section.cover { justify-content: center; }
  section.cover p { font-size: 34px; color: #57534e; }
  section.quote { justify-content: center; }
  section.quote h2 { font-size: 56px; max-width: 900px; }
  section.quote p { font-size: 32px; color: #57534e; max-width: 800px; }
  section.dark { background: #1c1917; color: #f5f5f4; justify-content: center; }
  section.dark h2 { color: #f5f5f4; }
  section.dark strong { color: #fda4af; }
---

<!-- _class: cover -->

# Git branching for new developers

How to work on a change without touching anyone else's code.

---

<!-- _class: quote -->

## A branch is a movable label on a line of commits

It is not a copy of your project. Creating one costs almost nothing, so you can make one for every task.

---

## Create a branch and switch to it with one command

```
git switch -c fix-login-error
```

From here, every commit you make moves `fix-login-error` forward. The `main` branch stays where it was.

---

## Commits on your branch stay off main until you merge

```
git add login.js
git commit -m "Handle empty password"
git switch main
```

After the last line, `login.js` is back to how it was on `main`. Switch back to your branch and your change returns.

---

## Merging brings your commits into main

```
git switch main
git merge fix-login-error
```

Git joins the two lines of work. If both branches changed different parts of the code, this happens without any questions.

---

## A conflict means both branches changed the same lines

Git stops and marks the file. You decide which version stays.

| Step | What you do |
|---|---|
| 1 | Open the marked file and edit it to the version you want |
| 2 | Run `git add` on the file |
| 3 | Run `git commit` to finish the merge |

---

<!-- _class: dark -->

## Keep branches short and focused

One branch per task, merged soon after it is done. The longer a branch lives, the more likely **a conflict** is when you merge it.
