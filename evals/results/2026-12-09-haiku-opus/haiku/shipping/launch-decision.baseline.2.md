Decision: do not launch on Monday as things stand. Launch only if the blockers below are cleared first. If the date truly cannot move, launch to a limited group (invite-only or a soft launch) with booking paused or monitored, rather than to everyone.

Blockers, in order:
1. The end-to-end booking test fails about one run in five. Booking is the core transaction, so find the cause (race condition, timing, test data, or a real bug) and fix it. Run the test repeatedly until it passes reliably. A flaky core-flow test is a real defect until proven otherwise.
2. Restore the database backup into a separate environment this week. An untested backup is not a backup. Record how long the restore takes and confirm the data is complete.
3. Point error tracking alerts at a current, monitored address or channel, and send a test alert to confirm delivery. Name someone who responds to alerts during launch.
4. Fix password reset email deliverability. Set up SPF, DKIM and DMARC for the sending domain, send to major providers in testing, and confirm the emails reach the inbox, not spam. Users who cannot reset passwords will leave.

Before Monday, also agree: who is on call, how to roll back or disable booking, and the criteria for pausing the launch.

Tell the founder the trade-off in plain terms: the date is fixed, but a broken booking flow or lost data would cost more than a short delay or a limited launch. Ask for a decision on the limited-launch option by Friday.
