**Decision: do not launch on Monday as things stand.** Launch only if the four blocking items below are done and verified before the date. If they cannot be done, the founder should choose a later date or a limited launch (for example invite-only to a small group) rather than a full public launch.

**Why**

- **Flaky end-to-end booking test (fails about 1 run in 5).** A booking is the core transaction. A 20% failure rate means real users will sometimes fail to book, and you cannot tell if the cause is a bug in the app or in the test. Unit tests passing does not cover this path.
- **Backup restore has never been tried.** A backup you have never restored is not a proven backup. If data is lost or corrupted on launch, you may have no working way back.
- **Error alerts go to an old address.** Error tracking is installed, but nobody will see failures on Monday. You will learn about outages from customers.
- **Password reset emails land in spam.** Users who forget their password cannot get back in. This also breaks sign-up confirmation if you use it.

**What has to happen before Monday**

1. **Fix the booking test.** Find the cause of the intermittent failure (race condition, timing, shared test data, or a real bug). Run the test about 50 times in a row on a clean environment and get a pass rate you accept. Do not just retry it until it passes.
2. **Restore the backup to a separate environment.** Time how long it takes, check the data is complete and the app works against it, and write down the steps. Do this once with someone other than the person who set up the backup.
3. **Point error alerts at people who are on call this week.** Send a test error and confirm the alert arrives. Name who responds, and within how long.
4. **Fix email delivery.** Set SPF, DKIM and DMARC for the sending domain, use a transactional email provider, and send test resets to Gmail, Outlook and Yahoo accounts. Confirm they land in the inbox, not spam.

**Also before Monday (lower priority, do if time allows)**

- Write a one-page rollback plan: who decides, how to switch off new bookings, and how to restore.
- Agree a support route for launch day and a named person watching the dashboards.
- Check payments, if any, in live mode with a small real transaction and a refund.

**Why not just launch and fix later?** Three of the four items affect every user on day one (booking, password reset, and the ability to notice problems). The restore item decides whether a mistake is recoverable. These are not polish items, so the date is the thing to move, or the scope should be cut to a small group.

**Message for the founder:** "We can launch Monday only if the booking test is stable, the restore is proven, alerts reach someone, and password reset emails reach inboxes. Today none of those is true. Our recommendation is to launch to a small invite list on Monday and open publicly once those four items pass, or move the date by a few days." Keep the date only if the four items are verified by Sunday evening.
