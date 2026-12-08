Start with the CI log of the failing run, because the exact failure message usually separates the likely causes. Then work through these steps.

1. Read the assertion or error text and the lines just above it. A timeout, a missing file, a wrong value and a "connection refused" each point to a different cause.
2. Run the test the way CI does: from a fresh clone, with a clean install from the lockfile, and with the same language and OS versions as the CI image.
3. Run it inside the full suite, not alone. Many tests that pass alone fail in CI because an earlier test leaves shared state behind, or because the suite runs in a different order.
4. Run it many times in a loop. If it fails only some of the time, suspect timing, randomness, or a dependency on the current time.
5. Compare the environment: time zone, locale, environment variables, and files that exist on your machine but are ignored by git.

If it fails every time in CI and never locally, the cause is almost always step 2 or step 5. If it fails only sometimes in CI, look at steps 3 and 4.

Can you paste the failure message from the CI log? With it I can narrow this down to one or two causes.
