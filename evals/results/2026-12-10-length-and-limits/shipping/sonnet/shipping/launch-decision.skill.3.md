**Decision: not ready to launch as things stand. It can become ready with conditions by Monday if the four items below are done and show their evidence. The date can hold; the status of the checks cannot be argued with.**

Scope I assumed: a booking app with accounts, real customers booking and resetting passwords, and a production database. I have not seen your code or your environment, so this rests only on the status you gave me.

**Why it is not ready today**

| Check | State | Why |
|---|---|---|
| Unit tests | Verified, by your report | Passing unit tests do not cover the booking journey. |
| End-to-end booking test | Missing: blocks a journey | It fails about one run in five. Until you know why, you cannot tell a test problem from a real bug in the one thing customers come to do, such as a double booking or a lost one. |
| Password reset emails | Missing: blocks a journey | Landing in spam means many users will never see the link. In effect, reset is broken. |
| Error alerts | Missing | Errors go to an address nobody reads. You would launch blind. |
| Database restore | Not checked | A backup nobody has restored is not a backup. |

**What has to happen before Monday**

1. Find the cause of the flaky booking test. Run it repeatedly and look at the failures. Two outcomes:
   - The cause is in the test (timing, shared data, a clock): fix the test and show a run of consecutive passes. Done looks like: the run count and the pass count written down, as you measured them.
   - The cause is in the app (a race, a double booking, a timeout): this is a bug in the main journey. Fix it and add a test that catches it. If it is not fixed by Monday, do not open bookings to the public.
2. Fix password reset delivery. Set up SPF, DKIM and DMARC on the sending domain and send from that domain, not a shared address. Then send a reset to real Gmail, Outlook and Yahoo inboxes. Done looks like: each lands in the inbox, and the reset link works and expires.
3. Point error alerts at someone who will read them. Trigger a test error in production-like settings and see the alert arrive at a named person, with a second person as backup. Done looks like: the alert in a real inbox or channel.
4. Run the restore. Restore the latest backup into a scratch database, then check that bookings and users are in it, and note how long it took. Done looks like: a written record of the date, the time taken and what you checked.

Items 1 and 2 close checks that block journeys. Items 3 and 4 are the owner steps that would remain, and the app can launch with them listed as conditions only if they are done or have a named owner and a day.

**If Monday arrives and something is not done**

The founder can choose to launch anyway. That is a business risk the founder takes with the facts in front of them, and it is not a passing check. The honest options are:
- Launch to a small group, such as invited customers, until items 1 and 2 are done, so a reset failure or a lost booking affects few people.
- Or keep the date for the public page and hold bookings open only once item 1 passes.

Whichever you pick, write down which checks were open on launch day and who is watching the errors by hand until the alerts work.

**What I did not check:** your code, your tests, your sender setup, your backup tool. I report only what you told me. I am not giving any pass rate or failure number beyond your "about one in five".
