Make it fail on your machine. Until you can reproduce it, every fix is a guess.

1. Check the CI history for that test. If it fails on every CI run, something in the CI environment differs from yours. If it fails on some runs and passes on others, it is flaky.
2. Read the exact failure in the CI log: the assertion, the values it got and the stack trace. The values often point at the cause, for example a time off by a whole number of hours, which means a time zone difference.
3. Run the tests the way CI does: the same command, the full suite rather than the single test, from a clean checkout with dependencies installed from the lockfile. If CI runs in a container, run that same image locally.
4. If it still passes, run it many times in a loop and in random order.

If it fails on every CI run, look for an environment difference: runtime and dependency versions, operating system, time zone, locale, environment variables and secrets, and file name case (macOS file systems ignore case by default, Linux does not).

If it fails on some runs, look for state shared between tests (files, database rows, globals, mocked clocks) that breaks when CI runs tests in a different order or in parallel, or a race or timeout that only shows on a slower, shared CI machine.

What does the failure message in the CI log say?
