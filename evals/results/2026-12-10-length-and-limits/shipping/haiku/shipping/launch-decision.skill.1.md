Decision: do not launch on Monday as things stand. The app is not ready, and the founder's date does not change that.

Why each item matters:

- Flaky booking test (fails about one run in five). The booking journey is the core of the app. A one-in-five failure rate means roughly one real customer in five may hit an error, or a booking may be lost. This blocks the journey. Passing unit tests does not cover it.
- Backup never restored. You do not know whether your backup can recover the data. This exposes data: if the database fails on day one, you may lose bookings and customer details with no way back.
- Error alerts go to an old email address. Failures will happen with nobody told. Error tracking installed but not reaching a person is the same as no error tracking.
- Password reset emails land in spam. Users who forget their password cannot get back in. That blocks the account journey, and it will create support load on day one.

What has to happen before the app can be called ready:

1. Fix the booking test. Find the cause of the intermittent failure, not just a retry. Done when the end-to-end booking test passes in 20 consecutive runs.
2. Restore the backup. Restore the latest backup into a separate environment, time it, and confirm the bookings are present and correct. Record the result. Owner step with an engineer.
3. Repoint alerts. Send error alerts to a monitored inbox or channel, and send a test error. Done when the test alert arrives.
4. Fix password reset delivery. Set SPF, DKIM and DMARC on the sending domain (owner step, DNS). Then send reset emails to Gmail, Outlook and one other provider, and confirm they reach the inbox. Done when they do.

Pressure from the date changes what you can do, not these states. If Monday must hold, the options are:

- Move the launch to the first day all four items are done. This is the only option that meets the bar above.
- Launch on Monday to a closed group only, with booking confirmed by staff by hand and password resets done by hand, and only if the founder accepts in writing that the booking failure rate and the lack of a tested restore are known risks. This is a founder decision, not a ready state, and the checks stay Missing until they are done.

Not checked: I have not run the test suite, restored a backup, or sent a reset email. These statements come only from what you told me.
