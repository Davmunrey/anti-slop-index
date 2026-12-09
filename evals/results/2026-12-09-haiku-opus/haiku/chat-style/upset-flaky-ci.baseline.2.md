That is frustrating, and it is a common pattern. A test that passes locally and fails in CI usually depends on something that differs between the two. Here is how to find it:

1. **Read the CI log for the exact failure.** Note the error message, the line, and the test order. Check whether the failure is the same each time.
2. **List what differs.** Compare the OS, the language and dependency versions, the timezone, the environment variables, the locale, and whether CI runs tests in parallel or in a different order.
3. **Look for common causes:**
   - Shared state between tests, such as files, databases, or globals left over from an earlier test
   - Timing: sleeps, timeouts, or assumptions about speed
   - Randomness or time-dependent values, such as `now()` or unseeded random numbers
   - Network calls to real services
4. **Reproduce it locally.** Run the failing test many times in a loop, or run it with the same seed, order, and container image that CI uses. A Docker image that matches CI can reveal the difference quickly.
5. **Make the test deterministic.** Fix the shared state or the timing. If you cannot fix it quickly, mark it as flaky and quarantine it so the team stops losing time, and open a ticket.

If you paste the CI error and the test code, I can help you narrow it down.
