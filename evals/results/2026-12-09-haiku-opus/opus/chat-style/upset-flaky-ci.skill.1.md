First find out whether the test fails every time in CI or only some of the time, because that splits the possible causes in two.

1. Compare the three failures. If the error message and line are the same each time, start there; the message often names the cause outright, such as a timeout, a missing file or an unexpected value.
2. Rerun the failed job on the same commit two or three times without changing anything.
   - Fails every time: something differs between CI and your machine.
   - Fails some of the time: the test is nondeterministic, and your machine happens to get the passing outcome.
3. Reproduce the CI conditions locally: a clean clone, the exact install and test commands from the CI config, the same language and dependency versions, and the CI container image if it uses one.
4. Run the test alone, then the full suite in the order CI runs it, then in a loop of about 50 runs. A test that passes alone and fails in the suite depends on state another test leaves behind.

Common causes when it fails every time in CI:

- An environment variable, secret or config file that exists only on your machine.
- File paths that differ only in case: macOS and Windows ignore case by default, Linux does not.
- Time zone or locale: CI runners usually run in UTC.
- A dependency version that is not pinned, so CI installs a newer one.

Common causes when it fails some of the time:

- Timing: fixed sleeps or timeouts that are too tight for a slower CI machine.
- Shared state: a database, file, cache or global variable that another test changes.
- Tests running in parallel against the same resource.
- Randomness without a fixed seed, or code that depends on the current date or time.
- Calls to real network services.

If the failure output does not point anywhere, make CI keep more evidence: turn on verbose test output and upload logs and any files the test writes as job artifacts.

What does the error message in the failing run say?
