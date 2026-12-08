## Decision

Not ready. Do not launch to everyone on Monday as things stand.

Two findings block a journey: bookings fail about one run in five, and password reset emails land in spam. Three more are gaps you would meet with no warning: nobody has restored the backup, alerts go to an address nobody reads, and the unit test result is not something I have seen. The date can still hold, but only if the work below is done first, or if the launch is cut down as described at the end.

## Where each item stands

I have seen none of this myself. These states follow from what you told me.

| Item | State | Why it matters |
|---|---|---|
| Unit tests pass | Not checked | You reported it. I have not seen the output, and unit tests do not cover the booking journey end to end. |
| End-to-end booking test fails one run in five | Missing | Booking is your core journey. A failure that comes and goes in a booking flow can be a real bug, such as a race, a double booking or a slow save, not only a bad test. |
| Backup never restored | Missing | A backup that has not been restored is a hope. You may not be able to recover. |
| Error alerts go to an old address | Missing | If the app breaks on Monday, you will hear about it from customers. |
| Password reset emails land in spam | Missing | A user who forgets a password and never gets the email cannot get back in. This blocks a journey. |

## What has to happen

1. **Find the cause of the failing booking test.** Run it repeatedly and read the failures. Decide whether the app or the test is wrong, and write the cause in one sentence. Do not add retries or re-run until it is green; that hides the problem. Done looks like 20 passes in a row after the fix. At a one-in-five failure rate, 20 straight passes by luck would happen about once in a hundred tries, so that is real evidence. If the cause was in the app, add a test that would have caught it.
2. **Fix reset email delivery, and test it on the real sending domain, not only in your tests.** Check that SPF, DKIM and DMARC are published for the domain that sends the mail. Done looks like a reset message sent to Gmail, Outlook and one other provider, the headers showing all three as pass, the message in the inbox each time, the link working once, and the used or expired link refused.
3. **Point the alerts at an address a person reads**, such as a shared inbox or a team chat channel. Then cause a deliberate error in production. Done looks like the alert arriving within minutes at someone who will be on watch on Monday. Name that person.
4. **Restore the backup into a separate database, never over production.** Check the booking row counts, open a booking you know, and write down how long the restore took. Done looks like a restore that worked, was checked, and has a time on it. This takes hours, not days.
5. **Run the proof on the exact commit that ships.** Unit tests, the build, and the booking journey by hand with at least one failure: a taken slot, a wrong password. Request another user's booking and confirm you are refused. Keep the output.

## If the date cannot move

The founder can fix the date. Pressure from the date changes the conditions, not the state of a check, so a check that is still open stays marked as open.

Set a go or no-go for Sunday:

- **Items 1 and 2 closed with evidence:** launch Monday. The verdict is ready with conditions, and the conditions are items 3 and 4 if they are not yet done. Do them anyway. They take little time.
- **Item 1 or 2 still open:** do not open Monday to everyone. If the date has to hold, launch to a small invited group who are told what is new, with a support address on the log-in page and a named person who resets passwords by hand and watches bookings. Review the bookings by hand each day. List the open items to the founder in writing, with what each could cost: bookings that fail or collide, users locked out, and no recovery if the database is lost. Open the doors fully only once items 1 and 2 pass.
