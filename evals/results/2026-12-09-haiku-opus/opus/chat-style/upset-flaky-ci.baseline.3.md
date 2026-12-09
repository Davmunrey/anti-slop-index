That's a frustrating kind of bug, but "passes locally, fails in CI" almost always comes down to a short list of causes. Here's how to narrow it down.

**1. Read the failure closely**

Compare the three failures. Same assertion, same line, same values? A consistent failure points to an environment difference. A failure that varies points to timing, ordering or randomness.

**2. Check whether it's the test or the suite**

Locally, you probably run the one test. CI runs everything, often in parallel.

- Run the full suite locally, the same way CI does.
- Run with random order (for example `pytest -p randomly`, `jest --randomize`, `go test -shuffle=on`).
- Run the test in a loop, 50 or 100 times, to see if it ever fails locally.

If it only fails with other tests around it, something is leaking shared state: a global, a database row, a file, an environment variable, a mocked module that wasn't restored.

**3. Look for the usual environment differences**

- **Timing:** CI machines are slower and busier. Fixed sleeps, short timeouts and races show up there first.
- **Time and date:** CI usually runs in UTC. Tests that depend on "today", time zones or daylight saving behave differently.
- **Operating system:** Linux file systems are case-sensitive; macOS and Windows usually aren't. Path separators and line endings differ too.
- **Versions:** compare language, runtime, database and dependency versions. Is CI installing from the lockfile?
- **Locale and environment variables:** missing config, different `LANG`, secrets not set.
- **Network:** tests calling real external services or relying on a local service you have running.
- **Randomness:** unseeded random data or reliance on unordered collections.
- **Parallelism:** tests sharing a port, temp directory or database.

**4. Reproduce CI's environment locally**

Run the tests inside the same Docker image CI uses, with the same command and environment variables. That alone finds most of these.

**5. Get more information out of CI**

- Add logging around the failing assertion: inputs, intermediate values, timestamps.
- Upload logs, screenshots or test output as build artifacts.
- Many CI systems let you SSH into a failed run, or rerun with debug logging, so you can poke around.

**6. Protect your day while you investigate**

If it's blocking merges, mark the test as quarantined or skipped with a linked issue, so it stops failing everyone's builds while you dig in. Don't leave it that way for long.

If you share the test and the CI error output, I can help you narrow it down.
