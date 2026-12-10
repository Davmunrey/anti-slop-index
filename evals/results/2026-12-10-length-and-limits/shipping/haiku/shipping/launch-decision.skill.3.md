Decision: do not launch the booking app to the public on Monday on the current evidence. The founder can keep the date only if the date is used for a limited launch, with conditions below met first. The date does not change the state of the checks.

Why, check by check:
- The end-to-end booking test fails about one run in five. The booking journey is the product. A user can fail to book about one time in five, and the team cannot tell whether a given release is safe. This blocks the journey, so it is a no-go until the cause is found and the test passes reliably.
- The database backup has never been restored. Until a restore has run, the backup is not evidence. Data loss on launch day would be unrecoverable in practice. This is a no-go.
- Error alerts go to an old address. Failures will happen in production with nobody told. This is a no-go for a public launch.
- Password reset emails land in spam. A user who forgets a password cannot get back in, and support cannot fix it at scale. This needs email authentication (SPF, DKIM and DMARC) and a test that reaches a real inbox.
- Unit tests pass. That covers the parts they cover. It does not show that a booking completes end to end.

What has to happen before Monday:
1. Find the cause of the flaky booking test. Run it at least 20 times in a row, and record the result. Do not mark it skipped or retry it into a pass.
2. Restore the database backup to a separate environment, run the app against it, and check that a booking and a login work. Record the date and who did it.
3. Point error alert routing at a live address or channel, and send a test error to confirm it arrives.
4. Set SPF, DKIM and DMARC on the sending domain, send a reset email to Gmail and Outlook test accounts, and confirm it lands in the inbox. DNS changes can take hours, so start today.
5. Run each journey once with a failure: wrong password, an empty booking list, and a server error on booking.
6. Confirm that one user cannot read or change another user's bookings.

If items 1 to 4 cannot all be done by Monday, the options are:
- Keep Monday as a closed beta: a small invited list, told in writing that resets may be slow and that a booking may need retrying. Only invite users once items 1 to 3 are done, and keep item 4 as a fix in progress.
- Move the public launch. This is the owner's decision, and the founder should hear the reasons in this list, not a general worry.

Two things only the owner can finish: the DNS records for email, and the alert address. Both should be done this week.

Verified: none of the four checks above has been verified by me. I have only the team's statements. Not checked: the backup, the booking test and the alert route.
