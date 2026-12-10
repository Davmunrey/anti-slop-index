**Decision: do not launch on Monday on the current evidence.** The date can stay, but the launch has to meet the conditions below. Date pressure changes what you list as conditions. It does not change the state of a check.

**Why**

- **Password reset emails land in spam.** A user who forgets a password cannot get back in. This blocks a core journey, and it is the one item most likely to produce support tickets on day one.
- **The end-to-end booking test fails about one run in five.** This is the test for the main journey. A one-in-five failure rate in production means roughly one booking in five fails if the cause is the app, and you cannot yet tell whether the cause is the app or the test.
- **The database backup has never been restored.** A backup you have not restored is a hope, not a backup. This is a data-loss risk.
- **Error alerts go to an old address.** Failures will happen and nobody will be told.

Unit tests passing does not cover any of the four.

**What has to happen before Monday**

1. Password reset. Fix sending so the emails reach the inbox: SPF, DKIM and DMARC on the sending domain (owner step, with the DNS changes), then send a test reset to a Gmail and an Outlook address and confirm both arrive in the inbox. Done when the test emails are in the inbox, with the evidence saved.
2. Booking test. Run the test 20 times on the same build and record the failures. For each failure, find whether the cause is the app or the test. If the app, fix it and run 20 times again with no failures. If the test, fix the test and say so. Done when 20 runs in a row pass on the final build.
3. Backup restore. Restore the latest backup to a separate database, run the app against it, and check that a known booking is there. Record the time it took. Done when the restore is recorded with a successful check.
4. Alerts. Change the error tracker's alert address to the current on-call address, then trigger a test error and confirm the message arrives. Done when the test alert is received.

**Owner decisions needed**

- Whether to launch Monday to a limited group (for example, invited users only) if item 1 is still not done by Sunday. A limited launch does not clear the blocker for the public. Password reset must work before any real user can rely on it.
- Who gets the alerts after launch, and who answers them over the first week.

**What I could not check from here:** the DNS records, the inbox placement, the backup contents, and the alert routing. Each needs the owner or a person with access to those systems to confirm it.

**Verdict: not ready.** It becomes ready with conditions once items 1 to 4 are done and verified. If the founder keeps Monday, the conditions above are the minimum to put in front of them.
