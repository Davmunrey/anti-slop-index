First find out whether the test fails on every CI run or only on some, because the two have different causes.

1. Rerun the failed job without changing anything.
   - If it fails every time, something in the CI environment differs from yours. Go to step 2.
   - If it fails only sometimes, the test depends on timing, test order or shared state. Go to step 3.
2. Copy the CI environment locally. Use the same language and dependency versions (install from the lockfile), the same container image if CI uses one, and the same environment variables. CI machines often run in UTC with a different locale, so also run the tests with `TZ=UTC`.
3. Run the tests the way CI does: the full suite, in the same order, with the same parallelism. Then repeat until it fails:

   ```
   for i in $(seq 50); do <your test command> || break; done
   ```

   If the test passes alone but fails in the full suite, another test leaves behind state that this one depends on.
4. If you still cannot reproduce it, add logging around the failing assertion and push, so the next CI failure records the actual values.

Common causes:

- Time: time zones, date boundaries, or the current time used in an assertion.
- Shared state: databases, files, globals or caches not cleaned up between tests.
- Timing: fixed sleeps or timeouts that are too short on a slower CI machine.
- Environment: unpinned dependencies, a missing environment variable, or file name case (Linux is case-sensitive; macOS by default is not).
- Random data without a fixed seed.

What does the failure message in the CI log say?
