## Decision

**Launch on Monday only if two things are true by a go/no-go check the day before: you know why the booking test fails and have fixed it, and you have restored a backup successfully.** The alert email and the spam problem are quick fixes. They must be done, but they do not threaten the date.

If the booking failure turns out to be a real bug you cannot fix by Sunday, keep the Monday date but do not open bookings to everyone. Launch to a small group and check every booking by hand. Tell the founder about this fallback now, not on Sunday night.

## Why

Of the four problems, only one can break the product: the end-to-end booking test fails one run in five. Either the test is flaky or the booking flow has an intermittent bug, such as a race condition, a double booking or a timeout. Until you know which, you do not know whether one real booking in five will fail. For a booking app, that is the product.

The untested backup is the second risk. A backup nobody has restored might not work. Launch week is when a bad migration or an accidental delete is most likely, and without a working restore that data loss would be permanent.

## What has to happen

**1. Find out why the booking test fails. Start today; this is the deciding item.**
- Put one engineer on it full time.
- Run the test 50 to 100 times and capture logs, screenshots and traces for every failure.
- Check whether failed runs leave bad data behind: half-created bookings, double bookings, or a charge with no booking.
- If the cause is the test (timing, waits, shared test data), fix the test and show 50 consecutive passes.
- If the cause is the app, fix it and show 50 consecutive passes. If you cannot fix it by Sunday, use the fallback above.

**2. Restore the backup. Today or tomorrow; a few hours.**
- Restore the latest backup into a separate environment, not production.
- Start the app against it and check that recent users and bookings are there.
- Write down how long the restore took and how much data a restore would lose. Confirm the backups run automatically and how often.
- Write the restore steps where the team can find them.
- If the restore fails, fixing the backup is a launch blocker.

**3. Fix the error alerts. 30 minutes.**
- Send alerts to an address or team channel that someone reads, and name who is on call for launch week.
- Trigger a test error in production and confirm a person receives the alert.

**4. Get password reset emails out of spam. Start today; DNS changes take time.**
- Send from your own domain through a transactional email provider.
- Set up SPF, DKIM and DMARC records for that domain.
- Test delivery to Gmail and Outlook addresses, and check a spam score with a tool such as mail-tester.
- If the emails still land in spam on Monday: add "check your spam folder" to the reset page, and give users a support contact who can reset passwords by hand. This item alone is not a reason to delay.

**5. Freeze everything else.**
- From now until launch, merge only these fixes. No new features.

## Go/no-go check, the day before launch

| Item | Required for full launch |
|---|---|
| Booking test: cause known and fixed, 50 consecutive passes | Yes |
| Backup restored and data checked | Yes |
| Test alert received by a person | Yes |
| Reset email arrives in the Gmail and Outlook inbox | No, the workaround is acceptable |

## Launch day

- Have someone watching errors and new bookings for the first several hours.
- For the first few days, check bookings against confirmations and payments every day.
- Be able to roll back to the previous version, and be able to pause new bookings with a maintenance message without taking the whole site down.
