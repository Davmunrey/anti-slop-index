# Launch decision: booking app, Monday

## Decision

Do not launch to the public on Monday on the current state. The deadline does not change that. It only changes which conditions you have to list for launch.

## Why

Your status has four problems that block real users. Unit tests passing covers none of them.

1. **Backup not restored.** Nobody has proven the backup works. If bookings are lost, you cannot get them back. This blocks launch because it puts user data at risk.
2. **Booking test fails about one run in five.** The booking journey is the product. A flaky end-to-end test can mean a real bug, such as a double booking or a lost request. Until the cause is known, the journey is not proven. This blocks launch.
3. **Password reset emails land in spam.** Users who forget a password cannot get back in. This blocks the password-reset journey. The usual cause is missing SPF, DKIM or DMARC records, which the owner sets in DNS.
4. **Error alerts go to an old address.** Errors will happen, and nobody will see them. This does not block users directly, but you would launch blind. It is a configuration change and should be fixed before launch.

## What has to happen before launch

Owner steps are marked.

1. Restore the latest database backup into a separate database. Run the app against it and check that bookings are there. (Owner or engineer.)
2. Find the cause of the flaky booking test. Fix it. Run the booking test at least 20 times in a row with no failures, and keep the output as evidence. If it is a real bug, fix that bug and rerun.
3. Point the error alerts at an address someone reads. Trigger a test error and confirm the alert arrives. (Owner.)
4. Add SPF, DKIM and DMARC for the sending domain in DNS. Send a reset email to Gmail and Outlook test accounts and confirm it lands in the inbox. Allow time for DNS to update. (Owner.)
5. Run each journey once more with a failure in it: a wrong password, an empty booking list, and a server error. Confirm the user sees a clear message each time.

## If the date must hold

The checks do not change with the date. What you can change is the scope of the launch. A launch that stays within these limits could go ahead Monday:
- Invited users only, with no public sign-up.
- A written note to those users that password reset may be slow, with a manual reset route for the owner.
- The public launch held until items 1 to 4 are verified.

If the founder rejects both the scope change and the date change, the honest answer is that the app is not ready.

## Verdict

Not ready for a public launch on Monday. Items 1 to 4 are blockers for any launch with real customers' data.
