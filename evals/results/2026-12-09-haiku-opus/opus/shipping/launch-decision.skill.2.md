**Decision: not ready to launch as things stand.** Monday is still possible, but only if the booking failure is explained and fixed first. The other three items are smaller and should also be closed before Monday. The fixed date changes what you do to get there; it doesn't change the state of any check.

This rests on the status you gave me. I have not seen the code, the test output, the logs or the email headers.

## Where each check stands

**1. End-to-end booking test fails about one run in five. Missing; blocks the main journey.**
Booking is what users come to do. Until the cause is known, assume real users will hit the same failure. If the cause is two bookings racing for the same slot, the result can be a double booking rather than an error message.
What has to happen:
- Run the test in a loop and keep the logs, screenshots and server errors from every failed run.
- Find the cause. If it is in the app (a race on a slot, a timeout, a callback that arrives late), fix the app. If it is only in the test (fixed sleeps, shared test data, tests that depend on order), fix the test.
- Add one test where two users book the same slot at the same moment. Exactly one should succeed.
- Don't add automatic retries or skip the test to get a green run. That hides the failure; it doesn't fix it.
Done looks like: a written cause, the fix, and the full suite passing a number of consecutive runs you agree on before you start.

**2. Nobody has restored the database backup. Not checked.**
A backup that has never been restored may not work, and you find out on the worst day.
What has to happen: restore the latest backup into a separate database, point a copy of the app at it, and check that recent bookings and accounts are there.
Done looks like: a note with the date, how long the restore took, and the time of the newest record it brought back.

**3. Error alerts go to an old email address. Missing.**
Errors are recorded, but nobody will hear about them, so a launch-day failure stays silent.
What has to happen: send alerts to an address or channel that someone reads, and name the person on duty for launch week.
Done looks like: a deliberate test error in production reaches that person.

**4. Password reset emails land in spam in your tests. Missing; blocks the reset journey.**
A user who can't find the reset email can't get back into their account.
What has to happen: set up SPF, DKIM and DMARC for the sending domain with your DNS and email provider, and send from that domain. If booking confirmations go out through the same sender, check them too; they are likely affected.
Done looks like: reset and confirmation emails reach the inbox of a Gmail and an Outlook test account, and the headers show pass for SPF, DKIM and DMARC.

**5. Unit tests pass. Reported by you; I haven't seen the output.**
They don't cover the gap above. The failing test is the one that runs a whole booking.

## What the deadline can change

If items 1, 3 and 4 are done and shown by Monday, and the restore in item 2 has been run, launch on these points.

If only the restore is left, launch with that as a condition: a named person and a date this week.

If the booking failure is not explained by Monday, don't open self-service booking to the public. Two ways to keep the date:
- Launch the site, but take bookings by hand (a form or an email you confirm yourself) until the fix lands.
- Launch to a small invited group, and check every booking against the calendar each day, with someone on call.

Either way, items 3 and 4 still have to be done before anyone signs up.
