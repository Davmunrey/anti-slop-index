## Decision

**Not in the current state. Yes on Monday if the four items below are closed by a go/no-go check on Sunday.**

Three of the four are a day's work or less. The failing booking test is the one that decides it: booking is the product, and right now nobody knows whether one booking in five fails for real users or only in the test. If that is still unexplained on Sunday, keep the date but make Monday a limited launch (invited users, no announcement) rather than a public one.

## What has to happen

### 1. Explain the booking test failure (start today; it is the critical path)

- Run the end-to-end booking test 50 times or more. For every failure, keep the test log, a screenshot or trace, and the server logs from the same moment.
- Decide which side is broken:
  - **The test** (timing, waits, selectors, shared test data): fix it. Then have a person make at least 10 real bookings by hand in a production-like environment.
  - **The app** (race condition, double booking, timeout, failing call to a calendar or payment service): this is a launch blocker. Fix it and require 50 green runs in a row.
- Do not mark the test as "known flaky" and move on without knowing which of the two it is.

### 2. Restore the backup once (by Friday)

- Restore the latest backup into a separate database, point a copy of the app at it, and check that recent users and bookings are there.
- Time the restore and write the steps down where the on-call person can find them.
- Confirm backups run on a schedule, how long they are kept, and who has access during launch week.

Until this is done, you do not know whether you can recover customer bookings after a bad migration or a deleted table.

### 3. Fix the error alerts (15 minutes, today)

- Send alerts to an address or channel the team watches, plus the on-call person's phone.
- Trigger a test error in production and confirm a person actually receives it.
- Add an alert for failed bookings specifically.

### 4. Get password reset emails out of spam (today, because DNS changes take time)

- Send from your own domain through a transactional email provider.
- Set up SPF, DKIM and DMARC for that domain, and make sure the From address matches it.
- Keep the email short and plain, with no link shorteners. Test delivery to Gmail, Outlook and iCloud inboxes.
- Fallback for Monday if it is not fully fixed: a "check your spam folder" line on the reset page, and a way for support to reset a password by hand.

## Go/no-go check on Sunday

Founder, lead developer and whoever is on call. Launch publicly only if all of these are true:

- [ ] The booking failure has a known cause and is fixed, with 50 consecutive green runs.
- [ ] A backup has been restored and checked, and the steps are written down.
- [ ] A test alert reached a real person.
- [ ] Password reset emails reach the inbox in Gmail and Outlook.

If only the booking item is still open: launch Monday to a limited group, with someone checking every booking by hand, and go public once it is fixed.

If the backup restore failed: do not take real customer data until it works.

## Launch day

- One named person on call all day, watching error tracking and new bookings.
- No other deploys that day except fixes.
- A tested way to roll back to the previous version.
- Check the first real bookings by hand: confirmation email sent, calendar slot taken, no duplicates.
- A short message ready for customers in case booking has to be paused.

## For the founder

The date can hold; what can flex is how many people you invite on Monday. A quiet launch on Monday that works is better than a public launch where some bookings may fail, alerts reach nobody and the data cannot be restored.
