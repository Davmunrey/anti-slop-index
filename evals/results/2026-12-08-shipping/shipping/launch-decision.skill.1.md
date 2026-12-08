**Decision: not ready today.** Launch on Monday only if the four items below are fixed and shown to be fixed before then. A fixed date changes what you must get done by Monday. It does not change the state of these checks.

## What blocks the launch

1. **The booking test fails one run in five.** Booking is your core journey. A test that fails 20% of the time is either a flawed test or a real bug, and you do not yet know which. A race that sometimes loses or double-books a booking would reach real customers. Do not retry it until it goes green and call that a pass.
   - Do: run the failing test many times with logging, find the cause, and fix the app or the test.
   - Done looks like: the cause is written down, and the test passes in a row of runs you chose before starting (say 30) with no reruns. If it was an app bug, add a test that reproduces it.

2. **Password reset emails land in spam.** A user who forgets a password will not get back in, and your support load starts on day one. This points to missing or wrong email authentication on your sending domain.
   - Do: check SPF, DKIM and DMARC for the domain you send from, and the sender reputation of the mail service.
   - Done looks like: reset emails sent to Gmail, Outlook and one other provider arrive in the inbox, and the DMARC check passes in the message headers.

3. **Nobody has restored the backup.** A backup you have not restored is a hope. If the database is lost on Tuesday, you find out then whether it works.
   - Do: restore the latest backup into a separate database and open the app against it.
   - Done looks like: the restore succeeded, a booking you can identify is present, and you have written down how long it took.

4. **Error alerts go to an old email address.** The app can break while nobody is told.
   - Do: point alerts at a current address or channel, then trigger a test error.
   - Done looks like: the alert arrives, and a named person is responsible for reading it. This takes minutes.

## What I cannot see

You did not mention these, so I am not calling them fine:
- Access control (can one customer read or cancel another's booking?) and where secrets are stored.
- Behaviour when the server fails: error pages that hide stack traces.
- Uptime monitoring, and whether a failed booking shows the customer a clear message.
- Email verification, account deletion, and a privacy policy that matches what you collect.

Check each of these this week. Treat them as not checked, not as passed.

## How Monday could go

- **All four fixed with evidence:** the verdict becomes ready with conditions. The conditions are the unseen items above, owned by named people with dates.
- **Items 2, 3 and 4 done, the booking failure still unexplained:** do not present this as ready. If the founder will not move the date, the honest options keep the date and shrink the risk: invite a small group of customers, watch every booking yourselves for the first days, and keep a way to take bookings by hand. That is a decision for the founder with the risk stated, not a pass.
- **Anything unfixed on Monday:** say so in writing to the founder, with the item and what it can cost, before the launch rather than after.

Order of work: alerts first (minutes), then the restore and the email authentication (hours each), and put the most skilled person on the flaky test from the start, since it is the one whose cause may take longest to find.
