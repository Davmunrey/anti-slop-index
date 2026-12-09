Usually yes, if `package-lock.json` is committed so you can restore it, but it changes far more than the conflict.

Without the lockfile, npm resolves every package again to the newest version your `package.json` ranges allow, including indirect dependencies you never touched. The conflict may go away and a new bug may arrive with an upgrade you did not plan. It also cannot fix a conflict that sits in the ranges themselves, such as two packages that require incompatible versions of the same peer dependency: npm will report the same error again.

Try the narrower fixes first:

1. Run `npm ls <package>` to see which dependencies require which versions.
2. Update only the packages involved with `npm install <package>@<version>`.
3. If an indirect dependency is the problem, pin it with `overrides` in `package.json` (npm 8.3 or later).

If you still delete it, delete `node_modules` too, run `npm install`, run your tests, and read `git diff package-lock.json` before you commit.
