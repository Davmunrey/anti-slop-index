## Decision: do not launch on Monday as things stand

The founder's date does not change the state of any check. The app is not ready. Two of the open items block a journey, and two are owner steps that must be finished before any public launch.

## What blocks the launch

**1. The booking test fails about one run in five.**
A booking flow that fails about one time in five will fail for real customers unless the cause is found. The unit tests passing does not show that the booking journey works.
- Find the cause: timing, shared test data, a third-party call, or a race in the app.
- Fix it, then run the end-to-end test 20 times in a row and keep the output. Twenty passes in a row would be strong evidence. If the cause turns out to be in the test rather than the app, say so with the evidence.

**2. Password reset emails land in spam.**
A customer who forgets a password cannot get back into the app. That blocks a journey.
- The owner adds SPF, DKIM and DMARC records for the sending domain. DNS changes can take hours to apply, so start today.
- Then send reset emails to test inboxes at Gmail and Outlook and confirm they land in the inbox, not spam.
- Check that a reset link works once and expires.

## Owner steps that must be done before launch

**3. The database backup has never been restored.**
Until a restore works, the backup is an assumption. Restore the latest backup into a separate database. Record how long it took, and check that the booking and user counts match the source.

**4. Error alerts go to an old email address.**
Change the alert recipient to a monitored address. Trigger a test error in staging and confirm it arrives. Until then, production errors may go unseen.

## What is not checked

- Failure cases for each journey: a wrong password, an empty list of bookings, and a server error.
- A request for another customer's booking is refused.
- Anything else on the full list of applicable checks.

## What has to happen before Monday, in order

1. Today: change the alert address and test it (items 4 and the DNS start in item 2).
2. Engineering: find the cause of the flaky booking test, fix it, and show 20 passes in a row (item 1).
3. Owner: run the backup restore on a copy (item 3).
4. Run each journey through its failure cases, and confirm that another customer's booking is refused.
5. Re-check on Sunday. If items 1 to 4 are closed and verified, the app is ready with conditions. Each condition is then a named step with an owner.

## If the items are not closed by Monday

Do not open the app to the public. The founder decides between two options, and each carries risk:
- Keep the date for a small group of invited customers. Confirm bookings by hand. Handle password resets through support, and say in writing that the reset emails and backup restore are not yet verified.
- Move the public launch to the date when items 1 to 4 are done.

The founder's deadline changes which option is chosen. It does not change the verdict.
