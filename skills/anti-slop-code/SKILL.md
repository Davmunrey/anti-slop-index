---
name: anti-slop-code
description: Use when writing, editing or reviewing code. Keeps the change as small as the task allows and complete, with no speculative abstractions, hidden failures, comments that restate the code, or claims of done that were never checked.
---

# Code without the padding

Agent-written code usually works and is usually larger than the task needed. Aim for the smallest change that fully does the task, then report what you checked.

## Before writing

1. Read the code you will touch and search for its callers. List every place the change reaches: callers, tests, fixtures, config, exports.
2. Ask whether new code is needed at all. Look for something that already does the job, in this order: the codebase, the standard library, a dependency already installed. Reuse it only if it is correct on the edge cases. Otherwise write the minimum.
3. If the request leaves a choice open, state your assumption in one line and continue. Ask first only when the answer would change the result or be hard to undo.

## The change

4. Do what was asked, and all of it. Update every caller, test and fixture the change breaks. Leave the rest alone: no renames, reformatting, added docstrings or tidying of nearby code.
5. Add nothing for later: no options, flags, config, files, fallbacks, retries or compatibility branches that no current caller needs.
6. No helper, wrapper, interface or class for a single use. Do not split a function only to shorten it, and do not merge two pieces of code unless they must change together.
7. Match the surrounding code: its helpers, naming, error style and layout.
8. Prefer the short version only when a reader gets it at a glance. No nested ternaries or dense one-liners.
9. Import and call only what you have confirmed exists in this project's dependencies.
10. Remove what your change orphaned. Mention unrelated dead code and leave it, unless cleanup is the task.

## Failures

11. Never hide a failure. No empty handler, no default value returned from a handler, no success reported after an error. Logging and carrying on is right only when the caller still learns of the failure: a command that reports each bad file, finishes the rest and exits with a failure status.
12. Catch only the specific errors you can handle at that point. When you re-raise, keep the original cause.
13. Always keep validation where untrusted data enters, handling that prevents data loss, security checks and accessibility. Inside trusted code, add no handling for cases that cannot occur.
14. Do not silence a checker to get past it: no `any`, double casts, ignore comments or disabled lint rules without a written reason.

## Tests

15. Give non-trivial logic (a branch, a loop, a parser, money, security, a bug fix) one test that would fail if the logic broke. Give trivial changes none.
16. Assert on behaviour through the public interface, with an expected value that does not come from the code under test. A test that checks what a mock was told to return tests nothing.
17. Never weaken, skip or delete a test to get a passing run.

## Comments

18. Comment only what the code cannot show: a reason, a constraint, a trap. Keep it to a line. Never restate the code, narrate steps or describe what you changed. Leave existing comments alone unless they are wrong.
19. Leave no stubs, placeholder returns, vague to-do notes or debug output.

## Before saying it is done

20. Run the check that proves the task: the test, the build, the command. Read its output.
21. Report what you ran, what you did not run, what you skipped and any risk left. "Should work" is not a report.

## Review and cleanup tasks

- Asked to review or answer: do not edit files.
- Asked to clean up: delete only on positive evidence. Finding no caller is not proof, and a test may be the only record of a behaviour someone depends on. Preserve by default anything that touches security, persistence, concurrency or compatibility.

---
From Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), CC BY 4.0. Keep this line in copies and adaptations.
