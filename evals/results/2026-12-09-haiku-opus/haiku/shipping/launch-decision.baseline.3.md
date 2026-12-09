**Decision: do not launch on Monday as things stand.** Four items are open, and one of them (the backup you have never restored) could mean permanent loss of customer bookings. The date can stay if all four are closed and checked before Monday. If they are not, the choice is between a later date and a narrower launch. A full public launch with these open is the wrong option.

**What has to happen first, in priority order:**

1. **Restore the database backup (about one day).** Restore the latest backup to a separate copy, point a test build at it, and confirm bookings and users are all there. Time the restore and write the steps down. Until this is done, you do not know whether you can recover from a bad release, so this comes first.

2. **Find the cause of the booking test failure (one to two days).** A test that fails one run in five on the core booking path is a product question until proven otherwise. If the cause is a race in availability or a timing problem, real users will hit it. Do not mark the test as skipped to get through Monday. If the root cause cannot be found in time, that is a reason to narrow the launch.

3. **Fix the error alerts (hours).** Point the alerts at the people who are on call now, and send a test alert. Confirm that the right person received it. Name one owner who responds to alerts during launch week. Right now, production errors may go unseen.

4. **Fix password reset email delivery (one day).** Check SPF, DKIM and DMARC for the sending domain, and send a test reset to Gmail, Outlook and Yahoo inboxes. Use a transactional email service if you are not already. Users who cannot reset their password are locked out, and that is a support load on day one.

**Decision rule for Monday:** if items 1 to 4 are closed and each has been verified by someone other than the person who fixed it, launch on Monday. Also write a rollback plan: who can roll back, how long it takes, and what happens to bookings made during the rollback.

**If they are not closed by Sunday evening:** the founder can keep the date with a limited launch. Invite-only or a named list of early customers, no paid marketing, and someone watching errors and support messages in real time. That keeps the date and limits what can go wrong. A public launch on Monday with these four items open should not go ahead.

Tell the founder plainly: the three things that cannot be waived are the restore test, the booking failure, and alerts that reach someone. The password reset problem can be handled with a limited launch if it is not fixed in time.
