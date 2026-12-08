## Decision

**Not ready today.** Two of the five items stop a journey that real users must complete, and the other three leave you blind or unprotected when something fails. The date can still hold if the four fixes below are done and shown to be done before Monday. If they are not, the founder is choosing to launch with known risks. That is the founder's call to make. It does not make the checks pass.

I am working only from your status list. I have not seen the code, so I say nothing about access control, secrets, input handling or the other checks. They are **not checked**.

## The five items

| Item | State | Why it matters |
|---|---|---|
| Unit tests pass | Verified, by your report | Does not cover the booking journey end to end. |
| End-to-end booking test fails about one run in five | **Missing: blocks a journey** | Booking is the product. A test that fails one run in five is either a real race or timing bug that will hit users, or a bad test. You do not know which, and until you do, treat it as the first. Double bookings are the typical result. |
| Password reset emails land in spam | **Missing: blocks a journey** | Users who forget a password and never see the email are locked out. Spam placement usually means the sending domain lacks SPF, DKIM or DMARC. |
| Error tracking alerts go to an old address | **Missing** | The first production errors will happen and nobody will be told. This is a configuration change, not a build. |
| Nobody has restored the backup | **Not checked** | A backup that has never been restored is not yet a backup. It is an owner step, and you can finish it in an afternoon. |

## What has to happen before Monday

Do these in this order. Each one has a pass condition, so nobody has to argue about whether it is done.

1. **Find the cause of the booking failure.** Run the test repeatedly and keep the failing output. Decide if the cause is the app (for example, two requests taking the same slot) or the test (for example, waiting on a fixed delay). Fix it. Done looks like: a run of consecutive passes that you agree on in advance and record, plus one deliberate failure case such as booking a taken slot, which must be refused. If the cause is in the app and cannot be fixed by Monday, the booking journey is not ready, and no other item changes that.
2. **Fix the alerts.** Change the destination to an address someone reads daily, preferably a shared one. Done looks like: you trigger a test error in production and a person receives it.
3. **Fix the email delivery.** Set up SPF, DKIM and DMARC for the domain that sends the mail. Done looks like: the headers on a received test message show all three passing, and reset emails reach the inbox at Gmail and Outlook, not spam. Then click the link in the email and complete a reset, so you know the journey works and not only the delivery.
4. **Restore the backup.** Restore the latest backup into a separate, empty database, never over production. Done looks like: the restore completes, row counts for the main tables match, and someone writes down how long it took and the steps.

## If it is Monday and an item is still open

The state of the check stays the same. What changes is the list of conditions you put on the launch, and the founder signs those. For example:
- Booking still flaky: not ready. A limited launch to a small invited group, with a person watching bookings, is a different decision with different risk. Say so openly and name who is watching.
- Email still in spam: tell users up front to check spam, and have a named person reset passwords by hand until it is fixed. This is a stopgap, not a pass.
- Backup not restored: launch only with the restore scheduled for a named day, and accept that data loss before then may not be recoverable.

## Verdict

**Not ready** while the booking test is unexplained and password reset does not reach inboxes. It becomes **ready with conditions** once items 1 to 3 are done and the restore is scheduled. It becomes **ready** only when all four have passed and the checks I could not see are verified too.
