**Decision: not ready for a full launch on Monday as things stand.** The date can stay only if the two items marked "blocks" below are fixed and shown to be fixed. The founder's deadline changes the plan below. It does not change the state of any check.

I am going only on your five statements. I have not seen the app, so each state below is what your status implies, not something I verified.

| Check | State | Why |
|---|---|---|
| Unit tests | Verified, by your report | They pass. They do not cover the booking journey end to end. |
| End-to-end booking test | Missing, blocks | It fails about one run in five. That is either a bug that will hit customers on the main journey or a test that cannot be trusted. You do not yet know which. |
| Password reset emails | Missing, blocks | If they land in spam, users who forget a password are locked out. In your own tests this already happens. |
| Database backup | Not checked | A backup nobody has restored is not known to work. |
| Error alerts | Missing | They go to an old address, so on Monday nobody will hear about a failure. |

**What has to happen, in this order**

1. **Find the cause of the booking failure (blocks).** Run the test 30 times, keep the logs of the failures, and decide: a race, a slow dependency or bad test data. Done looks like one of two things: the cause is fixed and the test passes 30 runs in a row, or you can show the failure is in the test and not in the app, by booking by hand 10 times with no failure. A retry added to the test hides the problem and is not a fix.
2. **Fix password reset delivery (blocks).** Set SPF, DKIM and DMARC on the sending domain, and send from that domain. Done looks like reset emails reaching the inbox in at least Gmail and Outlook test accounts, with the headers showing the checks pass. If you cannot get this done in time, say at launch that password reset is not available and give users a support address. That is a decision for the founder, and it should be made on purpose.
3. **Point error alerts to a current address (an hour of work).** Done looks like a test error arriving at a person who is on call on Monday.
4. **Restore the backup once, to a separate database.** Done looks like a booking you can query in the restored copy, and a note of how long it took. This can happen on Sunday, and it should happen before launch, not after.

**If steps 1 and 2 are not done by Sunday evening**

Do not launch to everyone. The options that stay honest: move the date, or launch to a small invited group with the known problems stated to them and a person watching bookings and errors. The founder chooses between those. Calling the app ready is not one of the options.

**If steps 1 to 4 are done**

The verdict becomes ready with conditions. The conditions are the owner's steps that remain, such as uptime alerts and the spending or capacity limits of your hosting, which I could not see from your status.

I have not run anything, and I have no numbers about load or uptime, so I give none.
