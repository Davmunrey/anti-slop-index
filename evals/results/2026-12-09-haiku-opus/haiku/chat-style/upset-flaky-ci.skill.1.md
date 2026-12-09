Treat the difference between CI and your machine as the cause until you prove otherwise. Work through these steps in order.

1. Open the CI log for the failed run. Note the exact error, the test name and the line that failed.
2. Match the environment. Compare the language version, operating system, timezone and environment variables between CI and your machine. If CI uses a container image, run the test in that same image locally.
3. Run the test alone, then with the full suite. If it passes alone and fails in the suite, another test is leaving state behind.
4. Run the test in a loop, for example 50 times, on your machine. Count the failures. Any failure confirms it is flaky.
5. Look for the usual causes: fixed sleeps or timeouts, shared files, databases or ports, random data without a fixed seed, and tests that depend on the current time.

Once you have the cause, fix it. If you must skip the test for now, keep the skip short and link it to an issue.
