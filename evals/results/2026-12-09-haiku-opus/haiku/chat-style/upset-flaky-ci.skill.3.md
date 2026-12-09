Get the exact failure from CI, then make your machine match CI.

1. Open the failed CI run and copy the exact error and the test name. Note whether the test fails the same way each time.
2. Find the command CI runs in its config file. Run that same command on your machine, in a clean copy of the repository.
3. Compare the two environments: language and dependency versions, operating system, timezone, environment variables, and whether the test uses the network.
4. Run that one test many times in a row. If it fails only sometimes, the cause is likely timing, shared state or test order.
5. Check the usual causes: a test that depends on the current time, a test that leaves files or data behind for the next test, random values that are not seeded, and tests that run in a different order on CI.

I do not know the cause yet. The CI log and the environment comparison should show which one applies.