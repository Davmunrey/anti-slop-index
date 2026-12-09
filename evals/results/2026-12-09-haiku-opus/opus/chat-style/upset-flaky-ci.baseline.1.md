That's one of the most annoying kinds of failure, but it's almost always findable. "Passes locally, fails in CI" comes down to one of two things: something differs between the two environments, or the test is flaky everywhere and you haven't hit the bad case locally yet. Here's how to tell which and narrow it down.

**1. Compare the three failures side by side**

Same assertion, same line, same values each time? Then something about the CI environment breaks it reliably. Different errors each time point to timing or shared state. Read the actual and expected values closely, because they often name the cause: a date off by one day suggests time zones, the right items in the wrong order suggests ordering, a timeout suggests a slow machine.

Also check the CI history. Does the test fail on every run, or only some?

**2. Try to make it fail on your machine**

- **Run it many times in a loop.** For example `for i in $(seq 50); do <your test command> || break; done`, or `pytest --count=50` with the pytest-repeat plugin.
- **Run the whole suite, in random order.** Use pytest-randomly, `jest --randomize` or `rspec --order random`. If the test fails only after some other test, state is leaking between tests.
- **Match the CI environment.** Use the same Docker image or language version, set `TZ=UTC` and `CI=true`, and work from a fresh clone with dependencies installed from the lockfile.
- **Slow things down.** CI runners usually have fewer cores and are slower, which exposes race conditions and tight timeouts. Try `docker run --cpus=1`, or run the tests while the machine is busy.

**3. The usual suspects**

- **Timing:** `sleep` calls, short timeouts, async work that isn't awaited, polling with a tight deadline.
- **Shared state:** globals, singletons, mocks that aren't reset, database rows or files left behind by an earlier test.
- **Time and locale:** CI runs in UTC, tests that use "today" break near midnight, number and date formats change with the locale.
- **Filesystem:** Linux is case-sensitive and macOS usually isn't, directory listing order isn't guaranteed, and files git ignores may exist only on your machine.
- **Configuration:** environment variables, secrets or a `.env` file that you have locally and CI doesn't.
- **Dependencies:** no lockfile, or a CI cache serving a different version.
- **Parallel tests:** two tests sharing a port, a temp file or a database.
- **Network:** calls to real external services, which can be slow, rate-limited or down.

**4. If you still can't reproduce it, get more out of CI**

Add logging around the failing assertion, print the relevant environment (time zone, versions, config), and save logs or screenshots as build artifacts. Many CI systems also let you open a shell on the runner or rerun with debug logging, which is often the fastest way to see what's different.

**5. Meanwhile**

If it's blocking other work, mark the test as known-flaky or quarantine it with a tracking issue. Don't just add automatic retries and move on, because the bug it's hiding may be real.

If you paste the test and the CI error output, I can help you work out which of these it is.
