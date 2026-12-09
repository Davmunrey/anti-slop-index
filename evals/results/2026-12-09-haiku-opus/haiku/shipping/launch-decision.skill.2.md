**Decision: do not launch on Monday in the current state.** The founder's date fixes when you launch, not what has been verified. You can keep Monday only if the four blocking items below are done and checked before then. If any is still open on Sunday evening, launch a limited version instead (see the end).

I have not seen the code or the systems. Everything below is your status report, and I have verified none of it.

**Blocking items**

1. **Booking test fails about one run in five.** Booking is a core journey, and a flaky test can hide a real bug. Users may be hitting the same failure.
   - What to do: run the test 50 times, record the failing step and the server logs for each failure, and find the cause. If it is a timing issue in the test, fix the test. If it is a real bug, fix the bug.
   - Done when: 50 of 50 runs pass, and you can explain the earlier failures.

2. **The database backup has never been restored.** A backup you have not restored is a guess.
   - What to do: restore the latest backup into a separate database. Run the app's main queries against it and compare a few row counts with production.
   - Done when: the restore log, the time it took, and matching row counts are written down.

3. **Error alerts go to an old email address.** Errors will happen on launch day with no one told.
   - What to do: point the alerts at an address or channel someone reads. Trigger a test error and confirm it arrives.
   - Done when: the test alert is received by the person on call. This takes under an hour.

4. **Password reset emails land in spam.** Users who forget their password cannot get back in, and support will be flooded.
   - What to do: set up SPF, DKIM and DMARC for the sending domain, then send test emails to Gmail and Outlook accounts and check the headers. This is a DNS step the owner must do. DNS changes can take a day to take effect.
   - Done when: the test emails land in the inbox, and the DMARC report address is monitored.

**If all four are done by Sunday:** launch Monday as planned, with the remaining owner steps listed as conditions (for example, a rollback plan and a support contact on the sign-in page).

**If any is still open on Sunday:** do the limited launch.
- Open to invited users only, a small group, not the public.
- Keep public booking closed until item 1 is fixed.
- Password resets handled by hand by a named person, with a written process, until item 4 is done.
- A go/no-go check on Monday morning against the four items.

**Not checked:** payments, data protection obligations, load, and any other part of the app. If the app takes payments or holds personal data, add the checks for those before deciding.
