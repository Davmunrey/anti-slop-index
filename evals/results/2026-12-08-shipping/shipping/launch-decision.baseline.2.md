## Decision

**Launch on Monday, but only if four things are done first, and launch to a limited audience rather than everyone at once.** If the founder will not move the date, the way to honor it is to narrow the launch, not to skip the fixes. Of your five issues, two are blockers, two are quick fixes, and one is a risk you can manage.

## What has to happen before Monday

**Blockers (do not launch without these)**

1. **Restore the database backup, once, end to end.** A backup you have never restored is a hope, not a backup. On a booking app, losing bookings is the worst outcome you can have. Restore it into a separate environment, check that the data is complete, and time it. This is a few hours of work. If it fails, you will want to know now, not on Tuesday.
2. **Fix the error-tracking alerts.** Right now a production failure would notify someone who is not there. Point alerts at a current address (or Slack/on-call), send a test error, and confirm a person receives it. This takes minutes. Also name who is watching it over the weekend and on launch day.

**Fix or contain**

3. **Password reset emails landing in spam.** Customers who forget a password will be locked out and will not know why. Check SPF, DKIM and DMARC for your sending domain, send from a verified domain through a proper email provider, and re-test with Gmail, Outlook and Yahoo. If you cannot get it clean by Monday, add a visible "check your spam folder" note on the reset screen and have support ready to help manually. Treat that as the fallback, not the plan.
4. **The flaky booking test (fails about 1 run in 5).** Find out whether the test is flaky or the app is. This matters because booking is your core flow. Spend a bounded amount of time (half a day) on it:
   - If you find a test problem (timing, shared data, waiting on the wrong element), fix it.
   - If you find a real race or intermittent failure in the app, that becomes a blocker and must be fixed.
   - If you cannot tell, assume it is a real bug and mitigate: monitor failed bookings closely and have a manual way to catch and fix them.

**Make the date survivable**

5. **Launch in stages.** Open to a small group first (invited users, one location, or a waitlist batch) for the first days, then widen. This keeps the date and limits the damage if something is wrong.
6. **Agree a rollback and a go/no-go time.** Decide in advance who can pause sign-ups or roll back, and meet on Monday morning for a final check. If items 1 and 2 are not done by then, the launch should not go ahead.
7. **Staff the first days.** Someone is on call, someone watches bookings, and support knows the reset-email issue exists.

## What to tell the founder

"We can keep Monday. We need to finish two things first (a tested backup restore and working alerts), contain two others (the booking test and the password-reset emails), and open to a small group first. If the restore or the alerts are not done by Monday morning, that is a decision to delay, because without them one bad day could lose customer data and we would not know it was happening."

The unit tests passing is good, but it says little about the problems you listed. Those are all about what happens in production when something goes wrong.
