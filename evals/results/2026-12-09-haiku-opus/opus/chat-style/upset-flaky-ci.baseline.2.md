That's a frustrating loop to be stuck in. The good news is that "passes locally, fails in CI" has a fairly short list of usual causes, and you can work through them.

**1. Get the real failure**

- Read the full CI log for that test, not just the summary line. Look at the exact assertion, the actual and expected values, and the stack trace.
- Check whether it fails every time in CI or only sometimes. Re-run the job a few times. "Always fails in CI" and "sometimes fails in CI" point to different causes.

**2. Check the usual suspects**

- **Test order and shared state.** CI may run tests in a different order, or in parallel. Another test might leave behind a global, a file, a database row or a mocked object. Try running the whole suite locally in random order (`pytest -p random_order`, `jest --randomize`, or your framework's equivalent), or run the failing test right after the test that precedes it in CI.
- **Timing.** CI machines are slower and busier. Look for `sleep` calls, timeouts, race conditions, unawaited async work, or assertions that run before something finishes.
- **Dates, times and time zones.** CI is often in UTC. Tests that use "now", local dates, or run close to midnight or a month boundary often break there.
- **Environment differences.** Compare language and runtime versions, dependency versions (is CI installing from the lockfile?), environment variables, locale, and OS. File system case sensitivity is a classic: macOS is usually case-insensitive, Linux CI isn't.
- **Leftover local state.** Your machine may have a cached file, a local service running, a `.env` file, or a seeded database that CI doesn't have. A fresh clone into a new directory will often reproduce the failure.
- **Network and external services.** Anything that calls a real API or depends on DNS can fail in CI.
- **Randomness.** Unseeded random data, or iteration over sets or dicts where order matters.

**3. Reproduce the CI environment locally**

- Run the tests in the same container image your CI uses (`docker run` with that image, then run the test command inside it).
- For GitHub Actions, `act` can run workflows locally, though it isn't a perfect match.
- Set the same environment variables CI uses, for example `CI=true` and `TZ=UTC`.

**4. Get more information out of CI**

- Add temporary logging around the failing assertion: inputs, timestamps, relevant environment values.
- Save useful files as artifacts (logs, screenshots for UI tests, database dumps).
- Many CI systems let you SSH into or debug a failing job (for example `tmate` on GitHub Actions, "rerun with SSH" on CircleCI).

**5. Keep yourself unblocked**

If you need to ship today, it's reasonable to mark the test as skipped or quarantined with a clear note and a ticket, so it doesn't block everyone while you investigate. Just don't let it stay skipped forever.

If you paste the test and the error from the CI log, I can help narrow down which of these it is.
