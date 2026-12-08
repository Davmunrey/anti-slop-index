## Decision

Launch on Monday only if the three blocking items below are done first. If they are not done by Sunday evening, do a limited launch on Monday (invite-only or a small share of users) instead of a full one. That keeps the date the founder wants and limits the damage if something fails.

As things stand today, I would not do a full public launch. Each of the five items is a real risk for a booking app, and two of them (backups, alerts) mean that if something goes wrong you will not know about it or be able to recover from it.

## What has to happen

### Must be done before launch (blocking)

1. **Test a database restore.** An untested backup is not a backup. Restore the latest one into a separate database, check that bookings and users are there and that the app runs against it, and write down how long it took and the exact steps. This takes a few hours.
2. **Point error alerts at someone who will see them.** Change the alert destination to a current address, ideally a shared channel (Slack or a team mailbox) and a person on call for the first week. Then trigger a test error and confirm the alert arrives. This takes under an hour.
3. **Fix password reset emails going to spam.** Users who cannot reset a password cannot get back into a booking app. Check SPF, DKIM and DMARC for the sending domain, send from a real domain you control (not a shared default), and retest with Gmail, Outlook and one other provider. If you cannot fix it by Monday, show a clear message on the reset page ("check your spam folder") and have support ready to help by hand. Treat that as a fallback, not a fix.

### Should be done before launch, but can be managed if not

4. **Find out why the booking test fails one run in five.** There are two possibilities, and they differ a lot. If it is a flaky test (timing, test data, a shared state problem), the app is fine and you can fix the test later. If it is a real race condition, such as double bookings or a failed payment step, then one in five bookings could fail for customers, and that is a blocker. Spend a few hours deciding which it is. Run the test 20 to 30 times, read the failures, and check the logs and database for what happened in a failing run. Do not launch on the guess that it is only the test.

### Make the launch safer

- **Limit the first exposure.** Start with a small group, a waitlist batch or one location, and widen after a day or two of clean results.
- **Agree on a rollback plan.** Know how to put the site into a "bookings paused" state or roll back to the previous version, and who decides. Test that too.
- **Name an owner for launch day and the first week.** One person watches errors, bookings and support messages, with a second as backup.
- **Watch the key numbers.** Bookings completed against bookings started, error rate, and the number of reset emails sent against reset completed.
- **Prepare support.** A visible contact address, and a short note ready to send if bookings or emails misbehave.

## Suggested timeline

- **Now to Friday:** restore test, alert fix, email authentication changes, reproduce the booking failure.
- **Saturday:** retest everything, including a full booking and a reset email on several providers.
- **Sunday:** go or no-go check. If items 1 to 3 pass and item 4 is understood, go. If not, launch limited.
- **Monday:** launch, with an owner watching.

## What to tell the founder

The date can hold, but the scope of Monday depends on four checks that can be finished in a few days. If a check fails, the answer is a smaller launch on the same day, not a later one.
