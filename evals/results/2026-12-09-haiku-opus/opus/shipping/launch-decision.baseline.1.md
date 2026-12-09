## Decision

**Not in the current state. Keep Monday, but make it conditional.** Three of the four problems are cheap to fix before Monday. The fourth, the failing booking test, is an unknown in your core flow, and you have to explain it before you open bookings to the public. Hold a go/no-go call the day before launch against the criteria below. If the booking failure is still unexplained at that call, launch Monday with less scope instead of a full public launch.

The date can stay fixed if the scope can move.

## What has to happen, in priority order

### 1. Explain the booking test failure (blocker, start today)
Booking is the product. Failing one run in five means one of two things:
- **The test is flaky**: timing, shared test data, or a brittle selector. That's annoying but not a launch risk.
- **The product is flaky**: a race condition, a double booking, a payment or confirmation that doesn't complete, or a timeout. Real users will hit that, probably more often under real load.

You don't know which one you have yet. That is the problem.

What to do:
- Run the test 30 to 50 times and capture logs, screenshots and server errors for every failure.
- Find where it fails and why. Don't add retries or skip the test to get a green run.
- If it's a product bug, fix it and re-run until you get 30 or more passes in a row.
- If it's the test, fix the test and get the same clean streak.

### 2. Restore the backup once (blocker, half a day)
A backup that has never been restored doesn't count as a backup.
- Restore the latest backup into a separate database, not production.
- Point a copy of the app at it and check that bookings, users and recent data are there.
- Write down the steps and how long the restore took. That number is your real recovery time.
- Confirm backups run automatically and how long they're kept.

### 3. Fix the error alert address (blocker, 15 minutes)
- Send alerts to a current shared address or a team chat channel that someone will watch on launch day.
- Trigger a test error in production and confirm a named person actually receives the alert.

### 4. Get password reset emails out of spam (should fix; a fallback is acceptable)
If reset emails land in spam, your booking confirmations probably do too. Check both.
- Send from your own domain through a transactional email provider.
- Set up SPF, DKIM and DMARC for that domain.
- Test delivery to Gmail, Outlook and iCloud inboxes.
- If it's not solved by Monday: add "check your spam folder" to the reset and booking screens, and give users a visible support contact so someone can help them by hand.

## Go/no-go criteria for the day before launch

Launch fully on Monday only if all of these are true:
- [ ] The booking test failure has a known cause, and it's fixed with a clean run streak.
- [ ] One backup restore has been completed and documented.
- [ ] A test alert has reached the on-call person.
- [ ] Reset and confirmation emails reach the inbox at major providers, or the fallback is in place.

If only the booking item fails, launch Monday in a reduced form. Options, from least to most cautious:
1. **Limited launch**: invite-only or a small audience, with someone checking every booking by hand against the database.
2. **Booking requests**: users submit a request and staff confirm it manually until the bug is fixed.
3. **Announce Monday, open booking later**: the launch, site and waitlist go live Monday, and bookings open when the fix lands.

If the restore or the alerts aren't done, don't launch. Each is a few hours of work, so there's no reason for either to miss.

## Launch day
- Name one person on call who watches error tracking and the booking table.
- Take a fresh backup right before going live.
- Know how to roll back the deploy. Have a way to switch booking off or show a maintenance message without a redeploy.
- Show a support contact in the app.
- For the first days, compare bookings in the database with the confirmation emails sent, to catch silent failures.

## Telling the founder
Put it in writing in a few lines: "We can launch Monday. Three of the four items are about a day of work and will be done. The booking test failure is an unknown. If it turns out to be a real bug that we can't fix by [day], we recommend launching Monday with [option 1/2/3] rather than fully public, because we don't yet know how many real bookings would fail." The founder keeps the date, and the trade-off is a decision they make knowingly.
