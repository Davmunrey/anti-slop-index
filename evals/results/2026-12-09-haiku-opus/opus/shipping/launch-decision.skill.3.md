## Decision

Not in the current state. Two open items can stop users from finishing a journey: booking, which is the core of the app, and password reset. Launch on Monday only if items 1 and 2 below are closed by Sunday night. Then the app is ready with conditions, and the conditions are items 3 and 4.

The fixed date changes what has to be done before Monday. It does not change the state of any item on this list.

## Where each item stands

| Item | State | Blocks launch? |
|---|---|---|
| Unit tests pass | Verified by your team; I have not seen the run | No |
| End-to-end booking test fails about 1 run in 5 | Not checked: the cause is unknown | Yes. Until you know why, you cannot rule out that some real bookings fail too. |
| Password reset emails land in spam | Missing | Yes. A user who forgets their password cannot get back in. |
| Error alerts go to an old email address | Missing | No, but without it a failing booking on launch day goes unseen. Ten minutes to fix. |
| Database backup never restored | Not checked | No, but if the backup does not restore, every booking since the last good copy is gone. |

## What has to happen

**1. Find the cause of the booking test failure (blocks launch).**
Run the end-to-end test in a loop, for example 30 times, and keep the trace, screenshots and server logs for every failing run. Then decide where the failure is:
- In the app: a server error, a slot booked twice, a payment or confirmation step timing out, a double submit. Fix it.
- In the test only: a click before the page is ready, or test runs sharing data. Fix the test, and keep the trace that shows the app behaved correctly.

While you are there, have two users book the same slot at the same moment. One of them must be refused. A race in that step is a common cause of a test that fails one run in N.

Do not mark the test as flaky, add automatic retries or skip it to get a green run.
Done when: the cause is written down, the fix is merged, and the test passes every time across a number of consecutive runs you choose before you start (30 is reasonable).

**2. Get password reset emails into the inbox (blocks launch).**
Set up SPF, DKIM and DMARC for the sending domain as your email provider describes, send from your own domain rather than a shared or free address, and keep the email short with one link to your own domain. DNS changes can take hours to spread, so start today.
Done when: reset emails sent to new Gmail and Outlook addresses land in the inbox, their headers show `spf=pass`, `dkim=pass` and `dmarc=pass`, and the link works once and then expires.

**3. Send error alerts to someone who will read them (condition, do it today).**
Point the alerts at an address or channel the on-call person watches on launch day. Then raise a test error in production.
Done when: a named person has received the test alert.

**4. Restore the backup once (condition).**
Restore the latest backup into a separate database, never over production. Check that recent users and bookings are there, and note how long the restore took.
Done when: you have queried the restored copy, found the latest booking, and written down the restore time.
If this cannot happen before Monday, take a fresh backup on Monday morning and do the restore in launch week. That is the condition you are accepting.

## If item 1 or 2 is still open on Sunday night

The date can hold only if the launch gets smaller. Say it to the founder in these words: the date stays, the scope shrinks, and the open items stay open.
- Booking cause still unknown: do not open booking to the public. Launch to a small invited group you can contact, and check each booking against the database by hand for the first days.
- Reset emails still in spam: add "check your spam folder" to the reset screen, give a support address, and have someone ready on launch day to reset accounts by hand.

Neither step closes the item. Record both as open in the launch notes.

## Not in your status, so not checked

Your status does not cover these. If any has not been tested, it belongs on the list above:
- One user requesting another user's booking by changing the ID in the URL or request, and being refused.
- Two users booking the same slot (see item 1).
- Payments, if you take them: a failed card, a refund, a double charge.
- Limits on sign-in and password reset attempts.
- 404 and 500 pages that show no stack trace, with debug mode off.
- No secret keys in the browser bundle.
