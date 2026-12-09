## Decision

**Not ready to launch as things stand.** Booking is the product, and its end-to-end test fails about one run in five. Until you know why, you cannot rule out that about one real booking in five fails too.

Monday can hold only if that failure is explained and fixed before then. The other three problems are owner tasks, and each one has to be finished before go-live. If they all are, the state becomes ready with conditions.

The fixed date changes what has to happen by Monday. It does not change the state of any check.

## Where each check stands

| Check | State | Evidence or reason |
|---|---|---|
| Unit tests | Verified by your team | You report that they pass. I have not seen the output, so keep it with the release. |
| Booking journey, end to end | Missing | It fails about 1 run in 5, and the cause is unknown. This blocks the main journey. |
| Database restore | Not checked | No one has run a restore, so the backup is unproven. |
| Errors reach a person | Missing | Alerts go to an old email address. |
| Password reset email delivery | Missing | In your tests the emails land in spam. |

## What has to happen before Monday

**1. Explain and fix the booking test failure. This one blocks launch.**
- Run the test many times. For each failing run, keep the trace, the screenshots and the server logs, and compare them with a passing run.
- Look first at the usual causes in booking flows:
  - two requests taking the same slot;
  - a slow outside call, such as payment, calendar or email, timing out;
  - dates and time zones near midnight or a daylight-saving change;
  - test data shared between runs.
- If the app is at fault, fix it and add a test that reproduces the bug. If the test is at fault, fix the test. Adding retries or longer waits does not count, because that hides the problem.
- Done looks like this: the cause is written down, the fix is merged, and the test passes 20 runs in a row. If the failure rate were still one in five, 20 straight passes would happen by luck only about 1% of the time.

**2. Restore the backup (owner).**
- Restore the latest backup into a separate database. Check that recent users and bookings are there, and that the app starts against it.
- Done looks like this: the restore finished, the data checked out, and the steps and the time it took are written down.

**3. Point error alerts at people who read them (owner).**
- Send alerts to a shared address or channel that at least two people watch during launch week.
- Done looks like this: you trigger a test error in production and someone confirms they received it.

**4. Get password reset emails into the inbox (owner).**
- Check SPF, DKIM and DMARC for the sending domain. Send from an address on that authenticated domain, not a free mailbox. Include a plain-text part, and avoid link shorteners.
- Done looks like this: a reset email reaches the inbox at Gmail and at Outlook, and its headers show SPF and DKIM passing.
- If this is not done by Monday, add "check your spam folder" to the reset screen, and give support a way to reset a password by hand.

## If Monday arrives and item 1 is not done

The state is still **not ready**, and launching would be a business decision made against it. If the founder takes that decision, these steps limit the harm:

- Open booking to a smaller group first, such as an invite list.
- Have someone check every booking against the database the same day and contact anyone whose booking failed.
- Watch errors live, which needs item 3, and keep a rollback ready.

## Not in your status, so not checked

Each of these needs evidence before Monday. The first two can expose data or double-book, so check them first.

- A signed-in user who requests another user's booking by ID is refused.
- Two people booking the same slot at the same moment get one success and one clear failure.
- No secret keys are in the browser bundle.
- Sign-in and password reset are rate-limited.
- The 404 and 500 pages show no stack trace, and debug mode is off.
- An uptime check alerts a person.
- DNS and certificates are correct on the production domain.
- If bookings take payment, a declined card in test mode shows the user an error and creates no booking.
