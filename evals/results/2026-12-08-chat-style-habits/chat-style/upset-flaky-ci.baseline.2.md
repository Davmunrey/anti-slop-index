That's really frustrating, especially the third time in one day. The good news is that "fails in CI, passes locally" has a short list of usual causes, so you can narrow it down methodically.

**1. Get the exact failure.** Read the CI log for the failing test, not just the summary. Look at the full stack trace and any output just before it. Compare the three failures: is it the same assertion and same line each time, or does it vary? If it varies, it's likely flaky. If it's identical, it's more likely an environment difference.

**2. Check the usual suspects:**

- **Environment differences:** OS, language/runtime version, dependency versions (is CI using the lockfile, and are you?), environment variables, timezone, locale.
- **Test order or shared state:** CI may run tests in a different order or in parallel. Run the suite locally in random order or with the same parallelism as CI.
- **Timing:** Hard-coded sleeps, timeouts, race conditions, or slower CI machines. Tests that depend on the clock or on async work finishing are common offenders.
- **Files and paths:** Case-sensitive filesystems on Linux, absolute paths, files that exist on your machine but aren't committed.
- **External services:** Network access, a database, or ports that are different or unavailable in CI.
- **Stale local state:** Caches, build artifacts or a database that makes your machine behave differently from a clean checkout.

**3. Reproduce it locally:**

- Do a fresh clone and run the same commands CI runs.
- Run just that test in a loop (for example 50 times) to see whether it's intermittent.
- Use the same container image as CI if you can (`docker run` with the CI image).
- Run with the same environment variables and CI flags.

**4. If you can't reproduce it, make CI tell you more:**

- Add verbose logging or print the relevant state in the failing test.
- Many CI systems let you re-run with SSH or a debug session.
- Upload artifacts (logs, screenshots, DB dumps) on failure.

**5. In the meantime**, if the test is confirmed flaky, quarantine it or mark it as retry-on-fail so it stops blocking everyone, and file a ticket to fix it properly.

If you paste the test, the CI error output and a note about which CI and language you're using, I can help figure out which of these is most likely.
