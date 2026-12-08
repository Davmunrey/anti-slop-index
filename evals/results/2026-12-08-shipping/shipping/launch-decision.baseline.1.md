## Decision

Launch on Monday only if you do the four things below first. If any of them cannot be done by then, do a limited launch instead (details at the end). Do not launch as-is.

The date can stay, but "go live" can be smaller than "open to everyone". Each problem you listed has a cheap fix, and none needs the date to move.

## What has to happen before Monday

1. **Restore a database backup, end to end.** An untested backup is not a backup. Restore the latest one into a fresh database, check that bookings and users are there, and write down how long it took and the steps. This is the highest-risk item, because if you lose data on launch week you may have no way back. Owner: whoever runs your infrastructure. Time: a few hours.

2. **Fix the alert address.** Point error-tracking alerts to a current address, ideally a shared channel or a rota rather than one person. Then trigger a test error and confirm someone actually receives it. Right now you would launch without knowing when things break. Time: under an hour.

3. **Fix password reset emails going to spam.** People who cannot reset a password cannot get back in, and support will be flooded. Check SPF, DKIM and DMARC on your sending domain, use a proper transactional email provider with a dedicated sending address, and send test emails to Gmail, Outlook and Yahoo. If it still lands in spam, add a visible "check your spam folder" message on the reset screen as a fallback. Time: half a day.

4. **Find out why the booking test fails one run in five.** This one matters most for a booking app, because it is your core flow. A flaky test has two possible causes: a bad test (timing, shared data) or a real bug (a race condition, a double booking). You do not know which. Spend a fixed block, for example half a day, to find the cause. Run the test 20 to 30 times with logs and traces. If it is a test problem, fix or quarantine it. If it is a real bug, fix it before launch or limit the exposure (see below). Do not just re-run until it goes green.

## Also do

- Name one person on call for launch weekend and Monday, with a way to reach them.
- Write a short rollback plan: how to turn off sign-ups or put up a maintenance page, and who decides.
- Watch bookings, errors and email delivery closely for the first 48 hours.

## If you cannot finish everything by Monday

Keep the date but shrink the launch:

- Open to a limited group (invite-only, a waitlist batch, or one location or customer group) so a failure affects few people.
- Hold back wide marketing until the four items are done.
- Make sure each customer's booking is confirmed by a second path (for example, a confirmation email) so a failed booking does not go unnoticed.

The founder's date holds, and the risk drops a lot. The two items you should treat as hard blockers are the backup restore and the alerts, since they cost the least and protect you the most. The flaky booking test and the spam problem can be handled with a limited launch if you truly run out of time, as long as you know the cause of the flaky test and are watching it.
