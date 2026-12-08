Start with the failure output from the CI log, because it usually points at the cause. Then work through these, in order:

1. Read the exact error and stack trace of the failing test in the CI log. Check whether the failure is the same each time or different.
2. Run the test many times locally, for example `pytest path/to/test.py --count=50` or your runner's equivalent. If it fails sometimes, the test is flaky (timing, randomness, shared state). If it never fails, the difference is the environment.
3. Run the whole suite in the same order CI does, not just the one test. Passing alone and failing in the suite means another test leaks state into it.
4. Compare the environments: language and dependency versions (CI may ignore your lockfile), operating system, time zone, locale, environment variables, available CPU and memory, and files that exist only on your machine.
5. Look for timing and ordering: sleeps, network calls, parallel test workers, dates and times, unordered dictionary or set output, and random values without a fixed seed.
6. If you still cannot see it, rerun the CI job with debug logging, or use the CI provider's SSH or debug-session option to run the test on the CI machine.

If you paste the failure message and which CI you use, I can narrow it down.
