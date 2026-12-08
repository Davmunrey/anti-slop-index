That's frustrating, especially when it passes locally every time. It usually comes down to a difference between your machine and CI, and you can narrow it down in a few steps.

1. Read the actual failure in the CI log. Look at the assertion or stack trace, not just "failed". Often the message points straight at the cause.

2. Check whether it's flaky or deterministic. Re-run the job without changing anything. If it fails the same way every time, it's an environment difference. If it passes sometimes, it's flakiness (timing, ordering, randomness).

3. Common causes:
- Environment: different OS, language or dependency versions, missing environment variables, a different timezone or locale. Compare your versions to the CI config, and check that CI installs from the lockfile.
- Test order or shared state: the test depends on another test running first, or on leftover files or database rows. Run the test alone and run the whole suite in random order locally.
- Timing: race conditions, sleeps, timeouts that are too tight on slower CI machines, parallel execution.
- Files and paths: case-sensitive filesystems (Linux CI vs macOS), hardcoded paths, files you have locally but didn't commit or that are git-ignored.
- Network or external services: something reachable from your laptop but not from CI.
- Time and randomness: dates, "today", unseeded random values.

4. Reproduce it locally the way CI runs it:
- Use the same container image or the same Node/Python/Java version.
- Do a clean checkout and a clean install (`git clean -fdx` first, in a copy of the repo).
- Run the exact command from the CI config, with the same flags.

5. If you still can't see it, add logging to the test and push, or use your CI's SSH or debug-session feature to get a shell on the runner.

If you paste the failing test and the CI error output, plus a note on the CI setup, I can help work out which of these it is.
