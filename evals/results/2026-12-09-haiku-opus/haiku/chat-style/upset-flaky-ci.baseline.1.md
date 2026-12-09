That is frustrating, especially when it keeps happening. A test that fails only in CI usually depends on something that differs between the two environments. Here is a way to find it.

1. Read the CI log for the failing test. Look for the exact error, the timing, and the order in which tests ran.

2. Compare the environments. Check the OS, language and library versions, timezone, locale, environment variables, available memory and CPU, and whether CI runs tests in parallel or in a random order.

3. Reproduce it. Run the test alone, then run it many times in a loop, for example:

   ```
   for i in $(seq 50); do pytest path/to/test.py || break; done
   ```

   If it fails only when run with other tests, you have a shared-state problem.

4. Run the test in the same environment as CI. Use the same Docker image, or a tool such as `act` for GitHub Actions, so you can see the failure locally.

5. Look for common causes: time-dependent code, unordered data such as sets or dictionaries, network calls, tests that share files or a database, and hard-coded timeouts.

6. Add logging or print the values the test uses when it fails, so the next CI failure gives you more to work with.

If you cannot fix it quickly, mark the test as flaky or skip it with a clear reason and a ticket, so the team is not blocked while you investigate.
